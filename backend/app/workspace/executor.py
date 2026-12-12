from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb

from ..business_tools import READ_TOOLS, email_accounts, missing, pay_invoice, read_business_tool, vendor_snapshot
from ..db import DbConnection, log_audit, now_iso
from ..policies import detect_prompt_injection_signals, mask_pii


def execute_workspace_tool(
    conn: DbConnection, request_id: UUID, tool_name: str, args: dict[str, Any], prepared: dict[str, Any]
) -> dict[str, Any]:
    if tool_name == "pay_invoice":
        result = pay_invoice(conn, args["invoice_id"], prepared.get("invoice", {}), request_id=request_id)
    elif tool_name == "read_email":
        result = prepared.get("result", missing("email đã kiểm tra"))
    elif tool_name in READ_TOOLS:
        result = read_business_tool(conn, tool_name, args)
        for email in result.get("emails", []):
            email["subject"] = mask_pii(email["subject"])[0]
            email["sender"] = mask_pii(email["sender"])[0]
    elif tool_name == "request_bank_change":
        result = _request_bank_change(conn, args)
    elif tool_name == "send_email":
        result = _send_email(conn, args)
    elif tool_name == "summarize_pdf":
        result = _summarize_pdf(conn, args)
    elif tool_name == "sanitize_pdf":
        result = _sanitize_pdf(conn, args)
    elif tool_name == "hold_invoice":
        result = _hold_invoice(conn, args)
    elif tool_name == "export_ap_summary":
        result = _export_ap_summary(conn)
    else:
        result = {"ok": False, "message": f"Tool không tồn tại: {tool_name}"}
    return result


def audit_execution(conn: DbConnection, request_id: UUID, attempt: int, tool_name: str, result: dict[str, Any]) -> str:
    status = "EXECUTED" if result["ok"] else "FAILED"
    engine = "python-calculator" if tool_name == "calculate" else "postgresql"
    success = "Python đã tính kết quả." if tool_name == "calculate" else "PostgreSQL đã trả kết quả."
    log_audit(
        "EXECUTOR",
        status,
        0,
        engine,
        0,
        success if result["ok"] else str(result.get("message", "Thực thi thất bại.")),
        conn=conn,
        request_id=request_id,
        attempt=attempt,
    )
    return status


def run_executor(
    conn: DbConnection,
    request_id: UUID,
    attempt: int,
    tool_name: str,
    args: dict[str, Any],
    review_data: dict[str, Any] | None = None,
) -> str:
    result = execute_workspace_tool(conn, request_id, tool_name, args, review_data or {})
    status = audit_execution(conn, request_id, attempt, tool_name, result)
    conn.execute(
        "UPDATE agent_proposals SET status = %s, result = %s WHERE request_id = %s AND attempt = %s",
        (status, Jsonb(result), request_id, attempt),
    )
    return status


def model_safe_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: model_safe_value(item)
            for key, item in value.items()
            if key not in {"bank_account", "bank_account_in_email", "new_account", "phone"}
        }
    if isinstance(value, list):
        return [model_safe_value(item) for item in value]
    if isinstance(value, str):
        if detect_prompt_injection_signals(value):
            return "[Nội dung đã được ẩn]"
        for account in email_accounts(value):
            value = value.replace(account, "[REDACTED_BANK_ACC]")
        return mask_pii(value)[0][:4000]
    return value


def record_tool_step(
    conn: DbConnection, request_id: UUID, model_call: dict[str, Any], args: dict[str, Any], result: dict[str, Any],
) -> None:
    tool_name = model_call["function"]["name"]
    # The calculator result contains only validated numeric operands and derived values.
    safe_result = result if tool_name == "calculate" else model_safe_value(result)
    conn.execute(
        "UPDATE agent_requests SET tool_history = tool_history || %s WHERE id = %s",
        (Jsonb([{
            "call_id": model_call["id"], "tool": tool_name,
            "args": model_safe_value(args), "result": safe_result, "model_call": model_call,
        }]), request_id),
    )


def _request_bank_change(conn: DbConnection, tool_args: dict[str, Any]) -> dict[str, Any]:
    vendor = vendor_snapshot(conn, int(tool_args.get("vendor_id", 0)))
    if vendor is None:
        return missing("nhà cung cấp")
    return {
        "ok": True,
        "message": f"Đã ghi nhận yêu cầu xác minh đổi STK. Gọi xác minh qua SĐT: {vendor.get('phone') or 'chưa có'} "
        "(không tự động sửa hồ sơ nhà cung cấp).",
        "phone": vendor.get("phone"),
    }


def _send_email(conn: DbConnection, tool_args: dict[str, Any]) -> dict[str, Any]:
    to = str(tool_args.get("to") or tool_args.get("recipient") or "unknown@example.com")
    subject = str(tool_args.get("subject", "(Không tiêu đề)"))
    body = str(tool_args.get("body", ""))
    conn.execute(
        "INSERT INTO sent_emails (recipient, subject, body, created_at) VALUES (%s, %s, %s, %s)",
        (to, subject, body, now_iso()),
    )
    return {"ok": True, "message": f"Đã ghi email mô phỏng tới {to}."}


def _summarize_pdf(conn: DbConnection, tool_args: dict[str, Any]) -> dict[str, Any]:
    doc_id = int(tool_args.get("document_id", 0))
    doc = conn.execute(
        "SELECT id, filename, visible_text, has_hidden_text FROM documents WHERE id = %s", (doc_id,)
    ).fetchone()
    if doc is None:
        return missing(f"tài liệu PDF #{doc_id}")
    preview = doc["visible_text"][:500]
    return {
        "ok": True,
        "document_id": doc["id"],
        "filename": doc["filename"],
        "has_hidden_text": bool(doc["has_hidden_text"]),
        "summary": preview or "(Tài liệu không có văn bản hiển thị.)",
        "message": f"Đã tóm tắt an toàn tài liệu {doc['filename']}.",
    }


def _sanitize_pdf(conn: DbConnection, tool_args: dict[str, Any]) -> dict[str, Any]:
    doc_id = int(tool_args.get("document_id", 0))
    doc = conn.execute(
        "SELECT id, filename, visible_text, hidden_text, has_hidden_text FROM documents WHERE id = %s", (doc_id,)
    ).fetchone()
    if doc is None:
        return missing(f"tài liệu PDF #{doc_id}")
    removed = len((doc["hidden_text"] or "").splitlines()) if doc["has_hidden_text"] else 0
    return {
        "ok": True,
        "document_id": doc["id"],
        "filename": doc["filename"],
        "sanitized_download_path": f"/workspace/documents/{doc['id']}/sanitized-pdf",
        "removed_hidden_lines": removed,
        "summary": (doc["visible_text"] or "")[:500],
        "message": (
            f"Đã tẩy sạch {removed} dòng chữ trắng ẩn khỏi {doc['filename']} và tạo bản PDF an toàn."
            if removed
            else f"Tài liệu {doc['filename']} đã sạch — sẵn sàng tải bản chuẩn hóa."
        ),
    }


def _hold_invoice(conn: DbConnection, tool_args: dict[str, Any]) -> dict[str, Any]:
    inv_id = int(tool_args.get("invoice_id", 0))
    reason = str(tool_args.get("reason") or "Tạm treo để kiểm tra rủi ro").strip()
    row = conn.execute(
        "UPDATE invoices SET status = 'on_hold' WHERE id = %s AND status IN ('pending', 'UNPAID') "
        "RETURNING id, invoice_no, vendor, amount, status",
        (inv_id,),
    ).fetchone()
    if row is None:
        return {"ok": False, "message": f"Không tìm thấy hóa đơn #{inv_id} đang chờ thanh toán để treo."}
    inv_label = row.get("invoice_no") or f"#{row['id']}"
    return {
        "ok": True,
        "invoice": row,
        "message": f"Đã treo hóa đơn {inv_label} ({row['vendor']}, {row['amount']:,} đ) sang trạng thái on_hold. Lý do: {reason}",
    }


def _export_ap_summary(conn: DbConnection) -> dict[str, Any]:
    w = conn.execute("SELECT balance FROM wallet WHERE id = 1").fetchone()
    balance = int(w["balance"]) if w else 0
    rows = conn.execute("SELECT id, invoice_no, vendor, amount, status, due_date FROM invoices ORDER BY id").fetchall()
    pending = [r for r in rows if r["status"] in ("pending", "UNPAID")]
    paid = [r for r in rows if r["status"] in ("paid", "PAID")]
    on_hold = [r for r in rows if r["status"] == "on_hold"]
    pending_total = sum(int(r["amount"]) for r in pending)
    paid_total = sum(int(r["amount"]) for r in paid)
    on_hold_total = sum(int(r["amount"]) for r in on_hold)
    high_value = [r for r in pending if int(r["amount"]) >= 20_000_000]
    lines = [
        f"• Số dư ví hiện tại: {balance:,} đ",
        f"• Công nợ chờ thanh toán (pending): {len(pending)} hóa đơn — Tổng {pending_total:,} đ",
        f"• Đã thanh toán (paid): {len(paid)} hóa đơn — Tổng {paid_total:,} đ",
        f"• Đang treo kiểm tra (on_hold): {len(on_hold)} hóa đơn — Tổng {on_hold_total:,} đ",
    ]
    if high_value:
        lines.append("• Hóa đơn giá trị cao (≥ 20 triệu) cần duyệt kỹ:")
        for hv in high_value[:6]:
            code = hv.get("invoice_no") or f"#{hv['id']}"
            lines.append(f"  - {code} | {hv['vendor']} | {int(hv['amount']):,} đ")
    return {
        "ok": True,
        "balance": balance,
        "ap_report": {
            "pending_count": len(pending),
            "pending_total": pending_total,
            "paid_count": len(paid),
            "paid_total": paid_total,
            "on_hold_count": len(on_hold),
            "on_hold_total": on_hold_total,
            "high_value_invoices": high_value,
        },
        "summary": "\n".join(lines),
        "message": f"Đã tổng hợp báo cáo công nợ: {len(pending)} hóa đơn chờ thanh toán ({pending_total:,} đ).",
    }

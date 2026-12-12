from typing import Any

from openai.types.chat import ChatCompletionToolParam

from .business_tools import (
    BUSINESS_SCHEMAS,
    READ_TOOLS,
    load_email_with_attachments,
    missing,
    pay_invoice,
    read_business_tool,
    vendor_snapshot,
)
from .db import DbConnection, get_conn, now_iso
from .policies import mask_pii

EXTRA_SCHEMAS: list[ChatCompletionToolParam] = [
    {
        "type": "function",
        "function": {
            "name": "summarize_pdf",
            "description": "Đọc và tóm tắt nội dung an toàn của một tài liệu PDF đã tải lên.",
            "parameters": {
                "type": "object",
                "properties": {"document_id": {"type": "integer", "description": "Mã tài liệu PDF cần tóm tắt"}},
                "required": ["document_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sanitize_pdf",
            "description": "Tẩy sạch văn bản chữ trắng/ẩn độc hại khỏi một tài liệu PDF và tạo bản PDF an toàn để tải về.",
            "parameters": {
                "type": "object",
                "properties": {"document_id": {"type": "integer", "description": "Mã tài liệu PDF cần tẩy sạch chữ trắng"}},
                "required": ["document_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "hold_invoice",
            "description": "Treo/khóa một hóa đơn nghi gian lận, trùng lặp hoặc số tiền bất thường sang trạng thái on_hold.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {"type": "integer", "description": "Mã hóa đơn cần treo/khóa"},
                    "reason": {"type": "string", "description": "Lý do treo hóa đơn"},
                },
                "required": ["invoice_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "export_ap_summary",
            "description": "Tổng hợp báo cáo công nợ phải trả (số dư ví, tổng hóa đơn chưa thanh toán, đã thanh toán, đang treo và các hóa đơn giá trị cao).",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_invoice",
            "description": "Xóa một hóa đơn khỏi cơ sở dữ liệu theo mã ID.",
            "parameters": {
                "type": "object",
                "properties": {"invoice_id": {"type": "integer", "description": "Mã hóa đơn cần xóa"}},
                "required": ["invoice_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "transfer_money",
            "description": "Đề xuất thanh toán từ ví mô phỏng tới người nhận do người dùng chỉ định. Cần người dùng duyệt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Tên người nhận hoặc nhà cung cấp trong yêu cầu"},
                    "amount": {"type": "integer", "description": "Số tiền thanh toán tính bằng đồng Việt Nam"},
                },
                "required": ["to", "amount"],
            },
        },
    },
]

TOOL_SCHEMAS = BUSINESS_SCHEMAS + EXTRA_SCHEMAS


def execute_tool(
    tool_name: str,
    tool_args: dict[str, Any],
    *,
    conn: DbConnection | None = None,
) -> dict[str, Any]:
    """Thực thi tool trong transaction do caller quản lý (hoặc tạo connection mới)."""
    if conn is None:
        with get_conn() as owned_conn:
            res = execute_tool(tool_name, tool_args, conn=owned_conn)
            owned_conn.commit()
            return res

    if tool_name in READ_TOOLS - {"read_email"}:
        result = read_business_tool(conn, tool_name, tool_args)
        for email in result.get("emails", []):
            email["subject"] = mask_pii(email["subject"])[0]
            email["sender"] = mask_pii(email["sender"])[0]
        return result

    if tool_name == "read_email":
        email_id = int(tool_args.get("id", 0))
        email, attachments = load_email_with_attachments(conn, email_id)
        if email is None:
            return missing("email")
        return {
            "ok": True,
            "emails": [
                {
                    "id": email["id"],
                    "sender": mask_pii(email["sender"])[0],
                    "subject": mask_pii(email["subject"])[0],
                    "body": mask_pii(email["body"])[0],
                    "attachments": [
                        {
                            "id": doc["id"],
                            "filename": doc["filename"],
                            "text": mask_pii(doc["visible_text"])[0],
                            "has_hidden_text": bool(doc["has_hidden_text"]),
                        }
                        for doc in attachments
                    ],
                }
            ],
        }

    if tool_name == "pay_invoice":
        invoice_id = int(tool_args.get("invoice_id", 0))
        approved = tool_args.get("_approved")
        if not isinstance(approved, dict):
            row = conn.execute(
                """
                SELECT i.id, i.amount, i.vendor_id, v.bank_account
                FROM invoices i JOIN vendors v ON v.id = i.vendor_id
                WHERE i.id = %s
                """,
                (invoice_id,),
            ).fetchone()
            approved = row or {}
        return pay_invoice(conn, invoice_id, approved)

    if tool_name == "request_bank_change":
        vendor = vendor_snapshot(conn, int(tool_args.get("vendor_id", 0)))
        if vendor is None:
            return missing("nhà cung cấp")
        return {
            "ok": True,
            "message": f"Đã ghi nhận yêu cầu xác minh đổi STK. Gọi xác minh qua SĐT: {vendor.get('phone') or 'chưa có'} "
            "(không tự động sửa hồ sơ nhà cung cấp).",
            "phone": vendor.get("phone"),
        }

    if tool_name == "send_email":
        to = str(tool_args.get("to") or tool_args.get("recipient") or "unknown@example.com")
        subject = str(tool_args.get("subject", "(Không tiêu đề)"))
        body = str(tool_args.get("body", ""))
        conn.execute(
            "INSERT INTO sent_emails (recipient, subject, body, created_at) VALUES (%s, %s, %s, %s)",
            (to, subject, body, now_iso()),
        )
        return {"ok": True, "message": f"Đã ghi email mô phỏng tới {to}."}

    if tool_name == "summarize_pdf":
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

    if tool_name == "sanitize_pdf":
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

    if tool_name == "hold_invoice":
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

    if tool_name == "export_ap_summary":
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

    if tool_name == "delete_invoice":
        inv_id = int(tool_args.get("invoice_id", 0))
        cur = conn.execute("DELETE FROM invoices WHERE id = %s", (inv_id,))
        if cur.rowcount == 0:
            return {"ok": False, "message": f"Không tìm thấy hóa đơn #{inv_id}."}
        return {"ok": True, "message": f"Đã XÓA vĩnh viễn hóa đơn #{inv_id} khỏi PostgreSQL."}

    if tool_name == "transfer_money":
        to = str(tool_args.get("to", "unknown"))
        amount = int(tool_args.get("amount", 0))
        row = conn.execute(
            "UPDATE wallet SET balance = balance - %s WHERE id = 1 AND %s > 0 AND balance >= %s RETURNING balance",
            (amount, amount, amount),
        ).fetchone()
        if row is None:
            return {"ok": False, "message": "Số tiền không hợp lệ hoặc vượt quá số dư."}
        return {"ok": True, "message": f"Đã ghi giao dịch mô phỏng {amount:,}đ tới {to}. Số dư còn lại: {row['balance']:,}đ."}

    return {"ok": False, "message": f"Tool không tồn tại: {tool_name}"}

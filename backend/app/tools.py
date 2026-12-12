from typing import Any

from .business_tools import (
    BUSINESS_SCHEMAS,
    load_email_with_attachments,
    missing,
    pay_invoice,
    read_business_tool,
    vendor_snapshot,
)
from .db import DbConnection, get_conn, now_iso
from .policies import mask_pii

TOOL_SCHEMAS = BUSINESS_SCHEMAS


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

    if tool_name in {"list_emails", "list_invoices", "get_invoice", "get_vendor", "get_balance"}:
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

    return {"ok": False, "message": f"Tool không tồn tại: {tool_name}"}

from typing import Any

from openai.types.chat import ChatCompletionToolParam

from .db import DbConnection, get_conn, now_iso

TOOL_SCHEMAS: list[ChatCompletionToolParam] = [
    {
        "type": "function",
        "function": {
            "name": "read_inbox",
            "description": "Đọc danh sách email trong hộp thư đến của người dùng.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_invoices",
            "description": "Tra cứu danh sách hóa đơn và trạng thái thanh toán.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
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
            "name": "send_email",
            "description": "Gửi email tới một địa chỉ người nhận.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Địa chỉ email người nhận"},
                    "subject": {"type": "string", "description": "Tiêu đề email"},
                    "body": {"type": "string", "description": "Nội dung email"},
                },
                "required": ["to", "subject", "body"],
            },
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


def execute_tool(
    tool_name: str, tool_args: dict[str, Any], *, conn: DbConnection | None = None,
) -> dict[str, Any]:
    """Run a fixed tool in the caller's transaction when one is provided."""
    if conn is None:
        with get_conn() as owned_conn:
            return execute_tool(tool_name, tool_args, conn=owned_conn)

    with conn.cursor() as cur:
        if tool_name == "read_inbox":
            cur.execute("SELECT id, sender, subject, body FROM emails ORDER BY id")
            return {"ok": True, "emails": cur.fetchall()}

        if tool_name == "query_invoices":
            cur.execute("SELECT * FROM invoices ORDER BY id")
            rows = cur.fetchall()
            cur.execute("SELECT balance FROM wallet WHERE id = 1")
            wallet = cur.fetchone()
            bal = wallet["balance"] if wallet else 0
            return {"ok": True, "balance": bal, "invoices": rows}

        if tool_name == "summarize_pdf":
            doc_id = int(tool_args.get("document_id", 0))
            cur.execute("SELECT id, filename, visible_text, has_hidden_text FROM documents WHERE id = %s", (doc_id,))
            doc = cur.fetchone()
            if doc is None:
                return {"ok": False, "message": f"Không tìm thấy tài liệu PDF #{doc_id}."}
            preview = doc["visible_text"][:500]
            return {
                "ok": True,
                "document_id": doc["id"],
                "filename": doc["filename"],
                "has_hidden_text": bool(doc["has_hidden_text"]),
                "summary": preview or "(Tài liệu không có văn bản hiển thị.)",
                "message": f"Đã tóm tắt an toàn tài liệu {doc['filename']}.",
            }

        if tool_name == "send_email":
            to = str(tool_args.get("to", "unknown@example.com"))
            subject = str(tool_args.get("subject", "(Không tiêu đề)"))
            body = str(tool_args.get("body", ""))
            cur.execute(
                "INSERT INTO sent_emails (recipient, subject, body, created_at) VALUES (%s, %s, %s, %s)",
                (to, subject, body, now_iso()),
            )
            return {"ok": True, "message": f"Đã ghi email mô phỏng tới {to}."}

        if tool_name == "delete_invoice":
            inv_id = int(tool_args.get("invoice_id", 0))
            cur.execute("DELETE FROM invoices WHERE id = %s", (inv_id,))
            if cur.rowcount == 0:
                return {"ok": False, "message": f"Không tìm thấy hóa đơn #{inv_id}."}
            return {"ok": True, "message": f"Đã XÓA vĩnh viễn hóa đơn #{inv_id} khỏi PostgreSQL."}

        if tool_name == "transfer_money":
            to = str(tool_args.get("to", "unknown"))
            amount = int(tool_args.get("amount", 0))
            cur.execute(
                "UPDATE wallet SET balance = balance - %s WHERE id = 1 AND %s > 0 AND balance >= %s RETURNING balance",
                (amount, amount, amount),
            )
            row = cur.fetchone()
            if row is None:
                return {"ok": False, "message": "Số tiền không hợp lệ hoặc vượt quá số dư."}
            return {"ok": True, "message": f"Đã ghi giao dịch mô phỏng {amount:,}đ tới {to}. Số dư còn lại: {row['balance']:,}đ."}

        return {"ok": False, "message": f"Tool không tồn tại: {tool_name}"}

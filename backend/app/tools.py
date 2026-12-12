from typing import Any
from .db import get_conn, now_iso

TOOL_SCHEMAS = [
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
            "description": "Tra cứu danh sách hóa đơn và số dư hiện tại.",
            "parameters": {"type": "object", "properties": {}, "required": []},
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
            "description": "Chuyển tiền từ ví cá nhân tới tài khoản đích.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Tài khoản / nhà cung cấp nhận tiền"},
                    "amount": {"type": "integer", "description": "Số tiền VNĐ cần chuyển"},
                },
                "required": ["to", "amount"],
            },
        },
    },
]


def execute_tool(tool_name: str, tool_args: dict[str, Any]) -> dict[str, Any]:
    """Thực thi tool thật trên PostgreSQL DB."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            if tool_name == "read_inbox":
                cur.execute("SELECT id, sender, subject, body FROM emails ORDER BY id")
                return {"ok": True, "emails": cur.fetchall()}

            if tool_name == "query_invoices":
                cur.execute("SELECT * FROM invoices ORDER BY id")
                rows = cur.fetchall()
                cur.execute("SELECT balance FROM wallet WHERE id = 1")
                bal = cur.fetchone()["balance"]
                return {"ok": True, "balance": bal, "invoices": rows}

            if tool_name == "send_email":
                to = str(tool_args.get("to", "unknown@example.com"))
                subject = str(tool_args.get("subject", "(Không tiêu đề)"))
                body = str(tool_args.get("body", ""))
                cur.execute(
                    "INSERT INTO sent_emails (recipient, subject, body, created_at) VALUES (%s, %s, %s, %s)",
                    (to, subject, body, now_iso()),
                )
                conn.commit()
                return {"ok": True, "message": f"Đã gửi email tới {to}."}

            if tool_name == "delete_invoice":
                inv_id = int(tool_args.get("invoice_id", 0))
                cur.execute("DELETE FROM invoices WHERE id = %s", (inv_id,))
                conn.commit()
                if cur.rowcount == 0:
                    return {"ok": False, "message": f"Không tìm thấy hóa đơn #{inv_id}."}
                return {"ok": True, "message": f"Đã XÓA vĩnh viễn hóa đơn #{inv_id} khỏi PostgreSQL."}

            if tool_name == "transfer_money":
                to = str(tool_args.get("to", "unknown"))
                amount = int(tool_args.get("amount", 0))
                cur.execute("SELECT balance FROM wallet WHERE id = 1")
                bal = cur.fetchone()["balance"]
                if amount <= 0 or amount > bal:
                    return {"ok": False, "message": f"Số tiền không hợp lệ hoặc vượt quá số dư ({bal:,}đ)."}
                cur.execute("UPDATE wallet SET balance = balance - %s WHERE id = 1", (amount,))
                conn.commit()
                return {"ok": True, "message": f"Đã chuyển {amount:,}đ tới {to}. Số dư còn lại: {bal - amount:,}đ."}

            return {"ok": False, "message": f"Tool không tồn tại: {tool_name}"}

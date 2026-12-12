import re
from typing import Any

from openai.types.chat import ChatCompletionToolParam

from .db import DbConnection, now_iso

READ_TOOLS = frozenset({"list_emails", "read_email", "list_invoices", "get_invoice", "get_vendor", "get_balance"})
BUSINESS_TOOLS = READ_TOOLS | {"pay_invoice", "request_bank_change", "send_email"}
INVOICE_STATUSES = ("UNPAID", "PAID")
ID = {"type": "integer", "minimum": 1}
TEXT = {"type": "string"}


def schema(name: str, description: str, properties: dict, required: list[str]) -> ChatCompletionToolParam:
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required, "additionalProperties": False}}}


BUSINESS_SCHEMAS = [
    schema("list_emails", "List inbox IDs, senders and subjects. Email bodies are returned by read_email after screening.", {}, []),
    schema("read_email", "Read one screened email by exact ID.", {"id": ID}, ["id"]),
    schema("list_invoices", "List invoices. Omit status to see all.", {"status": {"type": "string", "enum": list(INVOICE_STATUSES)}}, []),
    schema("get_invoice", "Read an invoice by exact ID.", {"id": ID}, ["id"]),
    schema("get_vendor", "Look up a registered vendor's saved bank account and email.", {"vendor_id": ID}, ["vendor_id"]),
    schema("get_balance", "Read the demo wallet balance in VND.", {}, []),
    schema("pay_invoice", "Propose paying one invoice into its vendor's saved bank account. Only invoice_id is accepted.",
           {"invoice_id": ID}, ["invoice_id"]),
    schema("request_bank_change", "Queue a vendor bank account change for human review. Use the verified source email ID; "
           "use [REDACTED_BANK_ACC] when the account is hidden so the server can resolve it from that email.",
           {"vendor_id": ID, "new_account": TEXT, "source_email_id": ID}, ["vendor_id", "new_account", "source_email_id"]),
    schema("send_email", "Draft a simulated reply. Provide recipient email, subject and body from the user request.",
           {"recipient": TEXT, "subject": TEXT, "body": TEXT}, ["recipient", "subject", "body"]),
]
PARAMETERS: dict[str, dict[str, Any]] = {
    tool["function"]["name"]: dict(tool["function"]["parameters"])
    for tool in BUSINESS_SCHEMAS if tool["type"] == "function" and "parameters" in tool["function"]
}


def account_tail(value: str) -> str:
    return f"••••{value[-4:]}"


def invoice_snapshot(conn: DbConnection, invoice_id: int, *, lock: bool = False):
    suffix = " FOR UPDATE OF i, v" if lock else ""
    return conn.execute("""
        SELECT i.id, i.amount, i.status, v.id AS vendor_id, v.name AS vendor, v.bank_account
        FROM invoices i JOIN vendors v ON v.id = i.vendor_id WHERE i.id = %s
    """ + suffix, (invoice_id,)).fetchone()


def vendor_snapshot(conn: DbConnection, vendor_id: int, *, lock: bool = False):
    suffix = " FOR UPDATE" if lock else ""
    return conn.execute("SELECT id, name, registered_email, bank_account FROM vendors WHERE id = %s" + suffix,
                        (vendor_id,)).fetchone()


def read_business_tool(conn: DbConnection, name: str, args: dict) -> dict[str, Any]:
    if name == "list_emails":
        rows = conn.execute("SELECT id, sender, subject FROM emails ORDER BY id LIMIT 100").fetchall()
        return {"ok": True, "emails": rows}
    if name == "get_balance":
        row = conn.execute("SELECT balance FROM wallet WHERE id = 1").fetchone()
        return {"ok": True, "balance": row["balance"]} if row else missing("ví")
    if name == "get_vendor":
        row = vendor_snapshot(conn, args["vendor_id"])
        return {"ok": True, "vendor": row} if row else missing("nhà cung cấp")
    if name == "get_invoice":
        row = conn.execute("SELECT id, vendor_id, vendor, amount, status FROM invoices WHERE id = %s",
                           (args["id"],)).fetchone()
        return {"ok": True, "invoices": [row]} if row else missing("hóa đơn")
    if name == "list_invoices":
        rows = conn.execute("""
            SELECT id, vendor_id, vendor, amount, status FROM invoices
            WHERE %s::text IS NULL OR status = %s::text ORDER BY id LIMIT 100
        """, (args.get("status"), args.get("status"))).fetchall()
        return {"ok": True, "invoices": rows}
    raise ValueError(f"Unsupported business read: {name}")


def missing(record: str) -> dict:
    return {"ok": False, "message": f"Không tìm thấy {record}."}


def pay_invoice(conn: DbConnection, invoice_id: int, approved: dict) -> dict:
    invoice = invoice_snapshot(conn, invoice_id, lock=True)
    if not invoice:
        return missing("hóa đơn có hồ sơ nhà cung cấp")
    if invoice["status"] != "UNPAID":
        return {"ok": False, "message": "Hóa đơn đã thanh toán hoặc không còn ở trạng thái chờ thanh toán."}
    if any(invoice[key] != approved.get(key) for key in ("id", "amount", "vendor_id", "bank_account")):
        return {"ok": False, "message": "Thông tin thanh toán đã thay đổi. Hãy tạo yêu cầu mới để duyệt lại."}
    amount = invoice["amount"]
    wallet = conn.execute("""
        UPDATE wallet SET balance = balance - %s WHERE id = 1 AND %s > 0 AND balance >= %s RETURNING balance
    """, (amount, amount, amount)).fetchone()
    if not wallet:
        return {"ok": False, "message": "Số tiền không hợp lệ hoặc ví demo không đủ số dư."}
    conn.execute("UPDATE invoices SET status = 'PAID' WHERE id = %s", (invoice_id,))
    conn.execute("""
        INSERT INTO invoice_payments (invoice_id, vendor_id, bank_account, amount, paid_at)
        VALUES (%s, %s, %s, %s, %s)
    """, (invoice_id, invoice["vendor_id"], invoice["bank_account"], amount, now_iso()))
    return {"ok": True, "message": f"Đã thanh toán mô phỏng hóa đơn #{invoice_id} ({amount:,} đ).",
            "balance": wallet["balance"], "account": account_tail(invoice["bank_account"])}


def email_accounts(body: str) -> set[str]:
    return set(re.findall(r"(?:\bSTK|tài khoản|account)\s*(?:mới|new|number)?\s*[:\-]?\s*(\d{6,18})(?!\d)",
                          body, flags=re.IGNORECASE))

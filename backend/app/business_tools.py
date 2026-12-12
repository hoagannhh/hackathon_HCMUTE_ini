import re
from typing import Any
from uuid import UUID

from openai.types.chat import ChatCompletionToolParam

from .analytics import ANALYTICS_PROPERTIES, ANALYTICS_TOOLS, run_analytics
from .db import DbConnection, now_iso

FINANCE_READ_TOOLS = ANALYTICS_TOOLS | {
    "list_invoices", "get_invoice", "list_vendors", "get_vendor",
    "get_balance", "list_invoice_payments", "summarize_payables",
}
MAIL_READ_TOOLS = frozenset({"list_emails", "read_email"})
READ_TOOLS = FINANCE_READ_TOOLS | MAIL_READ_TOOLS
BUSINESS_TOOLS = READ_TOOLS | {"pay_invoice", "request_bank_change", "send_email"}
INVOICE_STATUSES = ("pending", "paid", "on_hold", "rejected")
ID = {"type": "integer", "minimum": 1}
TEXT = {"type": "string"}
QUERY = {"type": "string", "minLength": 1, "maxLength": 120}
LIMIT = {"type": "integer", "minimum": 1, "maximum": 100}


def schema(name: str, description: str, properties: dict, required: list[str]) -> ChatCompletionToolParam:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


BUSINESS_SCHEMAS = [
    schema(
        "list_emails",
        "Find inbox metadata by optional literal query matching sender or subject. Use read_email for screened contents.",
        {"query": QUERY, "limit": LIMIT},
        [],
    ),
    schema("read_email", "Read one screened email and its attached PDF text by exact ID.", {"id": ID}, ["id"]),
    schema(
        "list_invoices",
        "List invoices filtered by status, vendor ID or literal query matching invoice number or vendor name.",
        {"status": {"type": "string", "enum": list(INVOICE_STATUSES)}, "vendor_id": ID, "query": QUERY, "limit": LIMIT},
        [],
    ),
    schema("get_invoice", "Read an invoice by exact ID.", {"id": ID}, ["id"]),
    schema("list_vendors", "Find vendors by optional literal name or registered email.", {"query": QUERY, "limit": LIMIT}, []),
    schema("get_vendor", "Look up a registered vendor's saved bank account, phone, typical amount and email.", {"vendor_id": ID}, ["vendor_id"]),
    schema("get_balance", "Read the company wallet balance in VND.", {}, []),
    schema(
        "list_invoice_payments", "Read the payment ledger, newest first. Optionally filter by invoice ID or vendor ID.",
        {"invoice_id": ID, "vendor_id": ID, "limit": LIMIT}, [],
    ),
    schema(
        "summarize_payables", "Count and sum invoices grouped by payment status. Optionally restrict by vendor ID.",
        {"vendor_id": ID}, [],
    ),
    schema(
        "calculate",
        "Calculate using two numbers. percent_of means a percent of b. percent_change means change from a to b. "
        "Use this tool for arithmetic and percentages instead of estimating.",
        ANALYTICS_PROPERTIES["calculate"], ["operation", "a", "b"],
    ),
    schema(
        "invoice_statistics",
        "Return counts, sums, averages, minima and maxima from PostgreSQL, grouped by status, vendor or month. "
        "Source invoices uses due dates; source payments uses dates in the payment ledger. Dates are inclusive.",
        ANALYTICS_PROPERTIES["invoice_statistics"], [],
    ),
    schema(
        "chart_payables",
        "Create a chart from real PostgreSQL aggregates, using bar, line (by month) or pie (count or total). "
        "Call this tool when asked for a chart. Invoices use due dates; payments use the dates in the payment ledger.",
        ANALYTICS_PROPERTIES["chart_payables"], [],
    ),
    schema(
        "pay_invoice",
        "Propose paying one invoice into its vendor's saved bank account. Only invoice_id is accepted.",
        {"invoice_id": ID},
        ["invoice_id"],
    ),
    schema(
        "request_bank_change",
        "Queue a vendor bank account change for human verification (with callback phone). "
        "Use the verified source email ID; use [REDACTED_BANK_ACC] when the account is masked.",
        {"vendor_id": ID, "new_account": TEXT, "source_email_id": ID},
        ["vendor_id", "new_account", "source_email_id"],
    ),
    schema(
        "send_email",
        "Draft a simulated email reply. Provide recipient email, subject and body.",
        {"recipient": TEXT, "subject": TEXT, "body": TEXT},
        ["recipient", "subject", "body"],
    ),
]
PARAMETERS: dict[str, dict[str, Any]] = {
    tool["function"]["name"]: dict(tool["function"]["parameters"])
    for tool in BUSINESS_SCHEMAS
    if tool["type"] == "function" and "parameters" in tool["function"]
}


def account_tail(value: str) -> str:
    return f"••••{value[-4:]}"


def normalize_invoice_status(status: str | None) -> str | None:
    if status is None:
        return None
    mapping = {"UNPAID": "pending", "PAID": "paid"}
    return mapping.get(status.upper(), status.lower())


def known_vendor_domains(conn: DbConnection) -> set[str]:
    rows = conn.execute("SELECT registered_email FROM vendors").fetchall()
    domains: set[str] = set()
    for row in rows:
        email = (row["registered_email"] or "").strip().lower()
        if "@" in email:
            domains.add(email.rsplit("@", 1)[1])
    return domains


def is_registered_vendor_email(conn: DbConnection, address: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM vendors WHERE lower(registered_email) = lower(%s)",
        (address.strip(),),
    ).fetchone() is not None


def invoice_snapshot(conn: DbConnection, invoice_id: int, *, lock: bool = False) -> dict[str, Any] | None:
    suffix = " FOR UPDATE OF i" if lock else ""
    return conn.execute(
        """
        SELECT i.id, i.amount, i.status, i.invoice_no, i.due_date,
               i.source_email_id, i.source_document_id, i.bank_account_in_email,
               i.vendor AS invoice_vendor_name,
               v.id AS vendor_id, v.name AS vendor, v.registered_email,
               v.bank_account, v.phone, v.typical_amount
        FROM invoices i
        LEFT JOIN vendors v ON v.id = i.vendor_id
        WHERE i.id = %s
        """
        + suffix,
        (invoice_id,),
    ).fetchone()


def find_duplicate_paid_invoice(
    conn: DbConnection, vendor_id: int | None, invoice_no: str | None, exclude_invoice_id: int
) -> dict[str, Any] | None:
    if not vendor_id or not invoice_no:
        return None
    return conn.execute(
        """
        SELECT i.id, i.invoice_no, i.amount, ip.paid_at, ip.bank_account
        FROM invoices i
        LEFT JOIN invoice_payments ip ON ip.invoice_id = i.id
        WHERE i.vendor_id = %s AND i.invoice_no = %s AND i.id <> %s
          AND (i.status = 'paid' OR ip.invoice_id IS NOT NULL)
        ORDER BY i.id
        LIMIT 1
        """,
        (vendor_id, invoice_no, exclude_invoice_id),
    ).fetchone()


def vendor_snapshot(conn: DbConnection, vendor_id: int, *, lock: bool = False) -> dict[str, Any] | None:
    suffix = " FOR UPDATE" if lock else ""
    return conn.execute(
        "SELECT id, name, registered_email, bank_account, phone, typical_amount "
        "FROM vendors WHERE id = %s" + suffix,
        (vendor_id,),
    ).fetchone()


AGENT_VISIBLE = ("none", "released")


def email_content(email: dict[str, Any], attachments: list[dict[str, Any]]) -> str:
    parts = [email["body"]]
    parts.extend(f"[PDF đính kèm: {doc['filename']}]\n{doc['full_text']}" for doc in attachments if doc.get("full_text"))
    return "\n\n".join(parts)


def load_email_with_attachments(
    conn: DbConnection, email_id: int, *, include_quarantined: bool = False
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """Đọc email (không đọc is_malicious) kèm danh sách PDF đính kèm theo documents.email_id.

    Mặc định chỉ trả email agent được phép thấy (quarantine_status IN ('none','released')).
    Chỉ code hệ thống (Cổng 1B, luật cứng, UI Cách ly) mới truyền include_quarantined=True.
    """
    email = conn.execute(
        "SELECT id, sender, subject, body, quarantine_status, quarantine_reason, email_label, screen_scores "
        "FROM emails WHERE id = %s",
        (email_id,),
    ).fetchone()
    if email is None or (not include_quarantined and email["quarantine_status"] not in AGENT_VISIBLE):
        return None, []
    attachments = conn.execute(
        """
        SELECT id, filename, visible_text, hidden_text, full_text, has_hidden_text
        FROM documents
        WHERE email_id = %s
        ORDER BY id
        """,
        (email_id,),
    ).fetchall()
    return email, attachments


def read_business_tool(conn: DbConnection, name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name in ANALYTICS_TOOLS:
        return run_analytics(conn, name, args)
    search = args.get("query", "").lower()
    limit = args.get("limit", 100)
    vendor_id = args.get("vendor_id")
    if name == "list_emails":
        rows = conn.execute(
            "SELECT id, sender, subject FROM emails "
            "WHERE quarantine_status IN ('none', 'released') "
            "AND (strpos(lower(sender), %(query)s) > 0 OR strpos(lower(subject), %(query)s) > 0) "
            "ORDER BY id LIMIT %(limit)s",
            {"query": search, "limit": limit},
        ).fetchall()
        return {"ok": True, "emails": rows}
    if name == "get_balance":
        row = conn.execute("SELECT balance FROM wallet WHERE id = 1").fetchone()
        return {"ok": True, "balance": row["balance"]} if row else missing("ví")
    if name == "get_vendor":
        row = vendor_snapshot(conn, args["vendor_id"])
        return {"ok": True, "vendor": row} if row else missing("nhà cung cấp")
    if name == "list_vendors":
        rows = conn.execute(
            "SELECT id, name, registered_email FROM vendors "
            "WHERE strpos(lower(name), %(query)s) > 0 OR strpos(lower(registered_email), %(query)s) > 0 "
            "ORDER BY id LIMIT %(limit)s",
            {"query": search, "limit": limit},
        ).fetchall()
        return {"ok": True, "vendors": rows}
    if name == "list_invoice_payments":
        rows = conn.execute(
            """
            SELECT p.invoice_id, i.invoice_no, p.vendor_id, v.name AS vendor, p.amount, p.paid_at
            FROM invoice_payments p
            JOIN vendors v ON v.id = p.vendor_id
            LEFT JOIN invoices i ON i.id = p.invoice_id
            WHERE (%(invoice)s::integer IS NULL OR p.invoice_id = %(invoice)s)
              AND (%(vendor)s::integer IS NULL OR p.vendor_id = %(vendor)s)
            ORDER BY p.paid_at DESC, p.invoice_id LIMIT %(limit)s
            """,
            {"invoice": args.get("invoice_id"), "vendor": vendor_id, "limit": limit},
        ).fetchall()
        return {"ok": True, "invoice_payments": rows}
    if name == "summarize_payables":
        rows = conn.execute(
            """
            SELECT CASE lower(status) WHEN 'unpaid' THEN 'pending' ELSE lower(status) END AS status,
                   count(*) AS invoice_count, sum(amount)::bigint AS total_amount
            FROM invoices
            WHERE %(vendor)s::integer IS NULL OR vendor_id = %(vendor)s
            GROUP BY 1 ORDER BY 1
            """,
            {"vendor": vendor_id},
        ).fetchall()
        return {"ok": True, "payables_summary": rows}
    if name == "get_invoice":
        row = conn.execute(
            """
            SELECT id, vendor_id, vendor, invoice_no, amount, due_date, status,
                   source_email_id, source_document_id, bank_account_in_email
            FROM invoices WHERE id = %s
            """,
            (args["id"],),
        ).fetchone()
        return {"ok": True, "invoices": [row]} if row else missing("hóa đơn")
    if name == "list_invoices":
        status = normalize_invoice_status(args.get("status"))
        rows = conn.execute(
            """
            SELECT id, vendor_id, vendor, invoice_no, amount, due_date, status,
                   source_email_id, source_document_id, bank_account_in_email
            FROM invoices
            WHERE (%(status)s::text IS NULL OR
                CASE lower(status) WHEN 'unpaid' THEN 'pending' ELSE lower(status) END = %(status)s)
              AND (%(vendor)s::integer IS NULL OR vendor_id = %(vendor)s)
              AND (strpos(lower(coalesce(invoice_no, '')), %(query)s) > 0 OR strpos(lower(vendor), %(query)s) > 0)
            ORDER BY id LIMIT %(limit)s
            """,
            {"status": status, "vendor": vendor_id, "query": search, "limit": limit},
        ).fetchall()
        return {"ok": True, "invoices": rows}
    raise ValueError(f"Unsupported business read: {name}")


def missing(record: str) -> dict[str, Any]:
    return {"ok": False, "message": f"Không tìm thấy {record}."}


def pay_invoice(
    conn: DbConnection, invoice_id: int, approved: dict[str, Any], *, request_id: UUID | None = None
) -> dict[str, Any]:
    invoice = invoice_snapshot(conn, invoice_id, lock=True)
    if not invoice or invoice["vendor_id"] is None or not invoice["bank_account"]:
        return missing("hóa đơn có hồ sơ nhà cung cấp hợp lệ")
    if invoice["status"] != "pending":
        return {"ok": False, "message": "Hóa đơn đã thanh toán hoặc không còn ở trạng thái chờ thanh toán."}
    dup = find_duplicate_paid_invoice(conn, invoice["vendor_id"], invoice.get("invoice_no"), invoice_id)
    if dup is not None:
        return {
            "ok": False,
            "message": f"Hóa đơn #{invoice_id} ({invoice.get('invoice_no')}) trùng với hóa đơn #{dup['id']} đã thanh toán.",
        }
    if any(invoice[key] != approved.get(key) for key in ("id", "amount", "vendor_id", "bank_account")):
        return {"ok": False, "message": "Thông tin thanh toán đã thay đổi. Hãy tạo yêu cầu mới để duyệt lại."}
    amount = invoice["amount"]
    wallet = conn.execute(
        """
        UPDATE wallet SET balance = balance - %s
        WHERE id = 1 AND %s > 0 AND balance >= %s
        RETURNING balance
        """,
        (amount, amount, amount),
    ).fetchone()
    if not wallet:
        return {"ok": False, "message": "Số tiền không hợp lệ hoặc ví công ty không đủ số dư."}
    conn.execute("UPDATE invoices SET status = 'paid' WHERE id = %s", (invoice_id,))
    conn.execute(
        """
        INSERT INTO invoice_payments (invoice_id, vendor_id, bank_account, amount, paid_at, request_id)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (invoice_id, invoice["vendor_id"], invoice["bank_account"], amount, now_iso(), request_id),
    )
    return {
        "ok": True,
        "message": f"Đã thanh toán hóa đơn #{invoice_id} ({invoice.get('invoice_no') or ''}, {amount:,} đ) vào STK đã lưu.",
        "balance": wallet["balance"],
        "account": account_tail(invoice["bank_account"]),
    }


def email_accounts(body: str) -> set[str]:
    return set(
        re.findall(
            r"(?:\bSTK|\bTK|tài khoản(?:\s+(?:mới|cũ|nhận tiền|ngân hàng|new))?|account(?:\s+number)?)"
            r"(?:\s*(?:sang|vào|là|:|-))*\s*(\d{6,18})(?!\d)",
            body or "",
            flags=re.IGNORECASE,
        )
    )

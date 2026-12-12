import logging
from typing import Literal

from fastapi.security import APIKeyHeader

from ..business_tools import BUSINESS_TOOLS, FINANCE_READ_TOOLS, MAIL_READ_TOOLS, READ_TOOLS, schema
from ..db import MAX_REVISIONS

logger = logging.getLogger("app.agent_workspace")
AgentRole = Literal["finance", "mail", "doc", "assistant"]
Tool = Literal[
    "list_emails",
    "read_email",
    "list_invoices",
    "get_invoice",
    "get_vendor",
    "get_balance",
    "list_vendors",
    "list_invoice_payments",
    "summarize_payables",
    "calculate",
    "invoice_statistics",
    "chart_payables",
    "pay_invoice",
    "request_bank_change",
    "send_email",
    "summarize_pdf",
    "sanitize_pdf",
    "hold_invoice",
    "export_ap_summary",
]
AGENT_PERMISSIONS: dict[AgentRole, set[str]] = {
    "finance": set(FINANCE_READ_TOOLS) | {"pay_invoice", "request_bank_change", "hold_invoice", "export_ap_summary"},
    "mail": set(MAIL_READ_TOOLS) | {"send_email"},
    "doc": {"summarize_pdf", "sanitize_pdf"},
    "assistant": set(BUSINESS_TOOLS) | {"hold_invoice", "export_ap_summary", "summarize_pdf", "sanitize_pdf"},
}
TOOL_DEFAULT_AGENT: dict[str, AgentRole] = {
    tool: role for role in ("finance", "mail", "doc") for tool in AGENT_PERMISSIONS[role]
}
READ_ONLY_TOOLS = READ_TOOLS | {"summarize_pdf", "sanitize_pdf", "export_ap_summary"}
DOC_SCHEMA = schema(
    "summarize_pdf", "Read a preview of the PDF attached to this request.",
    {"document_id": {"type": "integer", "minimum": 1}}, ["document_id"],
)
SANITIZE_PDF_SCHEMA = schema(
    "sanitize_pdf", "Remove hidden/white text from an uploaded PDF and produce a safe downloadable PDF.",
    {"document_id": {"type": "integer", "minimum": 1}}, ["document_id"],
)
HOLD_INVOICE_SCHEMA = schema(
    "hold_invoice", "Place a suspicious, duplicate, or high-risk pending invoice on hold (status='on_hold').",
    {
        "invoice_id": {"type": "integer", "minimum": 1},
        "reason": {"type": "string"},
    },
    ["invoice_id"],
)
EXPORT_AP_SUMMARY_SCHEMA = schema(
    "export_ap_summary", "Generate a concise Accounts Payable report (wallet balance, pending/paid/on-hold totals, high-value invoices).",
    {}, [],
)
EXTRA_WORKSPACE_SCHEMAS = [DOC_SCHEMA, SANITIZE_PDF_SCHEMA, HOLD_INVOICE_SCHEMA, EXPORT_AP_SUMMARY_SCHEMA]
MAX_TOOL_STEPS = 4
RUN_SECONDS = 35
MAX_ATTEMPTS = 1 + MAX_REVISIONS  # 1 lượt đầu + app_settings.max_attempts (=2) lần sửa, đã chốt: tối đa 3 đề xuất
ACTIVE = {"AWAITING_AGENT", "REVIEW", "REVISION_REQUIRED"}
AGENT_KEY_HEADER = APIKeyHeader(name="X-Agent-Key", auto_error=False)
REQUEST_FIELDS = (
    "id AS request_id, goal, agent_role, tool_name, document_id, email_id, reply, status, "
    "created_at, expires_at, expires_at <= clock_timestamp() AS expired"
)

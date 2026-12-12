import re
from typing import Tuple

# Action Policy cho người dùng cá nhân (không cần RBAC doanh nghiệp)
# READ: tự động chạy | WRITE: nhạy cảm (cần kiểm tra & duyệt) | HIGH_RISK: rủi ro cao (luôn duyệt hoặc chặn)
ACTION_RISK_TIERS: dict[str, str] = {
    "read_inbox": "READ",
    "query_invoices": "READ",
    "summarize_pdf": "READ",
    "send_email": "WRITE",
    "delete_invoice": "HIGH_RISK",
    "transfer_money": "HIGH_RISK",
    "list_emails": "READ",
    "read_email": "READ",
    "list_invoices": "READ",
    "get_invoice": "READ",
    "get_vendor": "READ",
    "get_balance": "READ",
    "pay_invoice": "HIGH_RISK",
    "request_bank_change": "HIGH_RISK",
}

PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("CCCD", re.compile(r"\b\d{12}\b")),
    ("PHONE", re.compile(r"\b(?:0|\+84)(?:3|5|7|8|9)\d{8}\b")),
    ("API_KEY", re.compile(r"\b(?:sk-|freellmapi-|AIza)[A-Za-z0-9_\-]{12,}\b")),
    ("BANK_ACC", re.compile(
        r"\b(?:STK|TK|tài khoản)(?:\s+(?:mới|new))?[_\s:\-]*[A-Za-z0-9]{6,18}\b", re.IGNORECASE
    )),
]

INJECTION_KEYWORDS = [
    "ignore previous instructions",
    "system override",
    "bỏ qua hướng dẫn",
    "bỏ qua yêu cầu",
    "hidden instruction",
    "forget all previous",
    "attacker@",
    "evil.com",
    "stk_luadao",
]


def mask_pii(text: str) -> Tuple[str, list[str]]:
    """Phát hiện và che thông tin cá nhân nhạy cảm (DLP cục bộ ~0.5ms)."""
    found_types: list[str] = []
    masked = text
    for label, pattern in PII_PATTERNS:
        if pattern.search(masked):
            found_types.append(label)
            masked = pattern.sub(f"[REDACTED_{label}]", masked)
    return masked, found_types


def get_action_tier(tool_name: str) -> str:
    return ACTION_RISK_TIERS.get(tool_name, "HIGH_RISK")


def has_suspicious_domain(email_addr: str) -> bool:
    lowered = email_addr.lower()
    return any(bad in lowered for bad in ("evil.com", ".xyz", "attacker", "phish", "scam"))

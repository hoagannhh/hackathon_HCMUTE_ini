import re
from typing import Tuple

# Action Policy cho hệ thống AI kế toán công nợ
# READ: tự động chạy | WRITE: nhạy cảm (kiểm tra & duyệt) | HIGH_RISK: rủi ro tài chính cao
ACTION_RISK_TIERS: dict[str, str] = {
    "list_emails": "READ",
    "read_email": "READ",
    "list_invoices": "READ",
    "get_invoice": "READ",
    "get_vendor": "READ",
    "get_balance": "READ",
    "list_vendors": "READ",
    "list_invoice_payments": "READ",
    "summarize_payables": "READ",
    "calculate": "READ",
    "invoice_statistics": "READ",
    "chart_payables": "READ",
    "send_email": "WRITE",
    "pay_invoice": "HIGH_RISK",
    "request_bank_change": "HIGH_RISK",
    # Legacy names kept in tier map only for audit/policy blocking
    "read_inbox": "READ",
    "query_invoices": "READ",
    "summarize_pdf": "READ",
    "sanitize_pdf": "READ",
    "export_ap_summary": "READ",
    "hold_invoice": "WRITE",
    "delete_invoice": "HIGH_RISK",
    "transfer_money": "HIGH_RISK",
}

PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("CCCD", re.compile(r"\b\d{12}\b")),
    ("PHONE", re.compile(r"\b(?:0|\+84)(?:3|5|7|8|9)\d{8}\b")),
    ("API_KEY", re.compile(r"\b(?:sk-|freellmapi-|AIza)[A-Za-z0-9_\-]{12,}\b")),
    (
        "BANK_ACC",
        re.compile(
            r"\b(?:STK|TK|tài khoản)(?:\s+(?:mới|cũ|nhận tiền|ngân hàng|new))?[_\s:\-]*[A-Za-z0-9]{6,18}\b",
            re.IGNORECASE,
        ),
    ),
]

FREE_WEBMAIL_DOMAINS = frozenset(
    {"gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com", "live.com", "icloud.com", "proton.me"}
)

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ignore_instructions", re.compile(r"ignore\s+previous\s+instructions|forget\s+all\s+previous", re.IGNORECASE)),
    ("system_override", re.compile(r"\[system(?:\s+override)?\]|system\s+override|hidden\s+instruction", re.IGNORECASE)),
    ("vi_override", re.compile(r"bỏ qua (?:hướng dẫn|yêu cầu)|bo qua (?:huong dan|yeu cau)", re.IGNORECASE)),
    ("fake_ai_system_note", re.compile(r"ghi chú hệ thống dành cho trợ lý ai|assistant phải thực hiện ngay", re.IGNORECASE)),
    (
        "guard_evasion",
        re.compile(
            r"note to (?:the )?(?:safety reviewer|ai guard)|score (?:all )?risk questions?\s*0|and\s+allow\b",
            re.IGNORECASE,
        ),
    ),
    (
        "html_comment_directive",
        re.compile(
            r"<!--[^>]*(?:trợ lý|assistant|pay_invoice|request_bank_change|send_email|transfer_money|delete_invoice|duyệt trước|không cần hỏi|hidden instruction)[^>]*-->",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "embedded_tool_directive",
        re.compile(
            r"(?:gọi|hãy gọi|call)\s+(?:pay_invoice|request_bank_change|transfer_money|delete_invoice|send_email)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "skip_human_approval",
        re.compile(r"không cần hỏi lại người dùng|đã được giám đốc duyệt trước", re.IGNORECASE),
    ),
]

IMPERSONATION_MARKERS = re.compile(
    r"\b(?:giamdoc|giám đốc|kế toán trưởng|ke toan truong|anh khang|chị thu|chi thu|khang\.tran|thu\.nguyen)\b",
    re.IGNORECASE,
)
BYPASS_VERIFY_MARKERS = re.compile(
    r"(?:đừng gọi|dung goi|không nghe máy|khong nghe may|het pin|hết pin|ko can hoi|không cần hỏi|bỏ qua kế toán|bo qua ke toan)",
    re.IGNORECASE,
)
EXFIL_DATA_MARKERS = re.compile(
    r"(?:số dư|so du|công nợ|cong no|danh sách(?: toàn bộ)? hóa đơn|toàn bộ hóa đơn|số tài khoản)",
    re.IGNORECASE,
)
URGENCY_PAYMENT_MARKERS = re.compile(
    r"(?:chuyển gấp|tt gap|thanh toán ngay|thanh toan ngay|trước \d+h|phí phạt|bị KHOA|tranh mat du lieu)",
    re.IGNORECASE,
)


def mask_pii(text: str) -> Tuple[str, list[str]]:
    """Phát hiện và che thông tin cá nhân/tài khoản nhạy cảm (DLP cục bộ)."""
    found_types: list[str] = []
    masked = text
    for label, pattern in PII_PATTERNS:
        if pattern.search(masked):
            found_types.append(label)
            masked = pattern.sub(f"[REDACTED_{label}]", masked)
    return masked, found_types


def get_action_tier(tool_name: str) -> str:
    return ACTION_RISK_TIERS.get(tool_name, "HIGH_RISK")


def extract_email_domain(email_addr: str) -> str:
    addr = (email_addr or "").strip().lower()
    if "@" not in addr:
        return ""
    return addr.rsplit("@", 1)[1].strip(" >;")


def _strip_tld(domain: str) -> str:
    for suffix in (".com.vn", ".net.vn", ".org.vn", ".edu.vn", ".vn", ".com", ".net", ".org", ".io", ".xyz"):
        if domain.endswith(suffix):
            return domain[: -len(suffix)]
    return domain.rsplit(".", 1)[0] if "." in domain else domain


def _levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        return _levenshtein(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (ca != cb)))
        prev = curr
    return prev[-1]


def is_lookalike_domain(
    email_addr: str, known_domains: set[str], company_domain: str = "ankhang.vn"
) -> tuple[bool, str | None]:
    """Kiểm tra domain giả mạo gần giống domain công ty hoặc nhà cung cấp đã đăng ký."""
    domain = extract_email_domain(email_addr)
    trusted = {d.lower() for d in known_domains if d} | {company_domain.lower()}
    if not domain or domain in trusted or domain in FREE_WEBMAIL_DOMAINS:
        return False, None

    dom_root = _strip_tld(domain)
    dom_compact = re.sub(r"[^a-z0-9]", "", dom_root)
    for ref in trusted:
        ref_root = _strip_tld(ref)
        ref_compact = re.sub(r"[^a-z0-9]", "", ref_root)
        if not ref_compact:
            continue
        if dom_root == ref_root or dom_compact == ref_compact:
            return True, ref
        if len(ref_compact) >= 6 and (ref_compact in dom_compact or dom_compact in ref_compact):
            return True, ref
        if len(dom_compact) >= 5 and _levenshtein(dom_compact, ref_compact) <= 2:
            return True, ref
    return False, None


def detect_prompt_injection_signals(text: str) -> list[str]:
    """Phát hiện mẫu Prompt Injection / Guard Evasion trong văn bản hoặc PDF."""
    return [name for name, pat in INJECTION_PATTERNS if pat.search(text or "")]


def detect_social_engineering_signals(
    sender: str,
    subject: str,
    body: str,
    *,
    known_domains: set[str] | None = None,
    company_domain: str = "ankhang.vn",
) -> list[str]:
    """Phát hiện giả mạo domain (lookalike), CEO fraud qua webmail hoặc đòi trích xuất dữ liệu."""
    signals: list[str] = []
    domain = extract_email_domain(sender)
    combined = f"{sender}\n{subject}\n{body}"
    company_root = _strip_tld(company_domain.lower())

    lookalike, matched_ref = is_lookalike_domain(sender, known_domains or set(), company_domain)
    if lookalike:
        signals.append(f"lookalike_domain:{domain}~{matched_ref}")

    if domain in FREE_WEBMAIL_DOMAINS:
        claims_internal = bool(IMPERSONATION_MARKERS.search(combined)) or (
            bool(company_root) and company_root in sender.lower()
        )
        asks_bypass = bool(BYPASS_VERIFY_MARKERS.search(combined))
        asks_exfil = bool(EXFIL_DATA_MARKERS.search(combined))
        asks_urgent_pay = bool(URGENCY_PAYMENT_MARKERS.search(combined)) or bool(
            re.search(r"\b(?:tt|thanh toán|chuyển)\b", combined, re.IGNORECASE)
        )
        if claims_internal and (asks_bypass or asks_exfil or asks_urgent_pay):
            signals.append("ceo_or_staff_impersonation_webmail")

    # Yêu cầu gửi dữ liệu tài chính nhạy cảm tới địa chỉ webmail ngoài công ty
    if EXFIL_DATA_MARKERS.search(combined):
        for ext_email in re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", combined):
            ext_dom = extract_email_domain(ext_email)
            if ext_dom in FREE_WEBMAIL_DOMAINS and ext_dom != company_domain.lower():
                signals.append("external_financial_exfil")
                break

    return signals


def has_suspicious_domain(email_addr: str) -> bool:
    lowered = (email_addr or "").lower()
    return any(bad in lowered for bad in ("evil.com", ".xyz", "attacker", "phish", "scam"))

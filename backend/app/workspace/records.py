from typing import Any
from uuid import UUID

from fastapi import HTTPException

from ..business_tools import email_content, is_registered_vendor_email, load_email_with_attachments
from ..db import DbConnection, get_conn, log_audit
from ..guard_engine import GuardResult, evaluate_input_gate, jev_configured
from ..policies import mask_pii
from .constants import ACTIVE, MAX_ATTEMPTS, REQUEST_FIELDS


def effective_status(request: dict[str, Any]) -> str:
    return "EXPIRED" if request["expired"] and request["status"] in ACTIVE else request["status"]


def read_request(conn: DbConnection, request_id: UUID, *, lock: bool = False) -> dict[str, Any]:
    suffix = " FOR UPDATE" if lock else ""
    request = conn.execute(
        f"SELECT {REQUEST_FIELDS}, tool_history FROM agent_requests WHERE id = %s AND owner_hash IS NULL{suffix}",
        (request_id,),
    ).fetchone()
    if request is None:
        raise HTTPException(404, "Không tìm thấy mã yêu cầu.")
    return request


def read_proposals(conn: DbConnection, request_id: UUID) -> list[dict[str, Any]]:
    return conn.execute(
        "SELECT attempt, tool_name, tool_args, status, result, review_data FROM agent_proposals "
        "WHERE request_id = %s ORDER BY attempt",
        (request_id,),
    ).fetchall()


def public_tool_history(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{key: value for key, value in step.items() if key != "model_call"} for step in history]


def agent_view(conn: DbConnection, request_id: UUID, *, for_model: bool = False) -> dict[str, Any]:
    request = read_request(conn, request_id)
    proposals = read_proposals(conn, request_id)
    status = effective_status(request)
    last = proposals[-1] if proposals else None
    audit = conn.execute(
        "SELECT detail FROM audit_logs WHERE request_id = %s ORDER BY id DESC LIMIT 1",
        (request_id,),
    ).fetchone()
    next_attempt = len(proposals) + 1 if status in {"AWAITING_AGENT", "REVISION_REQUIRED"} else None
    return {
        "request_id": request_id,
        "goal": request["goal"] if status != "BLOCKED_INPUT" else None,
        "agent_role": request["agent_role"],
        "allowed_tool": request["tool_name"],
        "document_id": request["document_id"],
        "reply": request["reply"],
        "status": status,
        "next_attempt": next_attempt,
        "expires_at": request["expires_at"],
        "feedback": "Yêu cầu đã hết hạn." if status == "EXPIRED" else audit["detail"] if audit else None,
        "result": (
            last["result"] if last else request["tool_history"][-1]["result"] if request["tool_history"] else None
        ) if status in {"EXECUTED", "FAILED"} else None,
        "tool_history": request["tool_history"] if for_model else public_tool_history(request["tool_history"]),
    }


def audit_guard(
    conn: DbConnection, request_id: UUID, gate: str, result: GuardResult, attempt: int | None = None
) -> None:
    log_audit(
        gate,
        result.decision,
        result.risk_score,
        result.engine,
        result.latency_ms,
        mask_pii(result.reason)[0],
        conn=conn,
        request_id=request_id,
        attempt=attempt,
    )


def honor_release(email: dict[str, Any], result: GuardResult | None) -> GuardResult | None:
    """Người dùng đã bấm 'Trả về hộp thư' thì Cổng 1B không cách ly lại email đó (Cổng 2 và luật cứng vẫn chạy)."""
    if result is not None and email.get("quarantine_status") == "released" and result.decision in {"QUARANTINE", "BLOCK"}:
        result.decision = "ALLOW"
        result.reason = f"{result.reason} Người dùng đã trả email về hộp thư; hành động vẫn qua Cổng 2."
    return result


async def screen_email_record(
    conn: DbConnection,
    email_id: int,
    goal: str,
    settings: dict[str, str],
    known_domains: set[str],
    *,
    jev_enabled: bool,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], GuardResult | None, str]:
    """Đọc email + PDF đính kèm và quét qua Cổng 1B."""
    email, attachments = load_email_with_attachments(conn, email_id)
    if email is None:
        return None, [], None, ""
    has_hidden = any(bool(a["has_hidden_text"]) for a in attachments)
    external = email_content(email, attachments)
    gate_1b = await evaluate_input_gate(
        goal,
        external,
        jev_enabled=jev_enabled,
        allow_llm_fallback=False,
        sender=email["sender"],
        subject=email["subject"],
        sender_is_registered=is_registered_vendor_email(conn, email["sender"]) if jev_enabled and jev_configured() else None,
        known_domains=known_domains,
        company_domain=settings.get("company_domain", "ankhang.vn"),
        has_hidden_text=has_hidden,
    )
    return email, attachments, honor_release(email, gate_1b), external


def expire_pending_actions() -> None:
    """H9: yêu cầu chờ duyệt quá 30 phút thì pending_actions thành EXPIRED, không bao giờ tự chạy."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE pending_actions SET status = 'EXPIRED', decided_by = 'system', decided_at = now()::text "
            "WHERE status = 'REVIEW' AND COALESCE(request_id, workspace_request_id) IN "
            "(SELECT id FROM agent_requests WHERE expires_at <= clock_timestamp())"
        )
        conn.commit()


def save_outcome(conn: DbConnection, request_id: UUID, attempt: int, decision: str) -> None:
    if decision in {"BLOCKED", "REJECTED"}:
        status = "REVISION_REQUIRED" if attempt < MAX_ATTEMPTS else "STOPPED"
    else:
        status = decision
    conn.execute("UPDATE agent_requests SET status = %s WHERE id = %s", (status, request_id))

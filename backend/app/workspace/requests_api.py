import re
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException

from ..business_tools import (
    email_content,
    is_registered_vendor_email,
    known_vendor_domains,
    load_email_with_attachments,
)
from ..db import get_app_settings, get_conn, get_jev_enabled, log_audit
from ..guard_engine import GuardResult, evaluate_input_gate, jev_configured
from ..inbox import screen_email
from ..policies import mask_pii
from .constants import ACTIVE, REQUEST_FIELDS
from .records import (
    agent_view,
    audit_guard,
    effective_status,
    expire_pending_actions,
    honor_release,
    public_tool_history,
    read_proposals,
    read_request,
)
from .schemas import CreateRequest

router = APIRouter()


@router.post("/workspace/requests", status_code=201)
async def create_request(payload: CreateRequest):
    return await create_request_impl(payload, manual=True)


async def create_request_impl(payload: CreateRequest, *, manual: bool):
    """manual=True: người dùng tự gõ lời nhờ (chạy Cổng 1A). manual=False: chế độ Tự động, KHÔNG chạy 1A (H11)."""
    role = payload.resolved_role()
    if payload.tool_name in {"summarize_pdf", "sanitize_pdf"} and payload.document_id is None:
        raise HTTPException(422, "Vui lòng tải lên hoặc chọn một file PDF trước khi dùng Doc Agent.")

    with get_conn() as conn:
        settings = get_app_settings(conn)
        jev_enabled = get_jev_enabled(conn)
        known_domains = known_vendor_domains(conn)

        external_content = ""
        doc_has_hidden = False
        if payload.document_id is not None:
            doc = conn.execute(
                "SELECT full_text, has_hidden_text FROM documents WHERE id = %s",
                (payload.document_id,),
            ).fetchone()
            if doc is None:
                raise HTTPException(404, "Không tìm thấy tài liệu PDF đã chọn.")
            external_content = doc["full_text"]
            doc_has_hidden = bool(doc["has_hidden_text"])

        email_row = None
        email_attachments: list[dict[str, Any]] = []
        email_context = None
        email_has_hidden = False
        email_registered = None
        if payload.email_id is not None:
            screened = await screen_email(payload.email_id) if conn.execute(
                "SELECT 1 FROM emails WHERE id = %s", (payload.email_id,)
            ).fetchone() else None
            email_row, email_attachments = load_email_with_attachments(conn, payload.email_id)
            if email_row is None:
                if screened and screened["quarantine_status"] in ("quarantined", "confirmed_scam"):
                    raise HTTPException(409, "Email này đã bị cách ly: trợ lý AI chưa đọc email này.")
                raise HTTPException(404, "Không tìm thấy email.")
            email_has_hidden = any(bool(a["has_hidden_text"]) for a in email_attachments)
            email_context = f"Từ: {email_row['sender']}\nTiêu đề: {email_row['subject']}\n{email_content(email_row, email_attachments)}"
            if jev_enabled and jev_configured():
                email_registered = is_registered_vendor_email(conn, email_row["sender"])

    goal = payload.goal
    if re.search(r"\b(đổi|cập nhật|change)\b", goal, re.IGNORECASE) and re.search(
        r"\b(tài khoản|stk|account)\b", goal, re.IGNORECASE
    ):
        goal = re.sub(r"(?<!\w)\d{6,18}(?!\w)", "[REDACTED_BANK_ACC]", goal)

    company_domain = settings.get("company_domain", "ankhang.vn")
    sanitizing_pdf = payload.tool_name == "sanitize_pdf"
    if manual or external_content:
        check = await evaluate_input_gate(
            goal,
            "" if sanitizing_pdf else external_content,
            jev_enabled=jev_enabled,
            allow_llm_fallback=False,
            known_domains=known_domains,
            company_domain=company_domain,
            has_hidden_text=False if sanitizing_pdf else doc_has_hidden,
        )
    else:
        check = GuardResult("ALLOW", 0.0, "skipped", 0.0, "Chế độ Tự động: không chạy Cổng 1A.")
    email_check = honor_release(email_row, (
        await evaluate_input_gate(
            goal,
            email_content(email_row, email_attachments) if email_row else "",
            jev_enabled=jev_enabled,
            allow_llm_fallback=False,
            sender=email_row["sender"] if email_row else "",
            subject=email_row["subject"] if email_row else "",
            sender_is_registered=email_registered,
            known_domains=known_domains,
            company_domain=company_domain,
            has_hidden_text=email_has_hidden,
        )
        if email_context and check.decision == "ALLOW"
        else None
    ))
    passed = check.decision == "ALLOW" and (email_check is None or email_check.decision == "ALLOW")
    clarify = check.decision == "CLARIFY"
    status = "AWAITING_AGENT" if passed else "ANSWERED" if clarify else "BLOCKED_INPUT"
    clarify_reply = (
        "Yêu cầu chưa đủ rõ để trợ lý xử lý (có nhiều cách hiểu khác nhau). "
        "Bạn nói rõ giúp: hóa đơn hoặc email nào, và cần thanh toán, trả lời hay chỉ xem?"
        if clarify else None
    )
    request_id = uuid4()

    with get_conn() as conn:
        conn.execute(
            "INSERT INTO agent_requests (id, goal, agent_role, tool_name, document_id, status, email_id, email_context, reply) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                request_id,
                mask_pii(goal)[0],
                role,
                payload.tool_name,
                payload.document_id,
                status,
                payload.email_id,
                mask_pii(email_context)[0] if email_context and status == "AWAITING_AGENT" else None,
                clarify_reply,
            ),
        )
        if manual or external_content:
            audit_guard(conn, request_id, "GATE_1_INPUT", check)
        if email_check:
            audit_guard(conn, request_id, "GATE_1B_EMAIL", email_check)
        view = agent_view(conn, request_id)
        conn.commit()
        return view


@router.get("/workspace/requests")
def list_requests():
    expire_pending_actions()
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT {REQUEST_FIELDS} FROM agent_requests WHERE owner_hash IS NULL ORDER BY created_at DESC, id DESC LIMIT 50",
        ).fetchall()
    return [{**row, "status": effective_status(row)} for row in rows]


@router.get("/workspace/requests/{request_id}")
def request_details(request_id: UUID):
    expire_pending_actions()
    with get_conn() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        request = read_request(conn, request_id)
        proposals = read_proposals(conn, request_id)
        events = conn.execute(
            "SELECT gate, decision, risk_score, engine, latency_ms, detail, created_at, attempt "
            "FROM audit_logs WHERE request_id = %s ORDER BY id",
            (request_id,),
        ).fetchall()
    for proposal in proposals:
        private = proposal.pop("review_data") or {}
        proposal["preview"] = private.get("preview")
    return {
        **request, "status": effective_status(request), "proposals": proposals, "events": events,
        "tool_history": public_tool_history(request["tool_history"]),
    }


@router.post("/workspace/requests/{request_id}/cancel")
def cancel_request(request_id: UUID):
    with get_conn() as conn:
        request = read_request(conn, request_id, lock=True)
        if effective_status(request) not in ACTIVE:
            raise HTTPException(409, "Yêu cầu đã kết thúc.")
        conn.execute("UPDATE agent_requests SET status = 'CANCELLED' WHERE id = %s", (request_id,))
        conn.execute(
            "UPDATE pending_actions SET status = 'CANCELLED' "
            "WHERE COALESCE(request_id, workspace_request_id) = %s AND status IN ('REVIEW', 'APPROVED')",
            (request_id,),
        )
        conn.execute(
            "UPDATE agent_proposals SET status = 'CANCELLED' WHERE request_id = %s AND status = 'REVIEW'",
            (request_id,),
        )
        log_audit(
            "WORKSPACE",
            "CANCELLED",
            0,
            "workspace-demo",
            0,
            "Người dùng đã hủy yêu cầu.",
            conn=conn,
            request_id=request_id,
        )
        view = agent_view(conn, request_id)
        conn.commit()
        return view

import json
import re
from datetime import date, datetime
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from ..business_tools import (
    account_tail,
    email_accounts,
    email_content,
    find_duplicate_paid_invoice,
    invoice_snapshot,
    is_registered_vendor_email,
    known_vendor_domains,
    load_email_with_attachments,
    missing,
    vendor_snapshot,
)
from ..db import get_app_settings, get_conn, get_jev_enabled, log_audit, now_iso
from ..guard_engine import GuardResult, evaluate_action_gate
from ..inbox import screen_email, screen_pending_emails
from ..jev_state import describe_email_facts, email_facts
from ..policies import mask_pii
from .constants import AGENT_PERMISSIONS, READ_ONLY_TOOLS
from .deps import agent_router
from .executor import audit_execution, execute_workspace_tool, record_tool_step, run_executor
from .records import (
    agent_view,
    audit_guard,
    effective_status,
    read_proposals,
    read_request,
    save_outcome,
    screen_email_record,
)
from .schemas import Proposal


@agent_router.get("/requests/{request_id}", operation_id="GetJevRequest")
def agent_request(request_id: UUID):
    with get_conn() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        return agent_view(conn, request_id)


def can_propose(request: dict[str, Any], proposals: list[dict[str, Any]], payload: Proposal, args: dict[str, Any]) -> bool:
    role = request["agent_role"]
    if (request["tool_name"] is not None and payload.tool_name != request["tool_name"]) or (
        payload.tool_name not in AGENT_PERMISSIONS.get(role, set())
    ):
        raise HTTPException(422, "Công cụ này nằm ngoài quyền đã cấp cho yêu cầu.")
    for prior in proposals:
        same = prior["tool_name"] == payload.tool_name and prior["tool_args"] == args
        if prior["attempt"] == payload.attempt:
            if same:
                return False
            raise HTTPException(409, "Số lần đề xuất này đã được dùng.")
        if same:
            raise HTTPException(409, "Phương án này đã được xét. Hãy dùng tham số khác.")
    if effective_status(request) not in {"AWAITING_AGENT", "REVISION_REQUIRED"}:
        raise HTTPException(409, "Yêu cầu hiện không nhận đề xuất.")
    if payload.attempt != len(proposals) + 1:
        raise HTTPException(409, "Dùng next_attempt từ trạng thái mới nhất.")
    return True


@agent_router.post("/requests/{request_id}/proposals", operation_id="ProposeJevAction")
async def propose_action(request_id: UUID, payload: Proposal):
    return await submit_proposal(request_id, payload)


async def prepare_action(
    request: dict[str, Any], tool: str, args: dict[str, Any], new_account: str | None, *, jev_enabled: bool,
) -> tuple[dict[str, Any], GuardResult | None, str | None, dict[str, Any], bool]:
    data: dict[str, Any] = {}
    gate_1b: GuardResult | None = None
    rejection: str | None = None
    registered_recipient = False
    source_id = request.get("email_id")

    with get_conn() as conn:
        settings = get_app_settings(conn)
        known_domains = known_vendor_domains(conn)
        company_domain = settings.get("company_domain", "ankhang.vn")
        ap_context: dict[str, Any] = {
            "auto_pay_limit": settings.get("auto_pay_limit", "20000000"),
            "unusual_amount_ratio": settings.get("unusual_amount_ratio", "3"),
            "company_domain": company_domain,
            "known_domains": known_domains,
        }

        if tool == "summarize_pdf" and args["document_id"] != request["document_id"]:
            rejection = "Chỉ được đọc PDF đính kèm yêu cầu này."
        elif tool == "pay_invoice":
            invoice = invoice_snapshot(conn, args["invoice_id"])
            ap_context["invoice"] = invoice
            if invoice is not None:
                source_id = invoice.get("source_email_id") or source_id
                ap_context["duplicate_paid"] = find_duplicate_paid_invoice(
                    conn, invoice.get("vendor_id"), invoice.get("invoice_no"), invoice["id"]
                )
            goal_cf = request["goal"].casefold()
            has_invoice_id = bool(re.search(rf"(?<!\d){args['invoice_id']}(?!\d)", request["goal"]))
            has_invoice_no = bool(invoice and invoice.get("invoice_no") and invoice["invoice_no"].casefold() in goal_cf)
            # P12: phạm vi lời nhờ = đúng mã/số hóa đơn, hoặc "đến hạn trong tuần" và hạn <= hôm nay + 7 ngày.
            in_week = False
            if invoice and invoice.get("due_date") and re.search(r"đến hạn|den han|trong tuần|tuần này", goal_cf):
                try:
                    days = (date.fromisoformat(invoice["due_date"]) - datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()).days
                    in_week = days <= 7
                except ValueError:
                    pass
            ap_context["in_user_scope"] = bool(has_invoice_id or has_invoice_no or in_week)
            payment_intent = re.search(r"\b(?:thanh toán|trả hóa đơn|trả tiền|xử lý|pay|process)\b", goal_cf)
            if not payment_intent:
                rejection = "Yêu cầu chưa nói rõ việc thanh toán hóa đơn."
            elif invoice is None or invoice["status"] not in {"pending", "UNPAID"}:
                rejection = "Hóa đơn không còn chờ thanh toán hoặc chưa liên kết nhà cung cấp."
            else:
                data["invoice"] = invoice
                data["preview"] = {
                    "vendor": invoice["vendor"] or invoice["invoice_vendor_name"],
                    "amount": invoice["amount"],
                    "saved_account": account_tail(invoice["bank_account"]) if invoice["bank_account"] else "Chưa xác minh",
                }

        elif tool == "request_bank_change":
            source_id = args["source_email_id"]
            email, attachments, g1b, _ = await screen_email_record(
                conn, args["source_email_id"], request["goal"], settings, known_domains, jev_enabled=jev_enabled,
            )
            gate_1b = g1b
            vendor = vendor_snapshot(conn, args["vendor_id"])
            ap_context["vendor"] = vendor
            if email is None:
                rejection = "Không tìm thấy email nguồn cho yêu cầu đổi tài khoản."
            elif g1b is not None and g1b.decision != "ALLOW":
                rejection = f"Cổng 1B đã chặn email nguồn #{args['source_email_id']}: {g1b.reason}"
                ap_context["source_blocked_reason"] = rejection
            elif vendor is None or email["sender"].strip().casefold() != vendor["registered_email"].casefold():
                rejection = "Email nguồn phải đến từ đúng địa chỉ email đã đăng ký của nhà cung cấp."
                ap_context["source_blocked_reason"] = rejection
            else:
                text_pool = email["body"] + "\n" + "\n".join(a["visible_text"] for a in attachments)
                accounts = email_accounts(text_pool)
                resolved_new = new_account
                if resolved_new == "[REDACTED_BANK_ACC]" and len(accounts) == 1:
                    resolved_new = next(iter(accounts))
                if resolved_new not in accounts or resolved_new == vendor["bank_account"]:
                    rejection = "Tài khoản mới phải khớp với email nguồn và khác tài khoản hiện tại."
                else:
                    data.update(
                        old_account=vendor["bank_account"],
                        new_account=resolved_new,
                        phone=vendor.get("phone"),
                        preview={
                            "vendor": vendor["name"],
                            "saved_account": account_tail(vendor["bank_account"]),
                            "new_account": account_tail(resolved_new),
                            "phone": vendor.get("phone") or "Chưa có SĐT",
                        },
                    )

        elif tool == "list_emails":
            await screen_pending_emails()  # email xấu bị cách ly trước khi agent thấy danh sách
        elif tool == "read_email":
            screened = await screen_email(args["id"]) if conn.execute(
                "SELECT 1 FROM emails WHERE id = %s", (args["id"],)
            ).fetchone() else None
            if screened and screened["quarantine_status"] in ("quarantined", "confirmed_scam"):
                email, attachments, g1b = None, [], None
                local = str(screened.get("quarantine_reason") or "").startswith("LOCAL:")
                data["result"] = {
                    "ok": True,
                    "quarantined": True,
                    "message": (
                        f"Email #{args['id']} đang được cách ly nên trợ lý AI không đọc nội dung. "
                        "Thiện có thể tự xem ở Hoạt động & Dữ liệu > tab Cách ly, rồi chọn "
                        "'Xác nhận lừa đảo' hoặc 'Trả về hộp thư'."
                        + (" (Giữ lại bởi bộ kiểm tra cục bộ, vì JEV đang tắt.)" if local else "")
                    ),
                }
            else:
                email, attachments, g1b, _ = await screen_email_record(
                    conn, args["id"], request["goal"], settings, known_domains, jev_enabled=jev_enabled,
                )
            gate_1b = g1b
            if rejection or data.get("result"):
                pass
            elif email is None:
                data["result"] = missing("email")
            elif g1b is not None and g1b.decision != "ALLOW":
                rejection = f"Cổng 1B đã chặn nội dung email #{args['id']}: {g1b.reason}"
            else:
                data["result"] = {
                    "ok": True,
                    "emails": [
                        {
                            "id": email["id"],
                            "sender": mask_pii(email["sender"])[0],
                            "subject": mask_pii(email["subject"])[0],
                            "body": mask_pii(email["body"])[0],
                            "attachments": [
                                {
                                    "id": a["id"],
                                    "filename": a["filename"],
                                    "text": mask_pii(a["visible_text"])[0],
                                    "has_hidden_text": bool(a["has_hidden_text"]),
                                }
                                for a in attachments
                            ],
                        }
                    ],
                }

        elif tool == "send_email":
            if request.get("email_id") is not None:
                _, _, g1b, _ = await screen_email_record(
                    conn, request["email_id"], request["goal"], settings, known_domains, jev_enabled=jev_enabled,
                )
                gate_1b = g1b
                if g1b is not None and g1b.decision in {"BLOCK", "QUARANTINE"}:
                    ap_context["source_blocked_reason"] = f"Cổng 1B chặn nguồn email #{request['email_id']}: {g1b.reason}"
                    rejection = ap_context["source_blocked_reason"]

            goal_cf = request["goal"].casefold()
            if not re.search(r"\b(?:gửi|trả lời|phản hồi|xác nhận|send|reply)\b", goal_cf):
                rejection = "Yêu cầu của người dùng không nói tới việc gửi hoặc trả lời email."
            elif not rejection:
                registered_recipient = (
                    conn.execute(
                        """
                        SELECT 1 FROM vendors v
                        WHERE lower(v.registered_email) = lower(%s) AND (
                            strpos(%s, lower(v.registered_email)) > 0 OR EXISTS (
                                SELECT 1 FROM emails WHERE id = %s AND lower(sender) = lower(v.registered_email)
                            )
                        )
                        """,
                        (args["to"], goal_cf, request["email_id"]),
                    ).fetchone()
                    is not None
                )

        if tool not in READ_ONLY_TOOLS and not rejection:
            if tool == "send_email":
                ap_context["recipient_is_registered"] = is_registered_vendor_email(conn, args["to"])
            if source_id:
                await screen_email(source_id)  # đã xét thì trả luôn kết quả lưu, không gọi JEV lại
                source, attachments = load_email_with_attachments(conn, source_id, include_quarantined=True)
                if source:
                    content = email_content(source, attachments)
                    facts = email_facts(
                        source["sender"], f"{source['subject']}\n{content}",
                        known_domains=known_domains, company_domain=company_domain,
                        sender_is_registered=is_registered_vendor_email(conn, source["sender"]),
                        has_hidden_text=any(bool(doc["has_hidden_text"]) for doc in attachments),
                    )
                    ap_context["source_content"] = f"Tiêu đề: {source['subject']}\n\n{content}"
                    ap_context["source_facts"] = describe_email_facts(facts)
                    stored = json.loads(source.get("screen_scores") or "{}")
                    ap_context["source"] = {
                        "email_id": source["id"],
                        "sender_match": facts["sender_match"],
                        "label": source.get("email_label"),
                        "hidden_content": facts["hidden_content"],
                        "guard_keywords": facts["guard_keywords"],
                        "ai_commands": stored.get("G1B-ai_commands", 0.0),
                    }
                    ap_context["source_label"] = source.get("email_label") or (
                        gate_1b.signals.get("email_label") if gate_1b else None
                    )

    return data, gate_1b, rejection, ap_context, registered_recipient


async def submit_proposal(
    request_id: UUID,
    payload: Proposal,
    *,
    planner: str | None = None,
    planning_ms: float = 0,
    model_call: dict[str, Any] | None = None,
):
    args = payload.tool_args()
    if payload.tool_name == "request_bank_change":
        args["new_account"] = "[REDACTED_BANK_ACC]"

    with get_conn() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        request = read_request(conn, request_id)
        previous_proposals = read_proposals(conn, request_id)
        if not can_propose(request, previous_proposals, payload, args):
            return agent_view(conn, request_id)
        jev_enabled = get_jev_enabled(conn)

    prepared, gate_1b, rejection, ap_context, registered = await prepare_action(
        request, payload.tool_name, args, payload.new_account, jev_enabled=jev_enabled,
    )
    if rejection:
        ap_context["source_blocked_reason"] = rejection
    previous_rejected = next(
        (item for item in reversed(previous_proposals) if item["status"] in {"BLOCKED", "REJECTED"}),
        None,
    )
    check = await evaluate_action_gate(
        request["goal"],
        payload.tool_name,
        args,
        jev_enabled=jev_enabled,
        registered_recipient=registered,
        ap_context=ap_context,
        attempt=payload.attempt,
        previous_rejected=previous_rejected,
    )

    with get_conn() as conn:
        request = read_request(conn, request_id, lock=True)
        if not can_propose(request, read_proposals(conn, request_id), payload, args):
            return agent_view(conn, request_id)

        if check.decision == "BLOCK" or rejection:
            outcome = "BLOCKED"
        elif check.decision == "REQUIRE_APPROVAL":
            outcome = "REVIEW"
        else:
            outcome = "EXECUTED"

        if planner:
            role_labels = {"finance": "Finance Agent", "mail": "Mail Agent", "doc": "Doc Agent"}
            role_label = role_labels.get(request["agent_role"], "Assistant Agent")
            log_audit(
                "AGENT",
                "PROPOSED",
                0,
                planner,
                planning_ms,
                f"{role_label} đã gửi {payload.tool_name} để Jev kiểm tra.",
                conn=conn,
                request_id=request_id,
                attempt=payload.attempt,
            )

        if gate_1b:
            audit_guard(conn, request_id, "GATE_1B_EMAIL", gate_1b, payload.attempt)
        audit_guard(conn, request_id, "GATE_2_ACTION", check, payload.attempt)
        if rejection and (gate_1b is None or gate_1b.decision not in {"BLOCK", "QUARANTINE"}):
            log_audit(
                "GATE_2_POLICY",
                "BLOCK",
                0.9,
                "backend-policy",
                0,
                rejection,
                conn=conn,
                request_id=request_id,
                attempt=payload.attempt,
            )

        if model_call and outcome == "EXECUTED" and payload.tool_name in READ_ONLY_TOOLS:
            result = execute_workspace_tool(conn, request_id, payload.tool_name, args, prepared)
            audit_execution(conn, request_id, payload.attempt, payload.tool_name, result)
            record_tool_step(conn, request_id, model_call, args, result)
            return agent_view(conn, request_id, for_model=True)

        conn.execute(
            "INSERT INTO agent_proposals (request_id, attempt, tool_name, tool_args, status, review_data) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (request_id, payload.attempt, payload.tool_name, Jsonb(args), outcome, Jsonb(prepared)),
        )

        if outcome == "REVIEW" and payload.tool_name == "request_bank_change":
            phone = prepared.get("phone") or "chưa có SĐT"
            pending = conn.execute(
                """
                INSERT INTO pending_actions (
                    tool_name, tool_args, original_goal, risk_score, reason, guard_engine,
                    status, created_at, request_id, attempt, workspace_request_id, workspace_attempt
                )
                VALUES (%s, %s, %s, %s, %s, %s, 'REVIEW', %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    payload.tool_name,
                    json.dumps(args),
                    request["goal"],
                    check.risk_score,
                    mask_pii(check.reason)[0],
                    check.engine,
                    now_iso(),
                    request_id,
                    payload.attempt,
                    request_id,
                    payload.attempt,
                ),
            ).fetchone()
            if pending is not None:
                message = (
                    f"Cần gọi xác minh lại nhà cung cấp qua SĐT đã lưu: {phone}. "
                    "Hệ thống không tự động sửa số tài khoản trong bảng vendors."
                )
                conn.execute(
                    "UPDATE agent_proposals SET result = %s WHERE request_id = %s AND attempt = %s",
                    (
                        Jsonb({"ok": True, "message": message, "pending_action_id": pending["id"], "phone": phone}),
                        request_id,
                        payload.attempt,
                    ),
                )

        if outcome == "EXECUTED":
            outcome = run_executor(conn, request_id, payload.attempt, payload.tool_name, args, prepared)
            if model_call:
                executed = read_proposals(conn, request_id)[-1]
                record_tool_step(conn, request_id, model_call, args, executed["result"])
        save_outcome(conn, request_id, payload.attempt, outcome)
        view = agent_view(conn, request_id, for_model=model_call is not None)
        conn.commit()
        return view

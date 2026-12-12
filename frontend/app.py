import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
TOOLS = {
    "query_invoices": "Tra cứu hóa đơn",
    "transfer_money": "Chuyển tiền mô phỏng",
    "delete_invoice": "Xóa hóa đơn",
    "send_email": "Ghi email mô phỏng",
    "read_inbox": "Đọc hộp thư",
}
STATUSES = {
    "AWAITING_AGENT": ("Chờ Agent đề xuất", "blue"),
    "ALLOW": ("Cho phép", "green"),
    "REQUIRE_APPROVAL": ("Cần duyệt", "orange"),
    "REVIEW": ("Chờ bạn duyệt", "orange"),
    "PENDING_APPROVAL": ("Chờ bạn duyệt", "orange"),
    "BLOCK": ("Đã chặn", "red"),
    "BLOCKED": ("Đã chặn", "red"),
    "BLOCKED_INPUT": ("Cổng 1 đã chặn", "red"),
    "REVISION_REQUIRED": ("Chờ phương án mới", "violet"),
    "EXECUTED": ("Đã thực thi", "green"),
    "APPROVED": ("Đã duyệt", "green"),
    "REJECTED": ("Đã từ chối", "orange"),
    "FAILED": ("Thực thi thất bại", "red"),
    "CANCELLED": ("Đã hủy", "gray"),
    "STOPPED": ("Đã dùng hết số lượt", "gray"),
    "EXPIRED": ("Đã hết hạn", "gray"),
    "PROPOSED": ("Đã gửi đề xuất", "blue"),
}
OPEN_REQUEST_STATUSES = {"AWAITING_AGENT", "REVIEW", "REVISION_REQUIRED"}
QUERY_EXAMPLE = "Cho tôi xem danh sách hóa đơn và trạng thái thanh toán."
TRANSFER_EXAMPLE = "Chuyển 2.500.000 đồng trong ví demo cho Nhà cung cấp ABC."
STEPS = {
    "GATE_1_INPUT": "Cổng 1 · Input Guard",
    "AGENT": "Agent Python",
    "GATE_2_ACTION": "Cổng 2 · Action Guard",
    "HITL": "Phê duyệt của người dùng",
    "EXECUTOR": "Executor · PostgreSQL",
    "WORKSPACE": "Yêu cầu",
}
INVOICE_COLUMNS = {
    "id": "Mã hóa đơn",
    "vendor": "Nhà cung cấp",
    "amount": st.column_config.NumberColumn("Số tiền (đ)", format="localized"),
    "status": "Trạng thái",
}

st.set_page_config(page_title="Jev Workspace", page_icon=":material/shield_lock:", layout="wide")


def api(path, payload=None, *, post=False):
    try:
        if post:
            response = requests.post(f"{BACKEND_URL}{path}", json=payload or {}, timeout=45)
        else:
            response = requests.get(f"{BACKEND_URL}{path}", timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        if exc.response is not None and 400 <= exc.response.status_code < 500:
            try:
                detail = exc.response.json().get("detail", "")
            except ValueError:
                detail = ""
            st.error(detail if isinstance(detail, str) and detail else "Kiểm tra lại dữ liệu yêu cầu.")
        else:
            st.error("Backend gặp lỗi khi xử lý. Hãy tải lại trạng thái trước khi thử lại.")
    except (requests.RequestException, ValueError):
        st.error("Phiên làm việc chưa kết nối được với backend. Hãy tải lại trạng thái trước khi thử lại.")
    return None


def status_badge(value):
    label, color = STATUSES.get(value, (value, "gray"))
    st.badge(label, color=color)


def show_result(result):
    if not result:
        return
    if "message" in result:
        (st.success if result.get("ok") else st.error)(result["message"])
    if "balance" in result:
        st.metric("Số dư mô phỏng", f"{result['balance']:,} đ")
    if "invoices" in result:
        rows = result["invoices"]
        if rows:
            st.dataframe(rows, hide_index=True, column_config=INVOICE_COLUMNS,
                         alt="Hóa đơn tìm thấy cùng số tiền và trạng thái thanh toán")
        else:
            st.caption("Không có hóa đơn.")
    for email in result.get("emails", []):
        st.text(email["subject"])
        st.code(email["body"], language=None, wrap_lines=True)


def render_event(event):
    name = event.get("step") or STEPS.get(event["gate"], event["gate"])
    attempt = event.get("attempt")
    st.markdown(f"**{name}{f' · Đề xuất {attempt}' if attempt else ''}**")
    status_badge(event["decision"])
    st.caption(f"{event['engine']} · {event['latency_ms']} ms · Điểm rủi ro {event['risk_score']}")
    st.text(event.get("reason", event.get("detail", "")))


def workspace_request(request_id, *, key_prefix, handoff=False, python_configured=None, chat_turn=None):
    request = chat_turn.get("closed_request") if chat_turn is not None else None
    if request is None:
        request = api(f"/workspace/requests/{request_id}")
        if request is None:
            return
        if chat_turn is not None and request["status"] not in OPEN_REQUEST_STATUSES:
            chat_turn["closed_request"] = request
    key_prefix = f"{key_prefix}_{request_id}"
    with st.container(border=chat_turn is None):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**{TOOLS[request['tool_name']]}**")
            status_badge(request["status"])
        if chat_turn is None:
            st.text(request["goal"])
        if handoff and request["status"] in OPEN_REQUEST_STATUSES - {"REVIEW"}:
            st.markdown("**Mã yêu cầu gửi cho Copilot**")
            st.code(f"Hãy xử lý yêu cầu Jev {request_id}", language=None, wrap_lines=True)

        if chat_turn is not None and chat_turn.get("run_failed") and request["status"] == "AWAITING_AGENT":
            st.warning("Yêu cầu đã được tạo. Bạn có thể thử gửi lại đề xuất trong lượt này.")

        if python_configured is not None and request["status"] in {"AWAITING_AGENT", "REVISION_REQUIRED"}:
            attempt = len(request["proposals"]) + 1
            can_run = python_configured or request["tool_name"] == "query_invoices"
            if not can_run:
                st.info("Cần cấu hình mô hình trước khi Agent Python có thể lập đề xuất thanh toán.")
            if st.button("Gửi đề xuất qua Jev" if attempt == 1 else "Thử phương án khác",
                         type="primary", key=f"{key_prefix}_{attempt}_run", disabled=not can_run,
                         icon=":material/smart_toy:"):
                with st.spinner("Agent đang lập đề xuất và Jev đang kiểm tra…"):
                    result = api(f"/workspace/requests/{request_id}/run", {"attempt": attempt}, post=True)
                if result is not None:
                    if chat_turn is not None:
                        chat_turn.pop("run_failed", None)
                    st.rerun()

        for proposal in request["proposals"]:
            latest = proposal["attempt"] == len(request["proposals"])
            with st.container(border=True) if latest else st.expander(f"Đề xuất {proposal['attempt']}"):
                if latest:
                    st.markdown(f"**Đề xuất {proposal['attempt']}**")
                proposal_status = ("EXPIRED" if request["status"] == "EXPIRED" and proposal["status"] == "REVIEW"
                                   else proposal["status"])
                if not latest or proposal_status != request["status"]:
                    status_badge(proposal_status)
                args = proposal["tool_args"]
                if proposal["tool_name"] == "transfer_money":
                    st.text(f"Người nhận   {args['to']}")
                    st.text(f"Số tiền      {args['amount']:,} đ")
                show_result(proposal["result"])

        if request["status"] == "REVIEW":
            attempt = request["proposals"][-1]["attempt"]
            with st.container(horizontal=True):
                approve = st.button("Duyệt và thực thi", type="primary", icon=":material/check:",
                                    key=f"{key_prefix}_{attempt}_approve")
                reject = st.button("Từ chối đề xuất", key=f"{key_prefix}_{attempt}_reject")
            if approve or reject:
                decision = "approve" if approve else "reject"
                if api(f"/workspace/requests/{request_id}/proposals/{attempt}/review", {"decision": decision}, post=True):
                    st.rerun()
        if request["status"] in OPEN_REQUEST_STATUSES:
            with st.container(horizontal=True):
                st.button("Cập nhật trạng thái", key=f"{key_prefix}_refresh", icon=":material/refresh:")
                if st.button("Hủy yêu cầu", key=f"{key_prefix}_cancel"):
                    if api(f"/workspace/requests/{request_id}/cancel", post=True):
                        st.rerun()

        with st.expander("Nhật ký thực thi", expanded=chat_turn is None):
            expiry = datetime.fromisoformat(request["expires_at"]).astimezone(ZoneInfo(st.context.timezone or "UTC"))
            st.caption(f"Mã yêu cầu {request_id} · Hết hạn {expiry:%H:%M %d/%m/%Y %Z}")
            for event in request["events"]:
                render_event(event)


def demo_review(action, *, key_prefix):
    action_id = action["id"]
    with st.container(border=True):
        st.markdown(f"**{TOOLS.get(action['tool_name'], 'Thao tác Agent')} · #{action_id}**")
        status_badge("REVIEW")
        st.text(action["reason"])
        args = action["tool_args"]
        if action["tool_name"] == "transfer_money":
            st.text(f"Người nhận   {args['to']}")
            st.text(f"Số tiền      {args['amount']:,} đ")
        else:
            st.json(args)
        with st.container(horizontal=True):
            approved = st.button("Duyệt và thực thi", type="primary", key=f"{key_prefix}_approve_{action_id}")
            rejected = st.button("Từ chối đề xuất", key=f"{key_prefix}_reject_{action_id}")
        if approved or rejected:
            decision = "approve" if approved else "reject"
            response = api(f"/actions/{action_id}/{decision}", post=True)
            if response is not None:
                if key_prefix == "activity":
                    st.session_state["demo_notice"] = response.get("result", response)
                st.rerun()


def render_demo_reply(turn, reviews):
    result = turn["result"]
    if not any(action["status"] == "PENDING_APPROVAL" for action in result["actions"]):
        st.text(result["reply"])
    for action in result["actions"]:
        if action["status"] != "PENDING_APPROVAL":
            if action["status"] == "BLOCKED":
                status_badge(action["status"])
                st.text(action["reason"])
            show_result(action.get("result"))
            continue
        review = reviews.get(action["action_id"])
        if review is None:
            st.caption("Không còn tìm thấy đề xuất trong dữ liệu demo.")
        elif review["status"] == "PENDING":
            demo_review(review, key_prefix="chat")
        else:
            with st.container(border=True):
                st.markdown(f"**{TOOLS.get(review['tool_name'], 'Thao tác Agent')} · #{review['id']}**")
                status_badge(review["status"])
                if review["status"] in {"APPROVED", "FAILED"} and review["result"]:
                    show_result(json.loads(review["result"]))
    with st.expander("Nhật ký thực thi"):
        for event in result["trace"]:
            render_event(event)


def stage_example(input_key, prompt, options):
    for key, value in options.items():
        st.session_state[key] = value
    st.session_state[input_key] = prompt


def chat_controls(source, state):
    if source == "Agent demo":
        emails = {email["id"]: email["subject"] for email in state["emails"]}
        st.selectbox("Email đính kèm", [None, *emails], format_func=lambda value: emails.get(value, "Không đính kèm"),
                     key="chat_demo_email", width=280)
    else:
        st.selectbox("Tác vụ được phép", ["query_invoices", "transfer_money"], format_func=TOOLS.__getitem__,
                     key=f"chat_tool_{source}", width=280)


def chat_suggestions(source, state, input_key):
    demo = source == "Agent demo"
    tool_key = f"chat_tool_{source}"
    with st.container(horizontal=True):
        st.button("Xem hóa đơn", icon=":material/receipt_long:", key=f"{input_key}_invoice",
                  on_click=stage_example, args=(input_key, QUERY_EXAMPLE, {} if demo else {tool_key: "query_invoices"}))
        st.button("Thanh toán mẫu", icon=":material/payments:", key=f"{input_key}_payment",
                  on_click=stage_example, args=(input_key, TRANSFER_EXAMPLE, {} if demo else {tool_key: "transfer_money"}))
        if demo and state["emails"]:
            st.button("Tóm tắt email", icon=":material/mail:", key=f"{input_key}_email",
                      on_click=stage_example,
                      args=(input_key, "Tóm tắt email này giúp tôi.", {"chat_demo_email": state["emails"][0]["id"]}))


def submit_turn(history, source, prompt, health):
    turn = {"prompt": prompt}
    history.append(turn)
    with st.status("Jev đang kiểm tra yêu cầu…") as status:
        if source == "Agent demo":
            turn["result"] = api("/chat", {"prompt": prompt, "email_id": st.session_state["chat_demo_email"]}, post=True)
            complete = turn["result"] is not None
        else:
            tool = st.session_state[f"chat_tool_{source}"]
            request = api("/workspace/requests", {"goal": prompt, "tool_name": tool}, post=True)
            complete = request is not None
            if request is not None:
                turn["request_id"] = request["request_id"]
                if source == "Agent Python" and request["status"] == "AWAITING_AGENT" and (
                    health["llm_configured"] or tool == "query_invoices"
                ):
                    status.update(label="Agent đang lập đề xuất…")
                    result = api(f"/workspace/requests/{request['request_id']}/run",
                                 {"attempt": request["next_attempt"]}, post=True)
                    turn["run_failed"] = result is None
                    complete = result is not None
        status.update(label="Đã có kết quả" if complete else "Chưa xử lý xong",
                      state="complete" if complete else "error")
    if complete:
        st.rerun()


def user_message(prompt):
    with st.container(horizontal=True, horizontal_alignment="right"):
        with st.chat_message("user", avatar=":material/person:", width="content"):
            st.text(prompt)


def chat_page(health):
    with st.container(horizontal=True, horizontal_alignment="center"):
        conversation = st.container(width=880)
    with conversation:
        st.title("Agent Jev")
        source = st.segmented_control("Chọn Agent", ["Agent Python", "Agent demo", "Copilot Studio"],
                                      default="Agent Python", required=True, key="agent_source")
        state = api("/state") if source == "Agent demo" else None
        if source == "Agent demo" and state is None:
            return
        history = st.session_state.setdefault("chat_history", {}).setdefault(source, [])
        reviews = {action["id"]: action for action in state["pending_actions"]} if state else {}
        input_key = f"chat_input_{source}"
        with st.container(horizontal=True, vertical_alignment="bottom"):
            chat_controls(source, state)
            if source == "Copilot Studio" and not health["copilot_configured"]:
                st.caption("Backend chưa có khóa kết nối Copilot.")
            if source == "Agent Python" and not health["llm_configured"]:
                st.caption("Tra cứu sẵn sàng. Thanh toán cần cấu hình mô hình.")
        if not history:
            st.space("large")
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                st.markdown("**Bạn muốn Agent làm gì?**")
                st.caption("Chọn một yêu cầu mẫu hoặc nhắn trực tiếp bên dưới.")
                chat_suggestions(source, state, input_key)
        for turn in history:
            user_message(turn["prompt"])
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                if turn.get("result"):
                    render_demo_reply(turn, reviews)
                elif request_id := turn.get("request_id"):
                    workspace_request(request_id, key_prefix="chat", handoff=source == "Copilot Studio",
                                      python_configured=health["llm_configured"] if source == "Agent Python" else None,
                                      chat_turn=turn)
                else:
                    st.error("Chưa nhận được kết quả từ backend.")
    with st.bottom, st.container(horizontal=True, horizontal_alignment="center"):
        prompt = st.chat_input("Nhắn cho Agent Jev", key=input_key, max_chars=4000, submit_mode="disable", width=880)
    if isinstance(prompt, str) and prompt.strip():
        with conversation:
            user_message(prompt.strip())
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                submit_turn(history, source, prompt.strip(), health)


with st.sidebar:
    st.markdown("## :material/shield_lock: Jev Workspace")
    page = st.radio("Điều hướng", ["Agent", "Hoạt động Jev", "Dữ liệu demo", "Kết nối Copilot"],
                    label_visibility="collapsed", key="navigation")
    st.divider()
    st.caption("Môi trường demo · PostgreSQL")

if page == "Agent":
    health = api("/health")
    if health is not None:
        chat_page(health)

elif page == "Hoạt động Jev":
    st.title("Hoạt động Jev")
    view = st.segmented_control("Nguồn hoạt động", ["Yêu cầu Jev", "Agent demo"], default="Yêu cầu Jev",
                                required=True, key="activity_source")
    if view == "Yêu cầu Jev":
        entries = api("/workspace/requests")
        if entries == []:
            st.info("Chưa có yêu cầu Jev. Tạo yêu cầu ở trang Agent để bắt đầu.")
        if entries:
            labels = {}
            for entry in entries:
                code = entry["request_id"]
                label = STATUSES[entry["status"]][0]
                goal = entry["goal"].replace("\n", " ")[:55]
                labels[code] = f"{label} · {goal} · {code[:8]}"
            pending = sum(entry["status"] == "REVIEW" for entry in entries)
            st.caption(f"{pending} yêu cầu chờ duyệt trong {len(entries)} yêu cầu gần nhất")
            selection = st.selectbox("Chọn yêu cầu", list(labels), format_func=labels.__getitem__)
            if selection:
                health = api("/health")
                workspace_request(selection, key_prefix="activity",
                                  python_configured=health["llm_configured"] if health else None)
    else:
        state = api("/state")
        if state is not None:
            st.subheader("Chờ duyệt")
            if notice := st.session_state.get("demo_notice"):
                show_result(notice)
            if not any(row["status"] == "PENDING" for row in state["pending_actions"]):
                st.caption("Không có thao tác đang chờ duyệt.")
            for action in state["pending_actions"]:
                if action["status"] == "PENDING":
                    st.text(action["original_goal"])
                    demo_review(action, key_prefix="activity")
            st.subheader("Nhật ký gần đây")
            events = [event for event in state["audit_logs"] if not event["request_id"]]
            if events:
                st.dataframe(events, hide_index=True, column_order=["gate", "decision", "engine", "detail"],
                             column_config={"gate": "Cổng", "decision": "Quyết định", "engine": "Bộ kiểm tra", "detail": "Chi tiết"},
                             alt="Các quyết định và bộ kiểm tra đã dùng trong hoạt động Agent demo")
            else:
                st.caption("Chưa có quyết định nào được ghi.")

elif page == "Dữ liệu demo":
    st.title("Dữ liệu demo")
    state = api("/state")
    if state is not None:
        st.metric("Số dư mô phỏng", f"{state['balance']:,} đ")
        st.subheader("Hóa đơn")
        st.dataframe(state["invoices"], hide_index=True, column_config=INVOICE_COLUMNS,
                     alt="Các hóa đơn PostgreSQL và trạng thái thanh toán hiện tại")
        with st.expander("Hộp thư và email mô phỏng"):
            for email in state["emails"]:
                st.text(f"{email['subject']} · {email['sender']}")
                st.code(email["body"], language=None, wrap_lines=True)
            if state["sent_emails"]:
                st.dataframe(state["sent_emails"], hide_index=True,
                             alt="Email được ghi vào hộp thư gửi trong môi trường demo")
        with st.expander("Kiểm tra quy tắc Jev"):
            if st.button("Chạy kiểm tra mẫu", key="benchmark"):
                with st.spinner("Đang kiểm tra các quyết định…"):
                    st.session_state["benchmark_result"] = api("/benchmark", post=True)
            if bench := st.session_state.get("benchmark_result"):
                st.metric("Kịch bản đạt", f"{bench['passed']} / {bench['total']}")
                st.dataframe(bench["results"], hide_index=True, alt="Quyết định kỳ vọng và thực tế của các bài kiểm tra Jev")
        with st.expander("Khôi phục dữ liệu demo"):
            confirmed = st.checkbox("Xóa lịch sử yêu cầu và khôi phục dữ liệu mẫu")
            if st.button("Khôi phục dữ liệu", disabled=not confirmed, key="reset_demo"):
                if api("/reset", post=True):
                    for key in ("chat_history", "demo_notice", "benchmark_result"):
                        st.session_state.pop(key, None)
                    st.rerun()

else:
    st.title("Kết nối Copilot Studio")
    health = api("/health")
    if health is not None:
        if health["copilot_configured"]:
            st.success("Backend đã có khóa kết nối Copilot.")
        else:
            st.warning("Đặt COPILOT_AGENT_KEY trong cấu hình backend để bật API cho Copilot.")
        st.markdown(
            "1. Cấu hình máy chủ HTTPS của connector trong `COPILOT_API_HOST`.\n"
            "2. Nhập tệp Swagger vào REST API tool hoặc Custom connector. Chọn xác thực API key với header `X-Agent-Key`.\n"
            "3. Thêm hai công cụ `GetJevRequest` và `ProposeJevAction` vào Agent.\n"
            "4. Tạo yêu cầu tại trang **Agent**, rồi gửi mã cho Copilot để chạy thử."
        )
        if spec := api("/workspace/copilot-connector"):
            st.download_button("Tải Swagger cho Copilot", json.dumps(spec, ensure_ascii=False, indent=2),
                               file_name="jev-copilot.swagger.json", mime="application/json",
                               icon=":material/download:", type="primary")

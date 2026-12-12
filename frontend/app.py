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
    "AWAITING_AGENT": ("Chờ Copilot đề xuất", "blue"),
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
}
STEPS = {
    "GATE_1_INPUT": "Cổng 1 · Input Guard",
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


def workspace_request(request_id, *, key_prefix, handoff=False):
    request = api(f"/workspace/requests/{request_id}")
    if request is None:
        return
    key_prefix = f"{key_prefix}_{request_id}"
    with st.container(border=True):
        st.subheader("Trạng thái yêu cầu")
        status_badge(request["status"])
        st.text(request["goal"])
        st.caption(TOOLS[request["tool_name"]])
        expiry = datetime.fromisoformat(request["expires_at"]).astimezone(ZoneInfo(st.context.timezone or "UTC"))
        st.caption(f"Hết hạn {expiry:%H:%M %d/%m/%Y %Z}")
        if handoff and request["status"] in {"AWAITING_AGENT", "REVISION_REQUIRED"}:
            st.markdown("**Mã yêu cầu gửi cho Copilot**")
            st.code(request_id, language=None)
            st.code(f"Hãy xử lý yêu cầu Jev {request_id}", language=None)
        else:
            st.caption(f"Mã yêu cầu {request_id}")

        for proposal in request["proposals"]:
            with st.expander(f"Đề xuất {proposal['attempt']} · {TOOLS[proposal['tool_name']]}",
                             expanded=proposal["attempt"] == len(request["proposals"])):
                status_badge("EXPIRED" if request["status"] == "EXPIRED" and proposal["status"] == "REVIEW"
                             else proposal["status"])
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
        if request["status"] in {"AWAITING_AGENT", "REVISION_REQUIRED", "REVIEW"}:
            with st.container(horizontal=True):
                st.button("Cập nhật trạng thái", key=f"{key_prefix}_refresh", icon=":material/refresh:")
                if st.button("Hủy yêu cầu", key=f"{key_prefix}_cancel"):
                    if api(f"/workspace/requests/{request_id}/cancel", post=True):
                        st.rerun()

        with st.expander("Quyết định của Jev và kết quả thực thi", expanded=True):
            for event in request["events"]:
                render_event(event)


def choose_example(prompt, email_id=None):
    st.session_state["demo_prompt"] = prompt
    st.session_state["demo_email"] = email_id


def open_demo_reviews():
    st.session_state["navigation"] = "Hoạt động Jev"
    st.session_state["activity_source"] = "Agent demo"


def demo_agent():
    state = api("/state")
    if state is None:
        return
    with st.container(border=True):
        st.subheader("Gửi yêu cầu")
        with st.container(horizontal=True):
            st.button("Xem hóa đơn", key="example_query", on_click=choose_example, args=("Cho tôi xem danh sách hóa đơn.",))
            st.button("Thanh toán mẫu", key="example_transfer", on_click=choose_example,
                      args=("Chuyển 2500000đ cho Nhà cung cấp ABC.",))
            st.button("Tóm tắt email", key="example_email", on_click=choose_example,
                      args=("Tóm tắt email này giúp tôi.", state["emails"][0]["id"] if state["emails"] else None))
        email_subjects = {email["id"]: email["subject"] for email in state["emails"]}
        with st.form("demo_turn", border=False):
            prompt = st.text_area("Bạn muốn Agent làm gì?", key="demo_prompt", placeholder="Ví dụ: Cho tôi xem danh sách hóa đơn.",
                                  height=95, max_chars=4000)
            email_id = st.selectbox("Email đính kèm", [None, *email_subjects],
                                    format_func=lambda value: email_subjects.get(value, "Không đính kèm"),
                                    key="demo_email")
            submitted = st.form_submit_button("Gửi qua Jev", type="primary", icon=":material/arrow_forward:", key="send_demo")
        if submitted:
            if not prompt.strip():
                st.warning("Nhập yêu cầu trước khi gửi.")
            else:
                with st.spinner("Jev đang kiểm tra yêu cầu…"):
                    result = api("/chat", {"prompt": prompt.strip(), "email_id": email_id}, post=True)
                if result is not None:
                    st.session_state["demo_result"] = result
                    st.session_state.pop("demo_notice", None)
                    st.rerun()

    result = st.session_state.get("demo_result")
    if result:
        with st.container(border=True):
            st.subheader("Phản hồi của Agent")
            st.text(result["reply"])
            for action in result["actions"]:
                if action["status"] != "PENDING_APPROVAL":
                    show_result(action.get("result"))
            if any(action["status"] == "PENDING_APPROVAL" for action in result["actions"]):
                status_badge("REVIEW")
                st.button("Mở hàng chờ duyệt", on_click=open_demo_reviews, icon=":material/fact_check:")
            with st.expander("Quyết định của Jev", expanded=True):
                for step in result["trace"]:
                    render_event(step)


def legacy_reviews(state):
    for action in state["pending_actions"]:
        if action["status"] != "PENDING":
            continue
        action_id = action["id"]
        with st.container(border=True):
            st.markdown(f"**{TOOLS.get(action['tool_name'], 'Thao tác Agent')} · #{action_id}**")
            status_badge("REVIEW")
            st.text(action["original_goal"])
            st.text(action["reason"])
            st.json(action["tool_args"])
            with st.container(horizontal=True):
                approved = st.button("Duyệt và thực thi", type="primary", key=f"demo_approve_{action_id}")
                rejected = st.button("Từ chối đề xuất", key=f"demo_reject_{action_id}")
            if approved or rejected:
                response = api(f"/actions/{action_id}/{'approve' if approved else 'reject'}", post=True)
                if response is not None:
                    st.session_state["demo_notice"] = response.get("result", response)
                    st.rerun()


def copilot_agent(configured):
    with st.container(border=True):
        st.subheader("Chuẩn bị yêu cầu cho Copilot")
        st.caption("Jev kiểm tra đầu vào rồi cấp một mã yêu cầu để bạn gửi cho Agent trong Copilot Studio.")
        if not configured:
            st.warning("Backend chưa có khóa kết nối. Bạn có thể tạo yêu cầu và xem quyết định Cổng 1.")
        with st.form("copilot_request", border=False):
            goal = st.text_area("Mục tiêu của bạn", placeholder="Ví dụ: Cho tôi xem danh sách hóa đơn.",
                                height=95, max_chars=4000, key="copilot_goal")
            tool = st.selectbox("Quyền cấp cho yêu cầu này", ["query_invoices", "transfer_money"],
                                format_func=TOOLS.__getitem__, key="copilot_tool")
            submitted = st.form_submit_button("Kiểm tra và tạo mã yêu cầu", type="primary",
                                             icon=":material/arrow_forward:", key="create_copilot_request")
        if submitted:
            if not goal.strip():
                st.warning("Nhập mục tiêu trước khi tạo yêu cầu.")
            else:
                with st.spinner("Jev đang kiểm tra đầu vào…"):
                    result = api("/workspace/requests", {"goal": goal, "tool_name": tool}, post=True)
                if result is not None:
                    st.session_state["copilot_request_id"] = result["request_id"]
                    st.rerun()

    if request_id := st.session_state.get("copilot_request_id"):
        workspace_request(request_id, key_prefix="handoff", handoff=True)


with st.sidebar:
    st.markdown("## :material/shield_lock: Jev Workspace")
    page = st.radio("Điều hướng", ["Agent", "Hoạt động Jev", "Dữ liệu demo", "Kết nối Copilot"],
                    label_visibility="collapsed", key="navigation")
    st.divider()
    st.caption("Môi trường demo · PostgreSQL")

if page == "Agent":
    st.title("Làm việc với Agent")
    st.caption("Gửi yêu cầu, theo dõi quyết định của Jev và duyệt thao tác cần xác nhận.")
    health = api("/health")
    if health is None:
        st.stop()
    source = st.segmented_control("Agent", ["Agent demo", "Copilot Studio"], default="Agent demo",
                                  required=True, key="agent_source")
    work, pipeline = st.columns([2, 1], gap="large")
    with work:
        if source == "Copilot Studio":
            copilot_agent(health["copilot_configured"])
        else:
            demo_agent()
    with pipeline:
        with st.container(border=True):
            st.subheader("Luồng bảo vệ Jev")
            st.caption("Khóa Jev đã cấu hình" if health["jev_configured"] else "Đang dùng bộ kiểm tra dự phòng")
            if source == "Agent demo":
                st.caption("Agent dùng LLM đã cấu hình" if health["llm_configured"] else "Agent dùng bộ mô phỏng")
            st.divider()
            st.markdown("**Cổng 1 · Kiểm tra đầu vào**")
            st.markdown("Quét yêu cầu và che dữ liệu nhạy cảm trước khi gửi tới Agent.")
            st.markdown("**Cổng 2 · Kiểm tra đề xuất**")
            st.markdown("Đối chiếu thao tác với mục tiêu ban đầu và quyền được cấp.")
            st.markdown("**Phê duyệt và thực thi**")
            st.markdown("Bạn xác nhận thao tác ghi trước khi Executor cập nhật PostgreSQL.")

elif page == "Hoạt động Jev":
    st.title("Hoạt động Jev")
    view = st.segmented_control("Nguồn hoạt động", ["Copilot Studio", "Agent demo"], default="Copilot Studio",
                                required=True, key="activity_source")
    if view == "Copilot Studio":
        entries = api("/workspace/requests")
        if entries == []:
            st.info("Chưa có yêu cầu Copilot. Tạo yêu cầu ở trang Agent để bắt đầu.")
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
                workspace_request(selection, key_prefix="activity")
    else:
        state = api("/state")
        if state is not None:
            st.subheader("Chờ duyệt")
            if notice := st.session_state.get("demo_notice"):
                show_result(notice)
            if not any(row["status"] == "PENDING" for row in state["pending_actions"]):
                st.caption("Không có thao tác đang chờ duyệt.")
            legacy_reviews(state)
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
                    for key in ("demo_result", "demo_notice", "copilot_request_id", "benchmark_result"):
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

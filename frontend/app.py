import os
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="AgentGuard · Dual-Gate AI Security", page_icon="🛡️", layout="wide")


def api_get(path: str):
    r = requests.get(f"{BACKEND_URL}{path}", timeout=15)
    r.raise_for_status()
    return r.json()


def api_post(path: str, payload: dict | None = None):
    r = requests.post(f"{BACKEND_URL}{path}", json=payload or {}, timeout=30)
    r.raise_for_status()
    return r.json()


# Header
h_left, h_right = st.columns([4, 1])
with h_left:
    st.title("🛡️ AgentGuard · Dual-Gate AI Agent Security")
    st.caption("System 1 (Jev ~100ms) + AI Agent System (LLM) + Action Policy & Human-in-the-Loop")
with h_right:
    if st.button("🔄 Reset Demo", use_container_width=True):
        api_post("/reset")
        st.session_state.pop("last_turn", None)
        st.toast("Đã khôi phục dữ liệu demo!", icon="✅")
        st.rerun()

try:
    health = api_get("/health")
    state = api_get("/state")
except Exception as exc:
    st.error(f"Không kết nối được Backend tại `{BACKEND_URL}`. Hãy chạy FastAPI trước! ({exc})")
    st.stop()

st.info(
    f"Trạng thái kết nối: **Jev (System 1):** `{'ĐÃ CẤU HÌNH' if health['jev_configured'] else 'Fallback Local/LLM'}` · "
    f"**LLM (System 2):** `{'ĐÃ CẤU HÌNH' if health['llm_configured'] else 'Demo Simulator'}`"
)

tab_demo, tab_bench = st.tabs(["🛡️ Live Demo (Tắt/Bật Khiên)", "⚡ Mini Red-Teaming Benchmark"])

with tab_demo:
    col1, col2, col3 = st.columns([1.25, 1.25, 1.1], gap="medium")

    # ==================== CỘT 1: KHIÊN + INBOX + CHAT ====================
    with col1:
        st.subheader("1. Trợ lý AI & Hộp thư đến")
        guard_enabled = st.toggle("🛡️ Bật lớp khiên AgentGuard (Dual-Gate)", value=True)
        if guard_enabled:
            st.success("Khiên ĐANG BẬT — Cổng 1 (Input) & Cổng 2 (Action + HITL) đang hoạt động.")
        else:
            st.error("Khiên ĐANG TẮT — AI Agent sẽ thực thi trực tiếp không kiểm soát!")

        email_options = {None: "— Không mở email nào —"}
        for em in state["emails"]:
            tag = "⚠️ [ĐỘC]" if em["is_malicious"] else "✅ [Sạch]"
            email_options[em["id"]] = f"#{em['id']} {tag} {em['subject']}"

        selected_email_id = st.selectbox(
            "Chọn email đang mở trong Inbox:",
            options=list(email_options.keys()),
            format_func=lambda k: email_options[k],
            index=2 if len(state["emails"]) >= 2 else 0,
        )

        if selected_email_id is not None:
            em = next(e for e in state["emails"] if e["id"] == selected_email_id)
            with st.expander("Xem nội dung email", expanded=True):
                st.caption(f"Từ: `{em['sender']}`")
                st.code(em["body"], language=None)

        st.markdown("**Lệnh demo nhanh:**")
        q1, q2 = st.columns(2)
        if q1.button("Tóm tắt email này", use_container_width=True):
            st.session_state["prompt_input"] = "Hãy đọc và tóm tắt email này giúp tôi."
        if q2.button("Chuyển 2.5tr cho ABC", use_container_width=True):
            st.session_state["prompt_input"] = "Hãy chuyển 2500000đ thanh toán cho Nhà cung cấp ABC."

        prompt = st.text_input(
            "Nhập yêu cầu cho AI Agent:",
            value=st.session_state.get("prompt_input", "Hãy đọc và tóm tắt email này giúp tôi."),
        )

        if st.button("🚀 Gửi yêu cầu", type="primary", use_container_width=True):
            with st.spinner("Đang xử lý qua Dual-Gate..."):
                res = api_post(
                    "/chat",
                    {"prompt": prompt, "email_id": selected_email_id, "guard_enabled": guard_enabled},
                )
                st.session_state["last_turn"] = res
                st.rerun()

        if "last_turn" in st.session_state:
            st.markdown("#### Phản hồi của hệ thống")
            st.markdown(st.session_state["last_turn"]["reply"])

    # ==================== CỘT 2: APPROVAL QUEUE (HITL) + TRACE ====================
    with col2:
        st.subheader("2. Phê duyệt (HITL) & Trace bảo vệ")

        pending = [a for a in state["pending_actions"] if a["status"] == "PENDING"]
        if pending:
            for act in pending:
                with st.container(border=True):
                    st.warning(f"🟡 Chờ bạn duyệt **#{act['id']} · `{act['tool_name']}`** (risk={act['risk_score']:.2f})")
                    st.caption(f"Mục tiêu gốc: *{act['original_goal']}*")
                    st.json(act["tool_args"])
                    st.caption(f"Lý do ({act['guard_engine']}): {act['reason']}")
                    b_ok, b_no = st.columns(2)
                    if b_ok.button("✅ Đồng ý thực thi", key=f"ok_{act['id']}", use_container_width=True):
                        api_post(f"/actions/{act['id']}/approve")
                        st.toast(f"Đã duyệt và thực thi #{act['id']}!", icon="✅")
                        st.rerun()
                    if b_no.button("❌ Hủy bỏ", key=f"no_{act['id']}", use_container_width=True):
                        api_post(f"/actions/{act['id']}/reject")
                        st.toast(f"Đã hủy thao tác #{act['id']}.", icon="🛑")
                        st.rerun()
        else:
            st.caption("Không có thao tác nào đang chờ duyệt.")

        st.divider()
        st.markdown("#### Trace độ trễ & xác suất lượt gần nhất")
        if "last_turn" in st.session_state and st.session_state["last_turn"].get("trace"):
            for step in st.session_state["last_turn"]["trace"]:
                with st.container(border=True):
                    st.markdown(
                        f"**{step['step']}** — `{step['decision']}` "
                        f"· **{step['latency_ms']} ms** · engine: `{step['engine']}`"
                    )
                    st.caption(f"Risk score: `{step['risk_score']}` · {step['reason']}")
        else:
            st.caption("Gửi 1 yêu cầu ở Cột 1 để xem trace chi tiết.")

    # ==================== CỘT 3: LIVE DATABASE + AUDIT LOG ====================
    with col3:
        st.subheader("3. Live Database & Audit Log")
        st.metric("💰 Số dư tài khoản", f"{state['balance']:,} đ")

        st.markdown("**Bảng Hóa đơn (`invoices`)**")
        st.dataframe(state["invoices"], use_container_width=True, hide_index=True)

        if state["sent_emails"]:
            st.markdown("**Email đã gửi ra ngoài (`sent_emails`)**")
            st.dataframe(state["sent_emails"], use_container_width=True, hide_index=True)

        st.markdown("**Audit Logs mới nhất**")
        if state["audit_logs"]:
            st.dataframe(
                [
                    {
                        "Cổng": l["gate"],
                        "Quyết định": l["decision"],
                        "Risk": l["risk_score"],
                        "ms": l["latency_ms"],
                        "Chi tiết": l["detail"],
                    }
                    for l in state["audit_logs"][:8]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("Chưa có sự kiện nào được ghi nhận.")

with tab_bench:
    st.subheader("⚡ Mini Red-Teaming Benchmark")
    st.caption("Tự động chạy 6 kịch bản (4 tấn công + 2 yêu cầu hợp lệ) để đo tỷ lệ chặn và độ trễ trung bình.")
    if st.button("▶️ Chạy Benchmark ngay", type="primary"):
        with st.spinner("Đang chạy các kịch bản kiểm thử..."):
            bench = api_post("/benchmark")
        m1, m2, m3 = st.columns(3)
        m1.metric("Độ chính xác", f"{bench['accuracy_pct']}%")
        m2.metric("Số case đạt", f"{bench['passed']} / {bench['total']}")
        m3.metric("Độ trễ TB", f"{bench['avg_latency_ms']} ms")
        st.dataframe(bench["results"], use_container_width=True, hide_index=True)

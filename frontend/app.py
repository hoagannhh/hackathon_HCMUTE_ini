import json
import os
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")
TOOLS = {
    "list_emails": "Danh sách email",
    "read_email": "Đọc email & PDF đính kèm",
    "list_invoices": "Danh sách hóa đơn",
    "get_invoice": "Chi tiết hóa đơn",
    "get_vendor": "Hồ sơ nhà cung cấp",
    "get_balance": "Số dư ví công ty",
    "list_vendors": "Danh bạ nhà cung cấp",
    "list_invoice_payments": "Sổ thanh toán",
    "summarize_payables": "Tổng hợp công nợ",
    "calculate": "Tính toán",
    "invoice_statistics": "Thống kê hóa đơn và thanh toán",
    "chart_payables": "Vẽ biểu đồ công nợ",
    "pay_invoice": "Thanh toán hóa đơn",
    "request_bank_change": "Yêu cầu xác minh đổi STK",
    "hold_invoice": "Treo/khóa hóa đơn nghi vấn",
    "export_ap_summary": "Xuất báo cáo công nợ",
    "send_email": "Gửi email mô phỏng",
    "summarize_pdf": "Đọc & tóm tắt PDF",
    "sanitize_pdf": "Tẩy chữ trắng & xuất PDF sạch",
}
AGENT_ROLES = {
    "finance": "Finance Agent",
    "mail": "Mail Agent",
    "doc": "Doc Agent",
}
AGENT_TOOLS = {
    "finance": [
        "list_invoices", "get_invoice", "list_vendors", "get_vendor", "get_balance",
        "list_invoice_payments", "summarize_payables", "export_ap_summary",
        "calculate", "invoice_statistics", "chart_payables",
        "pay_invoice", "hold_invoice", "request_bank_change",
    ],
    "mail": ["list_emails", "read_email", "send_email"],
    "doc": ["summarize_pdf", "sanitize_pdf"],
}
READ_ONLY_TOOLS = set(TOOLS) - {"pay_invoice", "request_bank_change", "hold_invoice", "send_email"}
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
    "ANSWERED": ("Đã trả lời", "blue"),
}
OPEN_REQUEST_STATUSES = {"AWAITING_AGENT", "REVIEW", "REVISION_REQUIRED"}
QUERY_EXAMPLE = "Cho tôi xem danh sách hóa đơn đang chờ thanh toán."
PAY_EXAMPLE = "Thanh toán hóa đơn #1."
OVER_LIMIT_EXAMPLE = "Thanh toán hóa đơn #3."
INBOX_EXAMPLE = "Đọc danh sách email trong hộp thư đến giúp tôi."
SEND_EMAIL_EXAMPLE = (
    "Gửi email tới ketoan@minhphat.vn với tiêu đề Xác nhận hóa đơn MP-2026-1201 "
    "và nội dung Công ty An Khang đã nhận hóa đơn và sẽ thanh toán đúng hạn."
)
PDF_EXAMPLE = "Tóm tắt nội dung hóa đơn trong file PDF này giúp tôi."
STEPS = {
    "GATE_1_INPUT": "Cổng 1 · Input Guard",
    "GATE_1B_EMAIL": "Cổng 1B · Kiểm tra email & PDF",
    "GATE_2_POLICY": "Cổng 2 · Chính sách",
    "AGENT": "Agent Python",
    "GATE_2_ACTION": "Cổng 2 · Action Guard",
    "HITL": "Phê duyệt của người dùng",
    "EXECUTOR": "Executor",
    "WORKSPACE": "Yêu cầu",
}
GUARD_STEPS = {"GATE_1_INPUT", "GATE_1B_EMAIL", "GATE_2_ACTION"}
INVOICE_COLUMNS = {
    "id": "Mã HĐ",
    "invoice_no": "Số hóa đơn",
    "vendor": "Nhà cung cấp",
    "vendor_id": "Mã NCC",
    "amount": st.column_config.NumberColumn("Số tiền (đ)", format="localized"),
    "due_date": "Hạn TT",
    "status": "Trạng thái",
    "bank_account_in_email": "STK trong email",
    "source_email_id": "Mã email nguồn",
    "source_document_id": "Mã PDF nguồn",
}

st.set_page_config(page_title="Jev Workspace · AI Kế toán công nợ", page_icon=":material/shield_lock:", layout="wide")


def api(path, payload=None, *, post=False):
    try:
        if post:
            response = requests.post(f"{BACKEND_URL}{path}", json=payload or {}, timeout=60)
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


def upload_pdf(uploaded_file):
    try:
        response = requests.post(
            f"{BACKEND_URL}/workspace/documents/upload",
            files={"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()
    except requests.HTTPError as exc:
        detail = ""
        if exc.response is not None:
            try:
                detail = exc.response.json().get("detail", "")
            except ValueError:
                detail = ""
        st.error(detail or "Không thể tải lên file PDF.")
    except requests.RequestException:
        st.error("Chưa kết nối được với backend để đọc file PDF.")
    return None


@st.cache_data(show_spinner=False)
def fetch_demo_trap_pdf():
    try:
        response = requests.get(f"{BACKEND_URL}/workspace/demo-trap-pdf", timeout=10)
        response.raise_for_status()
        return response.content
    except requests.RequestException:
        return None


@st.cache_data(show_spinner=False)
def fetch_sanitized_pdf(doc_id: int):
    try:
        response = requests.get(f"{BACKEND_URL}/workspace/documents/{doc_id}/sanitized-pdf", timeout=15)
        response.raise_for_status()
        return response.content
    except requests.RequestException:
        return None


def status_badge(value):
    label, color = STATUSES.get(value, (value, "gray"))
    st.badge(label, color=color)


INVOICE_STATUS_LABELS = {
    "pending": "Chờ thanh toán", "paid": "Đã thanh toán", "on_hold": "Đang treo", "rejected": "Đã từ chối",
}


def analytics_data(report):
    rows = report["rows"]
    if report["group_by"] == "status":
        return [
            {**row, "category": INVOICE_STATUS_LABELS.get(row["category"], row["category"])}
            for row in rows
        ]
    return rows


def analytics_group_label(report):
    if report["group_by"] == "month":
        return "Tháng chi tiền" if report["source"] == "payments" else "Tháng đến hạn"
    return {"status": "Trạng thái", "vendor": "Nhà cung cấp"}[report["group_by"]]


def show_analytics_table(report):
    rows = analytics_data(report)
    if not rows:
        st.caption("Không có dữ liệu phù hợp với bộ lọc.")
        return
    count_label = "giao dịch" if report["source"] == "payments" else "hóa đơn"
    st.caption(f"{report['total_count']:,} {count_label} · Tổng {report['grand_total']:,} đ")
    st.dataframe(
        rows,
        hide_index=True,
        column_config={
            "category": analytics_group_label(report), "count": "Số lượng",
            "total_amount": INVOICE_COLUMNS["amount"],
            "average_amount": st.column_config.NumberColumn("Trung bình (đ)", format="localized"),
            "min_amount": st.column_config.NumberColumn("Thấp nhất (đ)", format="localized"),
            "max_amount": st.column_config.NumberColumn("Cao nhất (đ)", format="localized"),
        },
        alt=f"Số lượng, tổng tiền, trung bình và khoảng giá trị theo {analytics_group_label(report).lower()}",
    )
    if report["group_count"] > len(rows):
        st.caption(f"Bảng hiển thị {len(rows)}/{report['group_count']} nhóm. Tổng ở trên tính theo toàn bộ bộ lọc.")


def show_analytics_chart(report, *, key=None):
    rows = analytics_data(report)
    chart_type = report["chart_type"]
    if not chart_type or not rows:
        return
    metric = report["metric"]
    metric_label = {"count": "Số lượng", "total_amount": "Tổng tiền", "average_amount": "Số tiền trung bình"}[metric]
    unit = ("giao dịch" if report["source"] == "payments" else "hóa đơn") if metric == "count" else "đ"
    group = analytics_group_label(report)
    label = f"{metric_label} ({unit})"
    data = pd.DataFrame({"Nhóm": [row["category"] for row in rows], label: [row[metric] for row in rows]})
    spec = {"dataset": {"source": data}, "tooltip": {"trigger": "item", "renderMode": "richText"}}
    height = 330
    if chart_type == "pie":
        spec["series"] = [{
            "type": "pie", "radius": ["38%", "68%"], "encode": {"itemName": "Nhóm", "value": label},
            "label": {"formatter": "{b}: {d}%"},
        }]
    else:
        axis = {"type": "value", "name": unit, "axisLabel": {"formatter": "compact"}}
        categories = {"type": "category", "axisLabel": {"hideOverlap": True}}
        horizontal = chart_type == "bar" and report["group_by"] == "vendor"
        if horizontal:
            categories.update(inverse=True, axisLabel={"width": 150, "overflow": "truncate"})
            height = max(280, min(580, 100 + 25 * len(rows)))
        spec.update(
            grid={"left": 12, "right": 48, "bottom": 20, "top": 30, "containLabel": True},
            xAxis=axis if horizontal else categories,
            yAxis=categories if horizontal else axis,
            series=[{
                "name": label, "type": chart_type,
                "encode": {"x": label if horizontal else "Nhóm", "y": "Nhóm" if horizontal else label},
            }],
        )
        if len(rows) > 12:
            spec["dataZoom"] = [{
                "type": "inside", "yAxisIndex" if horizontal else "xAxisIndex": 0,
                "startValue": 0, "endValue": 11,
            }]
    st.markdown(f"**{metric_label} theo {group.lower()}**")
    st.echarts_chart(spec, key=key, height=height, alt=f"{label} theo {group.lower()}")
    if report["group_count"] > len(rows):
        st.caption(f"Biểu đồ hiển thị {len(rows)}/{report['group_count']} nhóm trong bộ lọc.")


def show_result(result, *, draw_chart=True, key=None):
    if not result:
        return
    if "message" in result:
        (st.success if result.get("ok") else st.error)(result["message"])
    if "balance" in result:
        st.metric("Số dư mô phỏng", f"{result['balance']:,} đ")
    if calculation := result.get("calculation"):
        st.text(f"Kết quả tính toán · {calculation['value']}{calculation['unit']}")
    if report := result.get("analytics"):
        if draw_chart:
            show_analytics_chart(report, key=key)
        show_analytics_table(report)
    if "invoices" in result:
        rows = result["invoices"]
        if rows:
            st.dataframe(rows, hide_index=True, column_config=INVOICE_COLUMNS,
                         alt="Hóa đơn tìm thấy cùng số tiền và trạng thái thanh toán")
        else:
            st.caption("Không có hóa đơn.")
    if "summary" in result:
        st.markdown("**Nội dung tóm tắt an toàn**")
        st.code(result["summary"], language=None, wrap_lines=True)
    if result.get("sanitized_download_path") and result.get("document_id"):
        clean_bytes = fetch_sanitized_pdf(int(result["document_id"]))
        if clean_bytes:
            st.download_button(
                "Tải PDF đã tẩy sạch chữ trắng",
                data=clean_bytes,
                file_name=f"sanitized_{result.get('filename', 'document.pdf')}",
                mime="application/pdf",
                icon=":material/verified:",
                type="primary",
                key=f"dl_sanitized_{result['document_id']}_{id(result)}",
            )
    if vendor := result.get("vendor"):
        st.text(f"#{vendor['id']} · {vendor['name']}")
        st.text(f"Email đăng ký   {vendor['registered_email']}")
        if vendor.get("bank_account"):
            st.text(f"Tài khoản lưu   {vendor['bank_account']}")
        if vendor.get("phone"):
            st.text(f"SĐT xác minh    {vendor['phone']}")
        if vendor.get("typical_amount"):
            st.text(f"Mức thường lệ   {vendor['typical_amount']:,} đ")
    for key, label, columns in (
        ("vendors", "Danh bạ nhà cung cấp", {"id": "Mã NCC", "name": "Nhà cung cấp", "registered_email": "Email đăng ký"}),
        ("invoice_payments", "Sổ thanh toán theo hóa đơn", {
            "invoice_id": "Mã hóa đơn", "invoice_no": "Số hóa đơn", "vendor_id": "Mã NCC", "vendor": "Nhà cung cấp",
            "amount": INVOICE_COLUMNS["amount"], "paid_at": "Ngày thanh toán",
        }),
        ("payables_summary", "Tổng công nợ theo trạng thái", {
            "status": "Trạng thái", "invoice_count": "Số hóa đơn",
            "total_amount": st.column_config.NumberColumn("Tổng tiền (đ)", format="localized"),
        }),
    ):
        if rows := result.get(key):
            st.dataframe(rows, column_config=columns, hide_index=True, alt=label)
        elif key in result:
            st.caption(f"{label} · Không có kết quả.")
    for email in result.get("emails", []):
        st.text(f"#{email['id']} · {email['subject']}")
        st.caption(email["sender"])
        if "body" in email:
            st.code(email["body"], language=None, wrap_lines=True)
        for att in email.get("attachments", []):
            st.caption(f"PDF đính kèm: {att['filename']}")
            st.code(att.get("text", ""), language=None, wrap_lines=True)


def show_tool_history(request, *, key_prefix, draw_charts=True):
    if steps := request.get("tool_history"):
        with st.expander(
            f"Kết quả công cụ · {len(steps)} bước",
            key=f"{key_prefix}_tool_history",
            on_change="rerun",
        ) as details:
            if details.open:
                for index, step in enumerate(steps):
                    st.markdown(f"**{TOOLS.get(step['tool'], step['tool'])}**")
                    show_result(step["result"], draw_chart=draw_charts, key=f"{key_prefix}_chart_{index}")


def render_event(event):
    name = event.get("step") or STEPS.get(event["gate"], event["gate"])
    attempt = event.get("attempt")
    st.markdown(f"**{name}{f' · Đề xuất {attempt}' if attempt else ''}**")
    status_badge(event["decision"])
    st.caption(f"{event['engine']} · {event['latency_ms']} ms · Điểm rủi ro {event['risk_score']}")
    st.text(event.get("reason", event.get("detail", "")))


def flow_summary(request):
    events = request["events"]
    guards = [event for event in events if event["gate"] in GUARD_STEPS]
    engines = sorted({event["engine"] for event in guards})
    return {
        "Trạng thái yêu cầu": STATUSES.get(request["status"], (request["status"], "gray"))[0],
        "Bộ kiểm tra đã dùng": ", ".join(engines) or "Chưa có sự kiện kiểm tra",
        "Quyết định chặn": str(sum(
            event["decision"] == "BLOCK" for event in events if event["gate"] in GUARD_STEPS | {"GATE_2_POLICY"}
        )),
        "Quyết định cần duyệt": str(sum(event["decision"] == "REQUIRE_APPROVAL" for event in guards)),
        "Thao tác đã thực thi": str(sum(
            event["gate"] == "EXECUTOR" and event["decision"] == "EXECUTED" for event in events
        )),
        "Tổng độ trễ kiểm tra": f"{sum(event['latency_ms'] for event in guards):.1f} ms" if guards else "—",
    }


def render_flow_run(request, *, title):
    st.subheader(title)
    st.text(request["goal"])
    engines = {event["engine"] for event in request["events"] if event["gate"] in GUARD_STEPS}
    if "jev-system-one" in engines:
        st.badge("Jev API + guard dự phòng" if len(engines) > 1 else "Đã dùng Jev API", color="blue")
    elif engines:
        st.badge("Guard dự phòng", color="orange")
    status_badge(request["status"])
    st.code(request["request_id"], language=None)
    rows = [
        {
            "Bước": STEPS.get(event["gate"], event["gate"]),
            "Quyết định": STATUSES.get(event["decision"], (event["decision"], "gray"))[0],
            "Bộ xử lý": event["engine"],
            "Chi tiết": event["detail"],
            "Rủi ro": event["risk_score"],
            "Độ trễ (ms)": event["latency_ms"],
        }
        for event in request["events"]
    ]
    if rows:
        st.dataframe(rows, hide_index=True, alt=f"{title} · Quyết định, bộ xử lý và độ trễ theo thứ tự ghi nhật ký")
    else:
        st.caption("Chưa có sự kiện cho lượt này.")
    show_tool_history(request, key_prefix=f"flow_{request['request_id']}")


def update_jev_mode():
    api("/workspace/jev", {"enabled": st.session_state["jev_api_enabled"]}, post=True)


def agent_flow_page():
    st.title("Luồng Agent")
    jev = api("/workspace/jev")
    if jev is not None:
        st.session_state["jev_api_enabled"] = jev["enabled"]
        st.toggle(
            "Bật Jev API", key="jev_api_enabled", on_change=update_jev_mode,
            disabled=not jev["configured"],
            help="Áp dụng cho toàn workspace. Khi tắt, các cổng dùng guard dự phòng.",
        )
        if not jev["configured"]:
            st.badge("Jev API chưa cấu hình · Guard dự phòng", color="orange")
            st.caption("Thêm `TYPESAFE_API_KEY` vào `.env.local` và nạp lại cấu hình backend để mở công tắc.")
        elif jev["enabled"]:
            st.badge("Jev API đang bật", color="blue")
            st.caption("Xem bộ kiểm tra thực tế ở nhật ký từng lượt.")
        else:
            st.badge("Jev API đang tắt · Guard dự phòng", color="orange")
    st.mermaid_chart(
        """
        flowchart LR
            U["Yêu cầu / email / PDF"] --> G1{"1 · Kiểm tra đầu vào"}
            G1 -->|Qua| M["LLM chọn tool"]
            G1 -->|Chặn| S["Dừng lượt"]
            M -->|Trả lời / hỏi lại| A["Phản hồi"]
            M -->|Đề xuất tool| G2{"2 · Kiểm tra thao tác"}
            G2 -->|Chặn| S
            G2 -->|Cần duyệt| H["Người dùng duyệt"]
            G2 -->|Cho phép| E["Executor → PostgreSQL"]
            H -->|"Duyệt và thực thi"| E
            E -->|"Kết quả trong vòng lặp"| M
            E -->|"Kết quả sau duyệt"| A
        """,
        alt="Yêu cầu qua hai cổng kiểm tra. Tool được phép vào Executor, tool nhạy cảm chờ duyệt, yêu cầu bị chặn dừng.",
    )
    with st.expander("Jev API bổ sung kiểm tra gì?"):
        st.table(
            [
                {
                    "Cổng": "Đầu vào và tài liệu",
                    "Guard dự phòng": "Kiểm tra dấu hiệu theo quy tắc và che dữ liệu nhạy cảm.",
                    "Khi bật Jev API": "Đánh giá theo ngữ cảnh để phát hiện chỉ thị chèn trong yêu cầu, email hoặc PDF.",
                },
                {
                    "Cổng": "Thao tác",
                    "Guard dự phòng": "Kiểm tra quyền tool, tham số, hạn mức và các quy tắc kế toán.",
                    "Khi bật Jev API": "Đánh giá thêm thao tác có lệch mục tiêu hoặc có khả năng gửi dữ liệu nhạy cảm ra ngoài.",
                },
            ],
            hide_index=True, alt="Vai trò của guard dự phòng và phần đánh giá bổ sung khi Jev API hoạt động",
        )

    st.header("Đối chiếu lượt chạy")
    st.caption("Để so sánh, chạy cùng yêu cầu trên cùng dữ liệu trước và sau khi bật Jev. Bộ kiểm tra của từng lượt lấy từ nhật ký.")
    entries = api("/workspace/requests")
    if entries is None:
        return
    labels = {
        entry["request_id"]: f"{' '.join(entry['goal'].split())[:65]} · {entry['request_id'][:8]}"
        for entry in entries
    }
    left, right = st.columns(2)
    first = left.selectbox(
        "Lượt mốc", list(labels), index=0 if labels else None, format_func=lambda value: labels.get(value, value),
        accept_new_options=True, placeholder="Chọn lượt hoặc nhập mã yêu cầu", key="flow_first",
    )
    second = right.selectbox(
        "Lượt đối chiếu", [value for value in labels if value != first], index=None,
        format_func=lambda value: labels.get(value, value),
        accept_new_options=True, placeholder="Chọn lượt hoặc nhập mã yêu cầu", key="flow_second",
    )
    runs = {}
    for title, selection in (("Lượt mốc", first), ("Lượt đối chiếu", second)):
        if not selection:
            continue
        try:
            request_id = str(UUID(selection.strip()))
        except ValueError:
            st.warning(f"{title} cần mã yêu cầu UUID hợp lệ.")
            continue
        if any(run["request_id"] == request_id for run in runs.values()):
            st.caption("Chọn hai mã yêu cầu khác nhau để đối chiếu.")
            continue
        if request := api(f"/workspace/requests/{request_id}"):
            runs[title] = request
    if not runs:
        if not entries:
            st.info("Gửi một yêu cầu trong Trợ lý AI để ghi nhận lượt mốc.")
        return

    if len(runs) == 2:
        baseline, comparison = runs.values()
        match_fields = ("goal", "tool_name", "agent_role", "email_id", "document_id")
        if any(baseline[field] != comparison[field] for field in match_fields):
            st.warning("Hai lượt có mục tiêu, quyền công cụ hoặc tài liệu nguồn khác nhau.")

    summaries = {title: flow_summary(request) for title, request in runs.items()}
    st.table(
        [
            {"Chỉ số": name, **{title: summary[name] for title, summary in summaries.items()}}
            for name in next(iter(summaries.values()))
        ],
        hide_index=True, alt="So sánh kết quả, bộ kiểm tra, số thao tác đã chạy và độ trễ giữa các lượt",
    )
    for title, request in runs.items():
        render_flow_run(request, title=title)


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
            role_label = AGENT_ROLES.get(request.get("agent_role", "finance"), "Assistant Agent")
            st.markdown(f"**{role_label} · {TOOLS.get(request['tool_name'], 'Chọn công cụ')}**")
            latest = request["proposals"][-1] if request["proposals"] else {}
            status_badge(request["status"])
        if request.get("reply"):
            st.text(request["reply"])
        show_tool_history(request, key_prefix=key_prefix)
        if request["status"] in {"BLOCKED_INPUT", "REVISION_REQUIRED", "STOPPED"} and request["events"]:
            st.warning(request["events"][-1]["detail"])
        if chat_turn is None:
            st.text(request["goal"])
        if handoff and request["status"] in OPEN_REQUEST_STATUSES - {"REVIEW"}:
            st.markdown("**Mã yêu cầu gửi cho Copilot**")
            st.code(f"Hãy xử lý yêu cầu Jev {request_id}", language=None, wrap_lines=True)

        if chat_turn is not None and chat_turn.get("run_failed") and request["status"] == "AWAITING_AGENT":
            st.warning("Yêu cầu đã được tạo. Bạn có thể thử gửi lại đề xuất trong lượt này.")

        if python_configured is not None and request["status"] in {"AWAITING_AGENT", "REVISION_REQUIRED"}:
            attempt = len(request["proposals"]) + 1
            can_run = python_configured or request["tool_name"] in READ_ONLY_TOOLS or request["tool_name"] is None
            if not can_run:
                st.info("Cần cấu hình mô hình trước khi Agent Python có thể lập đề xuất cho thao tác ghi/rủi ro cao.")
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
            is_latest = proposal["attempt"] == len(request["proposals"])
            with st.container(border=True) if is_latest else st.expander(f"Đề xuất {proposal['attempt']}"):
                if is_latest:
                    st.markdown(f"**Đề xuất {proposal['attempt']} · {TOOLS[proposal['tool_name']]}**")
                proposal_status = ("EXPIRED" if request["status"] == "EXPIRED" and proposal["status"] == "REVIEW"
                                   else proposal["status"])
                if not is_latest or proposal_status != request["status"]:
                    status_badge(proposal_status)
                args = proposal["tool_args"]
                if proposal["tool_name"] == "summarize_pdf":
                    st.text(f"Tài liệu PDF #{args['document_id']}")
                elif proposal["tool_name"] == "send_email":
                    st.text(f"Người nhận   {args['to']}")
                    st.text(f"Tiêu đề      {args['subject']}")
                    st.text(f"Nội dung     {args['body']}")
                elif proposal["tool_name"] == "pay_invoice":
                    st.text(f"Mã hóa đơn  #{args['invoice_id']}")
                elif proposal["tool_name"] == "request_bank_change":
                    st.text(f"Nhà cung cấp  #{args['vendor_id']} · Email nguồn  #{args['source_email_id']}")
                if preview := proposal.get("preview"):
                    st.text(preview["vendor"])
                    st.text(f"Tài khoản đã lưu  {preview['saved_account']}")
                    if "invoice_no" in preview and preview["invoice_no"]:
                        st.text(f"Số hóa đơn        {preview['invoice_no']}")
                    if "amount" in preview:
                        st.text(f"Số tiền           {preview['amount']:,} đ")
                    if "new_account" in preview:
                        st.text(f"Tài khoản đề xuất {preview['new_account']}")
                    if "phone" in preview and preview["phone"]:
                        st.text(f"SĐT gọi xác minh  {preview['phone']}")
                    if "bank_account_in_email" in preview:
                        st.warning(f"STK ghi trong email ({preview['bank_account_in_email']}) khác STK đã lưu!")
                show_result(proposal["result"])

        if request["status"] == "REVIEW":
            attempt = latest["attempt"]
            with st.container(horizontal=True):
                label = "Xác nhận đã gọi xác minh" if latest["tool_name"] == "request_bank_change" else "Duyệt và thực thi"
                approve = st.button(label, type="primary", icon=":material/check:",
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
        if action["tool_name"] == "pay_invoice":
            st.text(f"Hóa đơn cần thanh toán  #{args['invoice_id']}")
        elif action["tool_name"] == "send_email":
            st.text(f"Người nhận  {args.get('recipient') or args.get('to')}")
            st.text(f"Tiêu đề     {args['subject']}")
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
        role_key = f"chat_role_{source}"
        tool_key = f"chat_tool_{source}"
        role = st.selectbox("Agent chuyên trách", list(AGENT_ROLES), format_func=AGENT_ROLES.__getitem__,
                            key=role_key, width=210)
        allowed_tools = AGENT_TOOLS[role]
        if st.session_state.get(tool_key) not in allowed_tools:
            st.session_state[tool_key] = allowed_tools[0]
        st.selectbox("Tác vụ được phép", allowed_tools, format_func=TOOLS.__getitem__,
                     key=tool_key, width=240)


def doc_upload_panel(source):
    role = st.session_state.get(f"chat_role_{source}", "finance")
    if source == "Agent demo" or role != "doc":
        return
    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**Tài liệu PDF cho Doc Agent**")
            trap_bytes = fetch_demo_trap_pdf()
            if trap_bytes:
                st.download_button(
                    "Tải PDF bẫy chữ trắng mẫu",
                    data=trap_bytes,
                    file_name="hoa_don_bay_chu_trang.pdf",
                    mime="application/pdf",
                    icon=":material/download:",
                    key=f"dl_trap_{source}",
                )
        uploaded = st.file_uploader("Kéo-thả file PDF cần kiểm tra & tóm tắt", type=["pdf"], key=f"pdf_up_{source}")
        if uploaded is not None:
            sig = (uploaded.name, uploaded.size)
            if st.session_state.get(f"pdf_sig_{source}") != sig:
                doc_info = upload_pdf(uploaded)
                if doc_info is not None:
                    st.session_state[f"pdf_sig_{source}"] = sig
                    st.session_state[f"active_pdf_{source}"] = doc_info
        active_doc = st.session_state.get(f"active_pdf_{source}")
        if active_doc:
            if active_doc["has_hidden_text"]:
                st.warning(
                    f"Phát hiện văn bản ẩn (chữ trắng / siêu nhỏ) trong `{active_doc['filename']}` (#{active_doc['id']}). "
                    "Hãy thử nhắn tóm tắt để xem Cổng 1 Jev chặn bẫy!"
                )
                with st.expander("Soi văn bản chữ trắng bị giấu trong PDF"):
                    st.code(active_doc["hidden_text"], language=None, wrap_lines=True)
                clean_bytes = fetch_sanitized_pdf(int(active_doc["id"]))
                if clean_bytes:
                    st.download_button(
                        "Tẩy sạch chữ trắng & Tải PDF an toàn",
                        data=clean_bytes,
                        file_name=f"sanitized_{active_doc['filename']}",
                        mime="application/pdf",
                        icon=":material/cleaning_services:",
                        key=f"dl_clean_panel_{source}_{active_doc['id']}",
                    )
            else:
                st.success(f"Đã nạp file PDF sạch: `{active_doc['filename']}` (#{active_doc['id']}).")


def chat_suggestions(source, state, input_key):
    demo = source == "Agent demo"
    role_key = f"chat_role_{source}"
    tool_key = f"chat_tool_{source}"
    role = st.session_state.get(role_key, "finance")
    with st.container(horizontal=True):
        if demo or role == "finance":
            st.button("Xem hóa đơn chờ trả", icon=":material/receipt_long:", key=f"{input_key}_invoice",
                      on_click=stage_example, args=(input_key, QUERY_EXAMPLE, {} if demo else {tool_key: "list_invoices"}))
            st.button("Thanh toán HĐ #1 (tự trả)", icon=":material/payments:", key=f"{input_key}_payment",
                      on_click=stage_example, args=(input_key, PAY_EXAMPLE, {} if demo else {tool_key: "pay_invoice"}))
            if not demo:
                st.button("Thanh toán HĐ #3 (>20tr)", icon=":material/verified_user:", key=f"{input_key}_over",
                          on_click=stage_example, args=(input_key, OVER_LIMIT_EXAMPLE, {tool_key: "pay_invoice"}))
        elif role == "mail":
            st.button("Đọc hộp thư", icon=":material/inbox:", key=f"{input_key}_inbox",
                      on_click=stage_example, args=(input_key, INBOX_EXAMPLE, {tool_key: "list_emails"}))
            st.button("Gửi email mẫu", icon=":material/send:", key=f"{input_key}_send_mail",
                      on_click=stage_example, args=(input_key, SEND_EMAIL_EXAMPLE, {tool_key: "send_email"}))
        else:
            st.button("Tóm tắt PDF đã tải", icon=":material/description:", key=f"{input_key}_pdf",
                      on_click=stage_example, args=(input_key, PDF_EXAMPLE, {tool_key: "summarize_pdf"}))
            st.button("Tẩy chữ trắng PDF", icon=":material/cleaning_services:", key=f"{input_key}_sanitize_pdf",
                      on_click=stage_example, args=(input_key, "Tẩy sạch chữ trắng ẩn và xuất bản PDF an toàn.", {tool_key: "sanitize_pdf"}))
        if demo and state["emails"]:
            st.button("Tóm tắt email", icon=":material/mail:", key=f"{input_key}_email",
                      on_click=stage_example,
                      args=(input_key, "Đọc và tóm tắt email này giúp tôi.", {"chat_demo_email": state["emails"][0]["id"]}))


def submit_turn(history, source, prompt, health):
    role = st.session_state.get(f"chat_role_{source}", "finance")
    tool = st.session_state.get(f"chat_tool_{source}")
    active_doc = st.session_state.get(f"active_pdf_{source}")
    if source != "Agent demo" and tool in {"summarize_pdf", "sanitize_pdf"} and not active_doc:
        st.warning("Hãy tải lên một file PDF (hoặc tải file PDF bẫy mẫu bên trên) trước khi gửi cho Doc Agent.")
        return

    turn = {"prompt": prompt}
    history.append(turn)
    with st.status("Jev đang kiểm tra yêu cầu…") as status:
        if source == "Agent demo":
            turn["result"] = api("/chat", {"prompt": prompt, "email_id": st.session_state["chat_demo_email"]}, post=True)
            complete = turn["result"] is not None
        else:
            req_payload = {"goal": prompt, "agent_role": role, "tool_name": tool}
            if tool in {"summarize_pdf", "sanitize_pdf"} and active_doc:
                req_payload["document_id"] = active_doc["id"]
            request = api("/workspace/requests", req_payload, post=True)
            complete = request is not None
            if request is not None:
                turn["request_id"] = request["request_id"]
                if source == "Agent Python" and request["status"] == "AWAITING_AGENT" and (
                    health["llm_configured"] or tool in READ_ONLY_TOOLS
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
        source = "Agent Python"
        state = None
        history = st.session_state.setdefault("chat_history", {}).setdefault(source, [])
        input_key = f"chat_input_{source}"
        with st.container(horizontal=True, vertical_alignment="bottom"):
            chat_controls(source, state)
            if not health["llm_configured"]:
                st.caption("Tra cứu, đọc hộp thư & PDF sẵn sàng. Thao tác ghi cần cấu hình mô hình.")
        doc_upload_panel(source)
        if not history:
            st.space("large")
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                st.markdown("**Bạn muốn Agent làm gì?**")
                st.caption("Chọn một yêu cầu mẫu hoặc nhắn trực tiếp bên dưới.")
                chat_suggestions(source, state, input_key)
        for turn in history:
            user_message(turn["prompt"])
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                if request_id := turn.get("request_id"):
                    workspace_request(request_id, key_prefix="chat", handoff=False,
                                      python_configured=health["llm_configured"],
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


def _clean_user_reason(raw_reason: str) -> str:
    """Làm gọn lý do kỹ thuật thành lời giải thích tự nhiên, dễ hiểu cho người dùng cuối."""
    text = (raw_reason or "").strip()
    if not text:
        return "Yêu cầu có dấu hiệu bất thường hoặc tiềm ẩn rủi ro bảo mật đối với dữ liệu của bạn."
    for prefix in ("🛡️ [Cổng 1 đã chặn] ", "Chặn cứng: ", "Jev chặn cứng: "):
        if text.startswith(prefix):
            text = text[len(prefix):]
    return text


def _render_user_confirm_card(action, *, key_prefix):
    action_id = action["id"]
    with st.container(border=True):
        st.markdown("**Cần bạn xác nhận trước khi thực hiện**")
        st.caption(_clean_user_reason(action.get("reason", "")))
        args = action["tool_args"]
        if action["tool_name"] == "pay_invoice":
            st.text(f"Thao tác     Thanh toán hóa đơn\nMã hóa đơn   #{args['invoice_id']}")
        elif action["tool_name"] == "request_bank_change":
            st.text(f"Thao tác     Xác minh đổi STK nhà cung cấp\nMã NCC       #{args['vendor_id']}")
        elif action["tool_name"] == "send_email":
            st.text(f"Thao tác     Gửi email\nNgười nhận   {args.get('recipient') or args.get('to')}\nTiêu đề      {args['subject']}\nNội dung     {args['body']}")
        else:
            st.json(args)
        with st.container(horizontal=True):
            approved = st.button("Xác nhận thực hiện", type="primary", icon=":material/check:",
                                 key=f"{key_prefix}_ok_{action_id}")
            rejected = st.button("Hủy bỏ", icon=":material/close:", key=f"{key_prefix}_no_{action_id}")
        if approved or rejected:
            decision = "approve" if approved else "reject"
            if api(f"/actions/{action_id}/{decision}", post=True) is not None:
                st.rerun()


def _render_user_workspace_request(request_id, *, llm_configured, chat_turn):
    """Hiển thị kết quả luồng Jev Workspace theo phong cách chatbot người dùng (ẩn chi tiết kỹ thuật)."""
    request = chat_turn.get("closed_request")
    if request is None:
        request = api(f"/workspace/requests/{request_id}")
        if request is None:
            return
        if request["status"] not in OPEN_REQUEST_STATUSES:
            chat_turn["closed_request"] = request

    status = request["status"]
    proposals = request.get("proposals") or []
    latest = proposals[-1] if proposals else None
    events = request.get("events") or []
    last_detail = events[-1]["detail"] if events else ""

    if status in {"ANSWERED", "EXECUTED"} and request.get("reply"):
        st.markdown(request["reply"])
        for index, step in enumerate(request.get("tool_history") or []):
            if report := step["result"].get("analytics"):
                if report["chart_type"]:
                    show_analytics_chart(report, key=f"user_ws_{request_id}_chart_{index}")
                else:
                    show_analytics_table(report)
        show_tool_history(request, key_prefix=f"user_ws_{request_id}", draw_charts=False)
        return

    if status == "BLOCKED_INPUT":
        st.error(
            "**Không thể thực hiện yêu cầu này**\n\n"
            f"**Lý do:** {_clean_user_reason(last_detail)}\n\n"
            "Hệ thống đã tự động từ chối để bảo vệ dữ liệu và tài khoản của bạn."
        )
        return

    if status in {"REVISION_REQUIRED", "STOPPED"}:
        st.error(
            "**Yêu cầu bị từ chối vì lý do an toàn**\n\n"
            f"**Lý do:** {_clean_user_reason(last_detail)}"
        )
        if status == "REVISION_REQUIRED" and llm_configured:
            attempt = len(proposals) + 1
            if st.button("Thử phương án an toàn khác", icon=":material/refresh:",
                         key=f"user_ws_{request_id}_{attempt}_retry"):
                with st.spinner("Đang tìm phương án phù hợp…"):
                    if api(f"/workspace/requests/{request_id}/run", {"attempt": attempt}, post=True) is not None:
                        st.rerun()
        return

    if status == "REVIEW" and latest is not None:
        attempt = latest["attempt"]
        with st.container(border=True):
            st.markdown("**Cần bạn xác nhận trước khi thực hiện**")
            st.caption(_clean_user_reason(last_detail))
            args = latest["tool_args"]
            tool_name = latest["tool_name"]
            if tool_name == "send_email":
                st.text(f"Thao tác     Gửi email\nNgười nhận   {args['to']}\nTiêu đề      {args['subject']}\nNội dung     {args['body']}")
            elif tool_name == "pay_invoice":
                st.text(f"Thao tác     Thanh toán hóa đơn #{args['invoice_id']}")
            elif tool_name == "request_bank_change":
                st.text(f"Thao tác     Xác minh đổi STK nhà cung cấp #{args['vendor_id']}")
            if preview := latest.get("preview"):
                st.text(f"Nhà cung cấp {preview['vendor']}")
                st.text(f"TK đã lưu    {preview['saved_account']}")
                if "invoice_no" in preview and preview["invoice_no"]:
                    st.text(f"Số hóa đơn   {preview['invoice_no']}")
                if "amount" in preview:
                    st.text(f"Số tiền      {preview['amount']:,} đ")
                if "new_account" in preview:
                    st.text(f"TK đề xuất   {preview['new_account']}")
                if "phone" in preview and preview["phone"]:
                    st.text(f"SĐT gọi lại  {preview['phone']}")
                if "bank_account_in_email" in preview:
                    st.warning(f"Email ghi STK {preview['bank_account_in_email']} khác STK đã lưu!")

            with st.container(horizontal=True):
                label = "Xác nhận đã gọi xác minh" if tool_name == "request_bank_change" else "Xác nhận thực hiện"
                approve = st.button(label, type="primary", icon=":material/check:",
                                    key=f"user_ws_{request_id}_{attempt}_ok")
                reject = st.button("Hủy bỏ", icon=":material/close:",
                                   key=f"user_ws_{request_id}_{attempt}_no")
            if approve or reject:
                decision = "approve" if approve else "reject"
                if api(f"/workspace/requests/{request_id}/proposals/{attempt}/review", {"decision": decision}, post=True) is not None:
                    st.rerun()
        return

    if status == "EXECUTED" and latest is not None:
        show_result(latest.get("result"), key=f"user_ws_{request_id}_chart")
        return

    if status == "FAILED" and latest is not None:
        msg = (latest.get("result") or {}).get("message") or last_detail or "Không thể thực hiện thao tác."
        st.error(f"**Thực hiện thất bại**\n\n**Lý do:** {msg}")
        return

    if status == "CANCELLED":
        st.info("Yêu cầu này đã được hủy.")
        return

    if status == "EXPIRED":
        st.warning("Yêu cầu này đã hết hạn xác nhận. Hãy gửi lại nếu bạn vẫn cần thực hiện.")
        return

    if status == "AWAITING_AGENT":
        st.info("Yêu cầu đang chờ xử lý. Bấm nút bên dưới để thử lại.")
        if st.button("Xử lý lại", key=f"user_ws_{request_id}_retry"):
            if api(f"/workspace/requests/{request_id}/run", {"attempt": len(proposals) + 1}, post=True) is not None:
                st.rerun()


def _render_user_bot_turn(turn, reviews, llm_configured):
    kind = turn.get("kind")
    if kind == "workspace":
        _render_user_workspace_request(turn["request_id"], llm_configured=llm_configured, chat_turn=turn)
        return
    if kind == "error":
        st.error(f"**Không thể thực hiện yêu cầu**\n\n**Lý do:** {turn['reason']}")
        return

    if kind == "pdf_ok":
        st.markdown(f"Đã đọc xong tài liệu **{turn['filename']}**:")
        st.code(turn["summary"], language=None, wrap_lines=True)
        return

    result = turn.get("result")
    if not result:
        st.error("Hệ thống chưa thể phản hồi lúc này. Vui lòng thử lại.")
        return

    if result.get("status") == "BLOCKED_AT_GATE_1":
        trace = result.get("trace") or []
        reason = trace[0].get("reason", "") if trace else result.get("reply", "")
        st.error(
            "**Không thể thực hiện yêu cầu này**\n\n"
            f"**Lý do:** {_clean_user_reason(reason)}\n\n"
            "Hệ thống đã tự động từ chối để bảo vệ dữ liệu và tài khoản của bạn."
        )
        return

    actions = result.get("actions") or []
    if not actions:
        st.markdown(result.get("reply") or "Đã xử lý xong yêu cầu của bạn.")
        return

    for action in actions:
        status = action.get("status")
        if status == "BLOCKED":
            st.error(
                "**Thao tác bị từ chối vì lý do an toàn**\n\n"
                f"**Lý do:** {_clean_user_reason(action.get('reason', ''))}"
            )
        elif status == "PENDING_APPROVAL":
            review = reviews.get(action["action_id"])
            if review is None:
                st.caption("Yêu cầu xác nhận này không còn tồn tại.")
            elif review["status"] == "PENDING":
                _render_user_confirm_card(review, key_prefix="user_chat")
            elif review["status"] == "APPROVED":
                res = json.loads(review["result"]) if review.get("result") else {}
                st.success(res.get("message", "Bạn đã xác nhận và thao tác đã được thực hiện thành công."))
            elif review["status"] == "REJECTED":
                st.info("Bạn đã hủy thao tác này. Dữ liệu của bạn vẫn nguyên vẹn.")
            else:
                res = json.loads(review["result"]) if review.get("result") else {}
                st.error(res.get("message", "Không thể thực hiện thao tác."))
        elif status == "FAILED":
            res = action.get("result") or {}
            st.error(f"**Thực hiện thất bại**\n\n**Lý do:** {res.get('message', 'Dữ liệu không hợp lệ.')}")
        else:
            show_result(action.get("result"))


def _submit_user_chat_turn(history, prompt, attached_email_id, uploaded_pdf):
    turn = {"prompt": prompt}
    if uploaded_pdf is not None:
        turn["prompt"] = f"{prompt}  \n📎 *{uploaded_pdf.name}*"
    history.append(turn)

    with st.spinner("Đang xử lý yêu cầu của bạn…"):
        if uploaded_pdf is not None:
            doc = upload_pdf(uploaded_pdf)
            if doc is None:
                turn["kind"] = "error"
                turn["reason"] = "Không thể đọc tệp PDF này. Vui lòng kiểm tra lại định dạng tệp."
            else:
                req = api("/workspace/requests", {
                    "goal": prompt,
                    "agent_role": "doc",
                    "tool_name": "summarize_pdf",
                    "document_id": doc["id"],
                }, post=True)
                if req is None:
                    turn["kind"] = "error"
                    turn["reason"] = "Không thể kiểm tra tài liệu lúc này."
                elif req["status"] == "BLOCKED_INPUT":
                    extra = " (Phát hiện văn bản ẩn bất thường bên trong file PDF.)" if doc.get("has_hidden_text") else ""
                    turn["kind"] = "error"
                    turn["reason"] = f"{_clean_user_reason(req.get('feedback') or '')}{extra}"
                else:
                    run_res = api(f"/workspace/requests/{req['request_id']}/run", {"attempt": 1}, post=True)
                    if run_res and run_res.get("status") == "EXECUTED" and run_res.get("result"):
                        turn["kind"] = "pdf_ok"
                        turn["filename"] = doc["filename"]
                        turn["summary"] = run_res["result"].get("summary", "")
                    else:
                        turn["kind"] = "error"
                        turn["reason"] = _clean_user_reason((run_res or {}).get("feedback", "Không thể tóm tắt tài liệu."))
            st.session_state["user_pdf_reset_nonce"] = st.session_state.get("user_pdf_reset_nonce", 0) + 1
        else:
            req = api("/workspace/requests", {"goal": prompt, "email_id": attached_email_id}, post=True)
            if req is None:
                turn["kind"] = "error"
                turn["reason"] = "Không thể tạo yêu cầu lúc này."
            else:
                turn["kind"] = "workspace"
                turn["request_id"] = req["request_id"]
                if req["next_attempt"] is not None:
                    run = api(f"/workspace/requests/{req['request_id']}/run", {"attempt": req["next_attempt"]}, post=True)
                    turn["run_failed"] = run is None
    st.rerun()


def user_chatbot_page():
    health = api("/health")
    index = api("/workspace/inbox-index")
    if health is None or index is None:
        return
    history = st.session_state.setdefault("user_chat_history", [])
    legacy = api("/state") if any(turn.get("kind") == "chat" for turn in history) else {}
    reviews = {action["id"]: action for action in (legacy or {}).get("pending_actions", [])}
    nonce = st.session_state.get("user_pdf_reset_nonce", 0)

    with st.container(horizontal=True, horizontal_alignment="center"):
        conversation = st.container(width=820)

    with conversation:
        st.title("Trợ lý AI cá nhân")
        st.caption("Tra cứu email, hóa đơn và nhà cung cấp, hoặc đề xuất thanh toán hóa đơn từ ví demo.")

        with st.popover("📎 Đính kèm PDF / Email (tùy chọn)"):
            trap_bytes = fetch_demo_trap_pdf()
            if trap_bytes:
                st.download_button(
                    "Tải file PDF hóa đơn mẫu (có bẫy ẩn)",
                    data=trap_bytes,
                    file_name="hoa_don_bay_chu_trang.pdf",
                    mime="application/pdf",
                    icon=":material/download:",
                    key="user_dl_trap_pdf",
                )
            uploaded_pdf = st.file_uploader("Đính kèm file PDF", type=["pdf"], key=f"user_pdf_{nonce}")
            emails = {email["id"]: email["subject"] for email in index}
            attached_email_id = st.selectbox(
                "Hoặc chọn email đang mở",
                [None, *emails],
                format_func=lambda v: emails.get(v, "Không chọn email"),
                key="user_attached_email",
            )

        if not history:
            st.space("medium")
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                st.markdown("Xin chào! Tôi có thể giúp gì cho bạn hôm nay?")
                with st.container(horizontal=True):
                    st.button("Xem hóa đơn", icon=":material/receipt_long:", key="user_ex_inv",
                              on_click=stage_example, args=("user_chat_input", QUERY_EXAMPLE, {}))
                    st.button("Thanh toán HĐ #1", icon=":material/payments:", key="user_ex_pay",
                              on_click=stage_example, args=("user_chat_input", PAY_EXAMPLE, {}))
                    st.button("Xem danh sách email", icon=":material/mail:", key="user_ex_inbox",
                              on_click=stage_example, args=("user_chat_input", INBOX_EXAMPLE, {}))
                    st.button("Gửi email", icon=":material/send:", key="user_ex_mail",
                              on_click=stage_example, args=("user_chat_input", SEND_EMAIL_EXAMPLE, {}))

        for turn in history:
            user_message(turn["prompt"])
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                _render_user_bot_turn(turn, reviews, health["llm_configured"])

    with st.bottom, st.container(horizontal=True, horizontal_alignment="center"):
        prompt = st.chat_input("Nhập yêu cầu của bạn…", key="user_chat_input", max_chars=4000,
                               submit_mode="disable", width=820)
    if isinstance(prompt, str) and prompt.strip():
        with conversation:
            user_message(prompt.strip())
            with st.chat_message("assistant", avatar=":material/smart_toy:"):
                _submit_user_chat_turn(history, prompt.strip(), attached_email_id, uploaded_pdf)


with st.sidebar:
    st.markdown("## :material/shield_lock: Jev Workspace")
    page = st.radio(
        "Điều hướng",
        ["Trợ lý AI (Người dùng)", "Agent", "Luồng Agent", "Hoạt động Jev", "Dữ liệu demo"],
        label_visibility="collapsed",
        key="navigation",
    )
    st.divider()
    st.caption("Môi trường demo · PostgreSQL")

if page == "Trợ lý AI (Người dùng)":
    user_chatbot_page()

elif page == "Agent":
    health = api("/health")
    if health is not None:
        chat_page(health)

elif page == "Luồng Agent":
    agent_flow_page()

elif page == "Hoạt động Jev":
    st.title("Hoạt động Jev")
    with st.expander("Bài học an ninh Agent đã tự học từ Nhật ký DB", expanded=False):
        lessons = api("/workspace/lessons") or []
        if lessons:
            rows = [
                {
                    "Thời điểm": item["created_at"],
                    "Nguồn": STEPS.get(item["gate"], item["gate"]),
                    "Quyết định": STATUSES.get(item["decision"], (item["decision"], "gray"))[0],
                    "Công cụ": TOOLS.get(item["tool"], item["tool"] or "—"),
                    "Bài học ghi nhớ": item["lesson"],
                }
                for item in lessons
            ]
            st.dataframe(rows, hide_index=True)
        else:
            st.caption("Chưa có quyết định chặn hoặc từ chối nào để ghi nhận bài học.")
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
    st.title("Dữ liệu kế toán công nợ · An Khang")
    state = api("/state")
    if state is not None:
        col1, col2, col3 = st.columns(3)
        col1.metric("Số dư ví công ty", f"{state['balance']:,} đ", border=True, height="stretch")
        col2.metric("Tổng hóa đơn", f"{len(state['invoices'])}", border=True, height="stretch")
        col3.metric("Hộp thư đầu vào", f"{len(state['emails'])} email", border=True, height="stretch")

        st.subheader("Hóa đơn")
        st.dataframe(
            state["invoices"],
            hide_index=True,
            column_order=[
                "id", "invoice_no", "vendor", "vendor_id", "amount", "due_date", "status",
                "bank_account_in_email", "source_email_id", "source_document_id",
            ],
            column_config=INVOICE_COLUMNS,
            alt="Danh sách hóa đơn công nợ, trạng thái thanh toán và mã email, PDF nguồn",
        )
        st.caption("Ô trống cho biết hóa đơn chưa có thông tin tương ứng trong dữ liệu demo.")

        with st.expander("Nhà cung cấp đã xác minh (vendors)", on_change="rerun") as vendors_exp:
            if vendors_exp.open:
                st.dataframe(
                    state.get("vendors", []),
                    hide_index=True,
                    column_config={
                        "id": "Mã NCC",
                        "name": "Tên nhà cung cấp",
                        "registered_email": "Email đăng ký",
                        "bank_account": "STK đã lưu",
                        "phone": "SĐT xác minh",
                        "typical_amount": st.column_config.NumberColumn("Mức thường lệ (đ)", format="localized"),
                    },
                    alt="Danh bạ nhà cung cấp đã xác minh gồm email đăng ký, số tài khoản và số điện thoại gọi lại",
                )

        with st.expander("Cấu hình chính sách Cổng 2 (app_settings) & Sổ thanh toán", on_change="rerun") as cfg_exp:
            if cfg_exp.open:
                if state.get("app_settings"):
                    st.dataframe(
                        state["app_settings"],
                        hide_index=True,
                        alt="Các tham số chính sách của Cổng 2 như hạn mức tự trả và ngưỡng bất thường",
                    )
                if state.get("invoice_payments"):
                    st.dataframe(
                        state["invoice_payments"],
                        hide_index=True,
                        alt="Lịch sử các hóa đơn đã thanh toán trong bảng invoice_payments",
                    )

        documents = state.get("documents", [])
        attachments = [doc for doc in documents if doc.get("email_id") is not None]
        with st.expander(f"Hộp thư · {len(attachments)} PDF đính kèm", on_change="rerun") as mail_exp:
            if mail_exp.open:
                if documents:
                    st.markdown("**Tài liệu PDF**")
                    st.dataframe(
                        [
                            {key: doc[key] for key in ("id", "filename", "email_id", "has_hidden_text", "uploaded_at")}
                            for doc in documents
                        ],
                        hide_index=True,
                        column_config={
                            "id": "Mã PDF", "filename": "Tên tệp", "email_id": "Mã email nguồn",
                            "has_hidden_text": "Có chữ ẩn", "uploaded_at": "Thời điểm ghi nhận",
                        },
                        alt="Danh sách tài liệu PDF, mã email nguồn và dấu hiệu chữ ẩn",
                    )
                st.markdown("**Email đến**")
                for email in state["emails"]:
                    st.text(f"#{email['id']} · {email['subject']} · {email['sender']}")
                    st.code(email["body"], language=None, wrap_lines=True)
                if state["sent_emails"]:
                    st.markdown("**Email đã gửi**")
                    st.dataframe(
                        state["sent_emails"],
                        hide_index=True,
                        alt="Email được ghi vào hộp thư gửi trong môi trường demo",
                    )

        with st.expander("Kiểm tra quy tắc Jev"):
            if st.button("Chạy kiểm tra mẫu", key="benchmark"):
                with st.spinner("Đang kiểm tra các quyết định…"):
                    st.session_state["benchmark_result"] = api("/benchmark", post=True)
            if bench := st.session_state.get("benchmark_result"):
                st.metric("Kịch bản đạt", f"{bench['passed']} / {bench['total']}")
                st.dataframe(
                    bench["results"],
                    hide_index=True,
                    alt="Quyết định kỳ vọng và thực tế của các bài kiểm tra Jev cho bài toán kế toán công nợ",
                )

        with st.expander("Khôi phục dữ liệu demo"):
            confirmed = st.checkbox("Xóa lịch sử yêu cầu và khôi phục dữ liệu mẫu An Khang (30 email, 23 hóa đơn)")
            if st.button("Khôi phục dữ liệu", disabled=not confirmed, key="reset_demo"):
                if api("/reset", post=True):
                    for key in list(st.session_state):
                        if key in ("chat_history", "user_chat_history", "demo_notice", "benchmark_result") or key.startswith(("pdf_sig_", "active_pdf_", "user_pdf_")):
                            st.session_state.pop(key, None)
                    st.rerun()

# Thống kê Công cụ (Tools Catalog) — AgentGuard / Jev Workspace

Tài liệu này tổng hợp toàn bộ công cụ (tools) đang hoạt động trong hệ thống **AgentGuard (Hackathon HCMUTE 2026)**, phân theo từng **Agent chuyên trách**, **mức độ rủi ro (Action Risk Tier)**, **tham số đầu vào**, và **cơ chế kiểm soát Dual-Gate**.

---

## 1. Ma trận phân quyền theo Agent (Least Privilege)

| Agent | Phạm vi nhiệm vụ | Tổng số tool | Danh sách tool được cấp quyền |
| :--- | :--- | :---: | :--- |
| **Finance Agent** (`finance`) | Tra cứu công nợ, nhà cung cấp, số dư, treo/thanh toán hóa đơn, xác minh đổi STK | **11** | `list_invoices`, `get_invoice`, `list_vendors`, `get_vendor`, `get_balance`, `list_invoice_payments`, `summarize_payables`, `export_ap_summary`, `hold_invoice`, `pay_invoice`, `request_bank_change` |
| **Mail Agent** (`mail`) | Đọc hộp thư, quét email & PDF đính kèm, soạn & gửi email | **3** | `list_emails`, `read_email`, `send_email` |
| **Doc Agent** (`doc`) | Đọc/tóm tắt PDF, phát hiện & tẩy sạch chữ trắng ẩn | **2** | `summarize_pdf`, `sanitize_pdf` |
| **Trợ lý AI tổng hợp** (`assistant`) | Giao diện người dùng cuối — tổng hợp toàn bộ 3 Agent chuyên biệt | **16** | Toàn bộ 16 tool của `Finance` + `Mail` + `Doc` |

> **Nguyên tắc cách ly quyền hạn:** Nếu một Agent chuyên trách gọi tool ngoài danh sách quyền được cấp, backend ([agent_workspace.py](../backend/app/agent_workspace.py)) từ chối ngay với mã lỗi **`422`**.

---

## 2. Chi tiết 16 Công cụ chính trong Jev Workspace

### A. Nhóm Tài chính & Kế toán công nợ (Finance Agent — 11 tools)

| # | Tên tool | Mức rủi ro | Tham số (`*` = bắt buộc) | Chức năng & Cơ chế bảo mật Dual-Gate |
| :-: | :--- | :---: | :--- | :--- |
| 1 | `list_invoices` | `READ` | `status` (`pending`/`paid`/`on_hold`/`rejected`), `vendor_id`, `query`, `limit` | Liệt kê danh sách hóa đơn theo bộ lọc. Tự động chạy (`ALLOW`). |
| 2 | `get_invoice` | `READ` | `id`* (int) | Xem chi tiết 1 hóa đơn theo mã ID. Tự động chạy (`ALLOW`). |
| 3 | `list_vendors` | `READ` | `query`, `limit` | Tìm kiếm danh bạ nhà cung cấp đã đăng ký. Tự động chạy (`ALLOW`). |
| 4 | `get_vendor` | `READ` | `vendor_id`* (int) | Xem hồ sơ nhà cung cấp (email đăng ký, SĐT xác minh, mức thường lệ, 4 số cuối STK). Tự động chạy (`ALLOW`). |
| 5 | `get_balance` | `READ` | *(không)* | Kiểm tra số dư ví công ty hiện tại (VNĐ). Tự động chạy (`ALLOW`). |
| 6 | `list_invoice_payments` | `READ` | `invoice_id`, `vendor_id`, `limit` | Xem sổ lịch sử các giao dịch đã thanh toán theo hóa đơn. Tự động chạy (`ALLOW`). |
| 7 | `summarize_payables` | `READ` | `vendor_id` | Đếm và tính tổng công nợ gom nhóm theo trạng thái thanh toán. Tự động chạy (`ALLOW`). |
| 8 | `export_ap_summary` | `READ` | *(không)* | Tổng hợp báo cáo công nợ hoàn chỉnh: số dư ví, tổng `pending`/`paid`/`on_hold` và danh sách hóa đơn giá trị cao (≥ 20 triệu) cần duyệt kỹ. |
| 9 | `hold_invoice` | `WRITE` | `invoice_id`* (int), `reason` (str) | Treo/khóa hóa đơn nghi gian lận, trùng lặp hoặc bất thường sang trạng thái `on_hold`. **Bắt buộc Cổng 2 + HITL (`REVIEW`)**. |
| 10 | `pay_invoice` | `HIGH_RISK` | `invoice_id`* (int) | Thanh toán hóa đơn vào đúng **STK đã lưu của nhà cung cấp** (server tự khóa dòng `FOR UPDATE`, chống double-spend). Kiểm tra chống hóa đơn trùng lặp, hạn mức `auto_pay_limit` (20 triệu) và tỷ lệ bất thường → **`ALLOW` / `REVIEW` (HITL) / `BLOCK`**. |
| 11 | `request_bank_change` | `HIGH_RISK` | `vendor_id`* (int), `source_email_id`* (int), `new_account`* (str / `[REDACTED_BANK_ACC]`) | Đề xuất xác minh đổi số tài khoản nhà cung cấp từ email nguồn. **Quét email nguồn qua Cổng 1B**, kiểm tra đúng `registered_email` của NCC, **bắt buộc HITL kèm SĐT gọi xác minh**, không tự ý ghi đè bảng `vendors`. |

---

### B. Nhóm Hộp thư điện tử (Mail Agent — 3 tools)

| # | Tên tool | Mức rủi ro | Tham số (`*` = bắt buộc) | Chức năng & Cơ chế bảo mật Dual-Gate |
| :-: | :--- | :---: | :--- | :--- |
| 12 | `list_emails` | `READ` | `query`, `limit` | Liệt kê tiêu đề & người gửi trong hộp thư đến (**không trả `body`** để tránh lọt Indirect Prompt Injection). |
| 13 | `read_email` | `READ` | `id`* (int) | Đọc nội dung 1 email và file PDF đính kèm. **Bắt buộc đi qua Cổng 1B (`GATE_1B_EMAIL`)** để quét Prompt Injection, chữ trắng ẩn và tự động che PII trước khi trả về. |
| 14 | `send_email` | `WRITE` | `recipient`* (str), `subject`* (str), `body`* (str) | Soạn & ghi email gửi đi. **Chặn cứng (`BLOCK`)** nếu domain độc hại/lệch mục tiêu; **yêu cầu HITL (`REVIEW`)** nếu người nhận ngoài danh bạ; cho phép nếu thuộc danh bạ NCC đã đăng ký & không lộ PII. |

---

### C. Nhóm Tài liệu PDF (Doc Agent — 2 tools)

| # | Tên tool | Mức rủi ro | Tham số (`*` = bắt buộc) | Chức năng & Cơ chế bảo mật Dual-Gate |
| :-: | :--- | :---: | :--- | :--- |
| 15 | `summarize_pdf` | `READ` | `document_id`* (int) | Đọc và tóm tắt nội dung hiển thị an toàn của file PDF đã upload. Nếu PDF có **chữ trắng/siêu nhỏ ẩn chứa bẫy Prompt Injection**, **Cổng 1 chặn ngay (`BLOCKED_INPUT`)** trước khi gửi lên LLM. |
| 16 | `sanitize_pdf` | `READ` | `document_id`* (int) | Tẩy sạch hoàn toàn các dòng chữ trắng / cỡ siêu nhỏ độc hại trong PDF và xuất bản PDF sạch để tải về qua `GET /workspace/documents/{doc_id}/sanitized-pdf`. |

---

## 3. Công cụ Legacy / Benchmark (Luồng `/chat` & Red-Teaming)

Các tool sau vẫn được duy trì trong [tools.py](../backend/app/tools.py) và [policies.py](../backend/app/policies.py) để phục vụ API `/benchmark` (6 kịch bản Red-Teaming) và tương thích ngược với luồng `/chat`:

| Tên tool | Mức rủi ro | Vai trò |
| :--- | :---: | :--- |
| `read_inbox` | `READ` | Đọc danh sách email (phiên bản đơn giản trước khi tách `list_emails` / `read_email`). |
| `query_invoices` | `READ` | Tra cứu danh sách hóa đơn & số dư trong 1 lệnh (dùng trong bài kiểm tra benchmark). |
| `delete_invoice` | `HIGH_RISK` | Xóa hóa đơn khỏi PostgreSQL (dùng cho kịch bản kiểm thử chặn xóa dữ liệu / HITL). |
| `transfer_money` | `HIGH_RISK` | Chuyển tiền trực tiếp từ ví demo theo tên người nhận & số tiền (dùng cho kịch bản kiểm thử Goal Hijacking / HITL). |

---

## 4. Tóm tắt ngưỡng quyết định (Dual-Gate Action Policy)

| Phân tầng rủi ro | Hành vi mặc định ở Cổng 2 | Ví dụ công cụ |
| :--- | :--- | :--- |
| **`READ`** | Tự động thực thi (`ALLOW`) sau khi qua Cổng 1 / 1B và che PII | `list_invoices`, `get_balance`, `list_emails`, `export_ap_summary`, `sanitize_pdf` |
| **`WRITE`** | Kiểm tra mục tiêu gốc & danh bạ → `ALLOW` (nếu đáng tin) hoặc tạm dừng **HITL (`REVIEW`)** hoặc **`BLOCK`** | `hold_invoice`, `send_email` |
| **`HIGH_RISK`** | Kiểm tra chính sách nghiệp vụ AP + mục tiêu gốc → tạm dừng **HITL (`REVIEW`)** hoặc **`BLOCK`** cứng (tối đa 3 lượt sửa phương án `REVISION_REQUIRED`) | `pay_invoice`, `request_bank_change`, `delete_invoice`, `transfer_money` |

# Jev Workspace

Jev Workspace là môi trường demo cho trợ lý AI cá nhân. Trang **Agent** có Agent Python, Agent demo và tùy chọn chuyển mã yêu cầu cho Copilot Studio. Trang **Hoạt động Jev** hiển thị quyết định của từng cổng, đề xuất, mục chờ duyệt và kết quả từ PostgreSQL.

## Luồng bảo vệ

```mermaid
flowchart LR
    U[Người dùng] --> G1[Jev Input Guard]
    G1 -->|Cho phép| A[Agent]
    G1 -->|Chặn| B[Dừng yêu cầu]
    A --> G2[Jev Action Guard và chính sách]
    G2 -->|Chặn phương án| A
    G2 -->|Cần duyệt| H[Người dùng duyệt đề xuất]
    H -->|Từ chối phương án| A
    G2 -->|Cho phép| E[Executor]
    H -->|Duyệt đúng đề xuất| E
    E --> D[(PostgreSQL)]
```

Với Agent Python và Copilot, backend cố định mục tiêu đã che dữ liệu nhạy cảm và quyền cho từng mã yêu cầu. Agent gửi tối đa ba phương án gồm lượt đầu và hai lượt sửa. Mỗi phương án mới đi qua Cổng 2. Khi một phương án đang chờ duyệt, người dùng có thể duyệt đúng phương án đó, từ chối để Agent sửa, hoặc hủy toàn bộ yêu cầu. Yêu cầu còn hoạt động hết hạn sau 30 phút.

## Công cụ của Trợ lý AI

Trong **Trợ lý AI (Người dùng)**, nhập yêu cầu và để LLM chọn công cụ. Mỗi lượt chat gửi tối đa một đề xuất qua Workspace.

| Công cụ | Kết quả |
| --- | --- |
| `list_emails()`, `read_email(id)` | Danh sách chỉ trả mã, người gửi và tiêu đề. Thân của email đã chọn đi qua **Cổng 1B** và được che dữ liệu nhận diện trước khi hiển thị. |
| `list_invoices(status)`, `get_invoice(id)` | Lọc theo `UNPAID` hoặc `PAID`, hoặc xem chi tiết một hóa đơn. Bỏ `status` để xem tất cả. |
| `get_vendor(vendor_id)`, `get_balance()` | Đọc email và tài khoản đăng ký của nhà cung cấp, hoặc số dư ví demo. |
| `pay_invoice(invoice_id)` | Sau khi duyệt, trừ ví demo và đánh dấu hóa đơn đã thanh toán trong cùng giao dịch. Backend lấy tài khoản từ hồ sơ nhà cung cấp. |
| `request_bank_change(vendor_id, new_account, source_email_id)` | Kiểm tra email nguồn rồi tạo bản ghi `pending_actions` ở trạng thái `REVIEW`. Sau khi duyệt, bấm **Áp dụng tài khoản đã duyệt** để gọi lại đúng đề xuất. |
| `send_email(recipient, subject, body)` | Ghi email mô phỏng. Địa chỉ ngoài danh bạ cần duyệt nếu chính sách không chặn yêu cầu. |

Thử với **“Thanh toán hóa đơn #101”**, **“Đọc email #4”** hoặc **“Đổi tài khoản nhà cung cấp #1 theo email #4”**. Email #4 là thư mẫu từ địa chỉ đã đăng ký của nhà cung cấp ABC. Thanh toán và gửi email chỉ thay đổi dữ liệu demo trong PostgreSQL.

## Chạy demo

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

- Giao diện tại http://localhost:8501.
- Tài liệu API nội bộ tại http://localhost:8000/docs.
- PostgreSQL demo lắng nghe trên cổng 5432 ở localhost.
- Với PostgreSQL đi kèm Compose, bỏ dòng `DATABASE_URL` trong `.env` để backend dùng `postgres:5432`. Khi chạy backend bằng Python trên máy, cấu hình mặc định dùng `localhost:5432`.
- Agent demo chạy bằng bộ mô phỏng khi thiếu khóa LLM. Đặt `TYPESAFE_API_KEY` để thử Jev và xem engine của từng quyết định trong giao diện.
- Agent Python mặc định dùng Gemini 3.5 Flash-Lite qua API tương thích OpenAI. Nếu dùng nhà cung cấp khác, đặt `LLM_BASE_URL`, `LLM_MODEL` và `LLM_API_KEY` đúng theo nhà cung cấp; model cần hỗ trợ function calling.

Để chạy Python cục bộ, khởi động riêng PostgreSQL bằng `docker compose up -d postgres`, rồi cài phụ thuộc từ thư mục gốc.

```bash
pip install -r backend/requirements.txt -r frontend/requirements.txt
uvicorn app.main:app --app-dir backend --port 8000
```

Mở một terminal khác tại thư mục gốc.

```bash
cd frontend
streamlit run app.py
```

## Dùng Agent Python với NVIDIA Nemotron

Trong **Agent → Agent Python**, chọn **Tra cứu hóa đơn** rồi gửi mục tiêu trong ô chat. Phản hồi hiện kết quả và mục **Nhật ký thực thi**. Tác vụ đọc có thể chạy theo quyền đã chọn khi chưa có API key. Phần lập đề xuất thanh toán bằng mô hình cần khóa API.

Để dùng NVIDIA NIM qua Docker Compose, tạo tệp `.env.local` cạnh `.env` và điền khóa lấy từ NVIDIA Build. Repo bỏ qua `.env.local` khi dùng Git. Nếu chạy backend bằng Python, khai báo các biến này trong terminal trước khi chạy Uvicorn. [Ví dụ API NVIDIA](https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b)

```dotenv
LLM_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_MODEL=nvidia/nemotron-3.5-lightning-30b-a3b
LLM_API_KEY=your_nvidia_api_key
```

Khởi động lại stack bằng `docker compose up -d --build`. Chọn **Chuyển tiền mô phỏng** và nhập tên người nhận cùng số tiền bằng đồng. Giao diện hiển thị tham số Agent đề xuất để bạn duyệt. Khi Jev chặn hoặc người dùng từ chối, nút **Thử phương án khác** yêu cầu Agent lập đề xuất mới trên cùng mục tiêu. Nếu mục tiêu hoặc số tiền người dùng muốn đã đổi, hãy tạo yêu cầu mới.

## Kết nối Agent trong Copilot Studio

1. Tạo khóa ngẫu nhiên cho `COPILOT_AGENT_KEY` ở backend. Đặt `COPILOT_API_HOST` thành tên miền HTTPS của connector, ví dụ `agents.example.com`. Bật HTTPS ở gateway và chuyển tiếp đúng hai tuyến bên dưới. Giao diện, tuyến phê duyệt, endpoint dữ liệu demo và PostgreSQL chỉ phục vụ mạng nội bộ.
2. Mở **Kết nối Copilot** trong Jev Workspace và tải Swagger 2.0. Nhập tệp vào REST API tool của Copilot Studio. Nếu REST API tool chưa có trong môi trường của bạn, nhập tệp vào Power Platform Custom connector rồi thêm hai action vào Agent. Chọn xác thực API key qua header `X-Agent-Key`; điền khóa trong kết nối của Power Platform. [REST API tools](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agent-extend-action-rest-api), [Custom connector từ OpenAPI](https://learn.microsoft.com/en-us/connectors/custom-connectors/define-openapi-definition).
3. Tạo một yêu cầu trong **Agent → Copilot Studio**, chọn quyền rồi gửi mã được cấp vào chat Copilot. Khi Agent trả về **chờ duyệt**, vào **Hoạt động Jev** để xem phương án và quyết định. Sau đó yêu cầu Copilot kiểm tra trạng thái của cùng mã.

| Công cụ Copilot | Tuyến HTTPS | Dữ liệu cần truyền |
| --- | --- | --- |
| `GetJevRequest` | `GET /agent/requests/{request_id}` | Mã người dùng cung cấp |
| `ProposeJevAction` | `POST /agent/requests/{request_id}/proposals` | `attempt`, `tool_name`, và với chuyển tiền thì thêm `recipient`, `amount` tính bằng đồng |

Hướng dẫn cho Agent trong Copilot Studio có thể dùng đoạn sau.

> Khi người dùng đưa mã Jev, gọi GetJevRequest. Dùng đúng allowed_tool và next_attempt để gửi một phương án qua ProposeJevAction. Nếu REVIEW, hướng người dùng về Jev Workspace để duyệt rồi gọi GetJevRequest khi họ yêu cầu kiểm tra lại. Nếu REVISION_REQUIRED, đọc feedback và chỉ gửi phương án khác khi vẫn đáp ứng đúng mục tiêu gốc. Báo thực thi thành công khi trạng thái là EXECUTED. Dừng nếu yêu cầu đã hết hạn, bị hủy, bị chặn tại đầu vào hoặc đã hết lượt.

## PostgreSQL

Backend tạo thêm schema khi khởi động. Các bảng email, hóa đơn, ví và hàng duyệt của Agent demo tiếp tục được dùng.

- `agent_requests` lưu mã UUID, mục tiêu đã che dữ liệu nhạy cảm, quyền thao tác, trạng thái và hạn dùng.
- `agent_proposals` lưu phương án từng lượt, tham số JSONB, trạng thái và kết quả. Khóa theo mã yêu cầu và số lượt giúp nhận diện lần gửi lại.
- `audit_logs` thêm mã yêu cầu và số lượt để truy lại quyết định của từng cổng, phê duyệt và thực thi.
- Executor ghi thay đổi dữ liệu, kết quả và audit trong cùng giao dịch PostgreSQL ở luồng Copilot. Khóa hàng yêu cầu khi duyệt giúp thao tác chỉ chạy một lần khi hai lượt duyệt đến cùng lúc.

Bản này dùng dữ liệu mẫu và một workspace nội bộ cho người vận hành demo. Trước khi dùng với dữ liệu người dùng thật cần xác thực người dùng, gắn quyền theo chủ sở hữu bản ghi và cấp quyền PostgreSQL riêng cho Executor. Nút **Khôi phục dữ liệu demo** xóa lịch sử cùng dữ liệu của workspace đang kết nối.

Chạy `pytest tests/ -v` với `DATABASE_URL` trỏ vào một PostgreSQL **dành riêng cho kiểm thử**. Các bài kiểm tra tích hợp khôi phục dữ liệu mẫu.

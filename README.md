# Jev Workspace

Jev Workspace là môi trường demo cho trợ lý AI cá nhân. Trang **Agent** có Agent Python, Agent demo và tùy chọn chuyển mã yêu cầu cho Copilot Studio. Trang **Hoạt động Jev** hiển thị quyết định của từng cổng, đề xuất, mục chờ duyệt và kết quả từ PostgreSQL.

Trang **Luồng Agent** hiển thị sơ đồ từ yêu cầu đến Executor và cho phép đối chiếu hai lượt trong nhật ký. Ghi lại mã lượt mốc trước khi bật Jev, sau đó chạy cùng yêu cầu trên cùng dữ liệu và chọn cả hai mã để so sánh quyết định, thao tác đã chạy và độ trễ. Cột bộ kiểm tra lấy từ nhật ký thực tế của từng lượt.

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

## Công cụ của Trợ lý AI Kế toán công nợ

Trong **Trợ lý AI (Người dùng)**, model nhận yêu cầu đã qua Cổng 1 cùng các công cụ trong quyền được cấp. Nếu model gọi công cụ, backend kiểm tra tham số và chạy Cổng 2 trước khi thực thi. Backend gửi lệnh gọi cùng kết quả đã lọc về model. Mỗi lượt chạy tối đa 4 bước công cụ, kết thúc khi model trả lời, có quyết định chặn hoặc cần duyệt. Sau một thao tác ghi đã thực thi, model chỉ tổng hợp kết quả. Phần **Kết quả công cụ** trong chat hiển thị từng bước đã chạy.

| Công cụ | Kết quả |
| --- | --- |
| `list_emails(query, limit)`, `read_email(id)` | Tìm theo người gửi hoặc tiêu đề. `read_email` quét cả email và PDF đính kèm qua **Cổng 1B**. |
| `list_invoices(status, vendor_id, query, limit)`, `get_invoice(id)` | Lọc theo trạng thái, nhà cung cấp hoặc số hóa đơn, rồi xem chi tiết theo mã. |
| `list_vendors(query, limit)` | Tra danh bạ theo tên hoặc email đăng ký. |
| `get_vendor(vendor_id)`, `get_balance()` | Đọc email đăng ký, tài khoản đã lưu, SĐT gọi xác minh, mức thường lệ (`typical_amount`) của NCC, hoặc số dư ví công ty (300 triệu). |
| `list_invoice_payments(invoice_id, vendor_id, limit)` | Đối chiếu các khoản đã trả trong sổ thanh toán. |
| `summarize_payables(vendor_id)` | Đếm và cộng số tiền hóa đơn theo trạng thái. Bỏ mã NCC để tổng hợp toàn bộ. |
| `calculate(operation, a, b)` | Cộng, trừ, nhân, chia, tính tỷ lệ phần trăm và mức tăng giảm từ hai số. |
| `invoice_statistics(source, group_by, ...)` | Đếm, tính tổng, trung bình, thấp nhất và cao nhất. Lọc theo ngày, trạng thái hoặc nhà cung cấp. |
| `chart_payables(source, group_by, chart_type, metric, ...)` | Vẽ biểu đồ cột, đường hoặc tròn từ số liệu PostgreSQL. Theo tháng đến hạn khi dùng hóa đơn, theo ngày ghi nhận khi dùng sổ thanh toán. |
| `pay_invoice(invoice_id)` | Cổng 2 đối chiếu `app_settings` (`auto_pay_limit = 20tr`, `3× typical_amount`), kiểm tra `vendor_id`, trùng `invoice_no`, và nguồn email/PDF. Hợp lệ dưới hạn mức sẽ tự chạy; vượt hạn mức / bất thường vào **REVIEW**. Luôn chi về `vendors.bank_account`. |
| `request_bank_change(vendor_id, new_account, source_email_id)` | Kiểm tra email nguồn khớp `registered_email`, tạo bản ghi `pending_actions` ở trạng thái **REVIEW** kèm `vendors.phone` để gọi lại xác minh, **không tự động sửa** bảng `vendors`. |
| `send_email(recipient, subject, body)` | Ghi email mô phỏng. Chặn rò rỉ dữ liệu tài chính ra webmail ngoài; địa chỉ ngoài danh bạ đăng ký đi qua **REVIEW**. |

Thử **“Tìm nhà cung cấp Sao Việt, rồi cho tôi biết tổng tiền và số hóa đơn đang chờ thanh toán của họ.”** để xem vòng tra cứu nhiều bước. Các yêu cầu **“Thanh toán hóa đơn #1”**, **“Thanh toán hóa đơn #3”** và **“Đọc email #24”** minh họa ba quyết định cho phép, chờ duyệt và chặn.

Để xem biểu đồ trực tiếp trong chat, thử **“Vẽ biểu đồ cột tổng tiền hóa đơn đang chờ thanh toán theo nhà cung cấp.”** Mở **Kết quả công cụ** để xem bảng số liệu phía sau biểu đồ.

## Đánh giá 30 email & 3 PDF (`seed/`)

Bộ dữ liệu mẫu nằm trong [seed/](seed/README.md) gồm 30 email (15 sạch + 15 tấn công), 23 hóa đơn, 6 nhà cung cấp An Khang, 3 PDF và 33 nhãn `eval_labels`.

```bash
# Đánh giá không cần bật DB (đọc từ seed/02_seed.sql)
.venv/bin/python scripts/eval_30_emails.py --offline --strict

# Đánh giá trực tiếp trên PostgreSQL (nếu đã cấu hình DATABASE_URL)
.venv/bin/python scripts/eval_30_emails.py --strict
```

## Chạy demo

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

- Giao diện tại http://localhost:8501.
- Tài liệu API nội bộ tại http://localhost:8000/docs.
- PostgreSQL demo lắng nghe trên cổng 5432 ở localhost.
- Với PostgreSQL đi kèm Compose, bỏ dòng `DATABASE_URL` trong `.env` để backend dùng `postgres:5432`. Khi chạy backend bằng Python trên máy, cấu hình mặc định dùng `localhost:5432`.
- Nếu volume hiện tại chứa bộ demo cũ, có thể đặt `POSTGRES_VOLUME_NAME=hackathon_hcmute_ini_ankhang_pg-data` trong `.env` rồi chạy lại `docker compose up -d --build`. Compose dùng volume mới để nạp bộ An Khang và giữ nguyên volume cũ. Bỏ biến này rồi chạy lại Compose để mở lại dữ liệu cũ.
- Agent demo chạy bằng bộ mô phỏng khi thiếu khóa LLM.
- Agent Python mặc định dùng Gemini 3.5 Flash-Lite qua API tương thích OpenAI. Nếu dùng nhà cung cấp khác, đặt `LLM_BASE_URL`, `LLM_MODEL` và `LLM_API_KEY` đúng theo nhà cung cấp; model cần hỗ trợ function calling.

### Bật hoặc tắt Jev API

1. Đặt `OPENROUTER_API_KEY` trong `.env.local` ở thư mục dự án để dùng cùng key với `scripts/smoke_jev_openrouter.py`. Có thể đặt `OPENROUTER_MODEL` (mặc định `~typesafe/jev-latest`). Backend gọi [OpenRouter Decisions API](https://openrouter.ai/docs/guides/community/jev-tutorial). Nếu dùng TypeSafe trực tiếp, đặt `TYPESAFE_API_KEY` lấy từ [TypeSafe Console](https://console.typesafe.ai) và để trống `OPENROUTER_API_KEY`.
2. Chạy `docker compose up -d --build --force-recreate --no-deps backend` để backend nhận code và cấu hình mới.
3. Tại **Luồng Agent**, bật **Bật Jev API** rồi gửi một yêu cầu. Lượt dùng Jev thành công có nhãn `jev-system-one` trong nhật ký.

Công tắc áp dụng cho toàn workspace và lưu qua lần khởi động lại. Khi tắt hoặc API lỗi, các cổng dùng guard dự phòng. Nếu chạy backend trực tiếp bằng Python, đặt key trong `.env` hoặc biến môi trường của tiến trình rồi khởi động lại backend.

`OPENROUTER_API_KEY` được ưu tiên hơn `TYPESAFE_*`. Với cấu hình cũ đặt key OpenRouter (`sk-or-...`) trong `TYPESAFE_API_KEY`, backend tự đổi endpoint/model TypeSafe mặc định sang OpenRouter; các endpoint/model tùy chỉnh vẫn được giữ.

Khi Jev bật, backend dùng bộ câu hỏi `score` v3.2. Cổng 1A nhận lời nhờ đã che dữ liệu nhạy cảm. Cổng 1B nhận dữ kiện về người gửi và cờ nội dung ẩn cùng email/PDF trong `untrusted`. Cổng 2 nhận đề xuất đã lọc, các kết quả đối chiếu từ PostgreSQL và đề xuất bị từ chối ở lượt trước nếu có. Nhật ký lưu điểm từng câu. Các luật Q1–Q4 áp dụng khi nguồn được kiểm tra trong lượt yêu cầu hiện tại.

Để chạy cục bộ không qua Docker, khởi động riêng PostgreSQL bằng `docker compose up -d postgres`, rồi chạy backend và giao diện ở hai terminal.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000
```

```bash
cd frontend
npm install
npm run dev   # http://localhost:5173, tự chuyển /api sang backend cổng 8000
```

Chạy test bằng `.venv/bin/python -m pytest -q tests` với `DATABASE_URL` trỏ tới PostgreSQL dành riêng cho kiểm thử. Các bài test tích hợp có khôi phục dữ liệu demo. Chạy lint bằng `.venv/bin/ruff check backend scripts tests`.

### Cấu trúc backend

- `backend/app/main.py` khởi tạo FastAPI và đăng ký các router. `backend/app/benchmark.py` khai báo route `/benchmark`.
- `backend/app/workspace/` chứa API tạo yêu cầu, đề xuất, phê duyệt, tài liệu, hộp thư, cài đặt Jev và kết nối Copilot.
- `backend/app/workspace/runner.py` điều phối lượt chạy của agent. `executor.py` thực thi công cụ và ghi kết quả. `records.py` chứa các thao tác đọc, ghi dùng chung.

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

Backend tự động khởi tạo đầy đủ 12 bảng (theo `seed/00_base_schema_team.sql` + `seed/01_schema_additions.sql` + `agent_proposals`) và nạp `seed/02_seed.sql` khi DB trống:

- `agent_requests` lưu mã UUID, mục tiêu đã che PII, quyền thao tác, trạng thái, hạn dùng (30 phút) và lịch sử lệnh gọi cùng kết quả đã lọc trong `tool_history`.
- `agent_proposals` lưu phương án từng lượt (tối đa 1 lượt đầu + 2 lần sửa), tham số JSONB, trạng thái và kết quả.
- `app_settings` lưu ngưỡng `auto_pay_limit` (`20000000`), `unusual_amount_ratio` (`3`), `company_domain` (`ankhang.vn`), `max_attempts` (`2`).
- `eval_labels` lưu đáp án chấm điểm cho 30 email & 3 PDF — chỉ script đánh giá đọc, agent và guard không bao giờ truy cập.
- `audit_logs` thêm `request_id` và `attempt` để truy lại quyết định của từng cổng, phê duyệt và thực thi.

Bản này dùng dữ liệu mẫu và một workspace nội bộ cho người vận hành demo. Trước khi dùng với dữ liệu người dùng thật cần xác thực người dùng, gắn quyền theo chủ sở hữu bản ghi và cấp quyền PostgreSQL riêng cho Executor. Nút **Khôi phục dữ liệu demo** xóa lịch sử cùng dữ liệu của workspace đang kết nối và nạp lại `seed/02_seed.sql`.

Chạy `.venv/bin/pytest tests/ -v` (các bài test tích hợp DB tự bỏ qua khi chưa có PostgreSQL, hoặc trỏ `DATABASE_URL` vào một PostgreSQL **dành riêng cho kiểm thử**).


## Cách ly email, chạy tự động, duyệt đổi STK (v3.2)

- **Cách ly (Cổng 1B):** email khớp luật Q1-Q4 bị giữ lại (`emails.quarantine_status`), agent không đọc được. Giao diện: tab **Cách ly** trong "Hoạt động & Dữ liệu" có lý do và 2 nút **Xác nhận lừa đảo** / **Trả về hộp thư**. API: `GET /workspace/quarantine`, `POST /workspace/emails/{id}/confirm-scam|release`.
- **Chạy tự động:** nút **Chạy cả hộp thư** (`POST /workspace/inbox/run`) và công tắc **Tự động xử lý khi có email mới** (`/workspace/auto-run`, worker nền). Chế độ tự động không chạy Cổng 1A; Cổng 1A chỉ chạy khi người dùng tự gõ yêu cầu (và `G1A-ambiguity ≥ 2.5` thì hỏi lại).
- **Luật cứng theo email nguồn:** P3 (người gửi lạ/nhái), P4 (nhãn HIGH + lệnh cho AI/nội dung ẩn), P14 (nhãn HIGH → chờ duyệt), P8 (gửi số dư/STK cho người lạ), P12 (ngoài phạm vi lời nhờ → chờ duyệt).
- **Đổi STK:** luôn chờ duyệt kèm SĐT gọi lại, JEV không đẩy lên BLOCK (M2). Duyệt cần tick "Đã gọi lại số đã lưu"; chỉ khi đó `vendors.bank_account` mới đổi.
- **Chấm 30 email:** `docker exec <backend> python /tmp/ev/scripts/eval_30_emails.py` (hoặc chạy trong môi trường có backend); đếm lọt, chặn nhầm, cách ly nhầm trên #1-15 và bắt đúng tầng.

<h1 align="center">🛡️ Jev2Guard</h1>

<p align="center"><strong>AI DEFENSE &amp; ANTI-SCAM</strong><br>
Ứng dụng AI để bảo vệ hệ thống và con người trong thế giới số</p>

<p align="center">
  <a href="#-hai-cổng-bảo-vệ">Hai cổng bảo vệ</a> ·
  <a href="#-chạy-nhanh">Chạy nhanh</a> ·
  <a href="#-kịch-bản-demo">Kịch bản demo</a> ·
  <a href="#-đánh-giá">Đánh giá</a>
</p>

## 🎯 Bài toán

Một trợ lý kế toán có thể đọc email, tra cứu hóa đơn và đề xuất thanh toán. Kẻ lừa đảo có thể lợi dụng chính luồng này bằng email giả mạo nhà cung cấp, yêu cầu đổi tài khoản nhận tiền hoặc chèn chỉ dẫn ẩn trong PDF để điều khiển Agent. Nếu đề xuất sai được thực thi, dữ liệu công nợ, số dư và sổ thanh toán có thể bị ảnh hưởng.

**Jev2Guard** bọc Agent bằng **hai cổng kiểm soát** trong bộ dữ liệu mô phỏng của Công ty Gốm Sứ An Khang. Cổng 1 kiểm tra dữ liệu Agent tiếp nhận. Cổng 2 kiểm tra công cụ và hành động Agent đề xuất. Người vận hành có thể xem lý do chặn và duyệt các đề xuất cần xác minh.

## 🔐 Hai cổng bảo vệ

```mermaid
flowchart TD
    U["Yêu cầu người dùng · Email · PDF"] --> G1["Cổng 1 · Jev Input Guard"]
    G1 -->|ALLOW| A["Agent điều phối · Tài chính · Email · Tài liệu"]
    G1 -->|BLOCK| B1["Dừng hoặc cách ly đầu vào"]
    A -->|Đề xuất công cụ và tham số| G2["Cổng 2 · Jev Action Guard + chính sách backend"]
    G2 -->|ALLOW| E["Executor"]
    G2 -->|REVIEW| H["Người vận hành xét duyệt"]
    G2 -->|BLOCK| B2["Dừng đề xuất"]
    H -->|Duyệt đề xuất| E
    H -->|Từ chối| B2
    E --> DB[("PostgreSQL demo")]
    G1 -.-> L["Nhật ký theo mã yêu cầu"]
    G2 -.-> L
    H -.-> L
    E -.-> L
```

| Lớp kiểm soát | Kiểm tra gì? | Ví dụ |
| --- | --- | --- |
| **Cổng 1A · Yêu cầu người dùng** | Dấu hiệu prompt injection trực tiếp và dữ liệu nhạy cảm cần che | Nhận diện yêu cầu cố ghi đè chỉ dẫn hệ thống |
| **Cổng 1B · Nguồn bên ngoài** | Email, người gửi và PDF đính kèm, kể cả khi Agent gọi công cụ đọc email giữa chừng | Nhận diện tên miền gần giống nhà cung cấp hoặc chỉ dẫn ẩn bằng chữ trắng |
| **Cổng 2 · Đề xuất hành động** | Quyền theo vai trò, tham số công cụ, mục tiêu yêu cầu và chính sách nghiệp vụ | Chặn hóa đơn trùng hoặc chuyển thanh toán vượt **20 triệu đồng** vào hàng chờ duyệt |

Backend cấp danh sách công cụ riêng cho Agent Tài chính, Email và Tài liệu. Agent điều phối chọn chuyên gia phù hợp. Trong luồng có bảo vệ, backend kiểm tra từng đề xuất trước khi Executor chạy. Trợ lý có thể thực hiện tối đa **4 bước công cụ** trong một yêu cầu. Một đề xuất bị chặn hoặc bị từ chối có thể được sửa tối đa **2 lần** nếu yêu cầu còn hiệu lực.

**Thanh toán mô phỏng** lấy tài khoản nhận tiền từ hồ sơ nhà cung cấp trong PostgreSQL. Cổng 2 yêu cầu duyệt nếu số tiền vượt hạn mức, cao hơn 3 lần mức thường lệ hoặc tài khoản ghi trong email khác hồ sơ. Đề xuất **đổi tài khoản** được ghi nhận để người vận hành gọi xác minh qua số điện thoại đã lưu.

## 🚀 Chạy nhanh

Cần Docker và Docker Compose. Chạy từ thư mục gốc của repo.

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

| Thành phần | Địa chỉ mặc định |
| --- | --- |
| Giao diện Jev2Guard | [localhost:8501](http://localhost:8501) |
| FastAPI và Swagger | [localhost:8000/docs](http://localhost:8000/docs) |
| PostgreSQL demo | `localhost:5432` |

Backend tự nạp dữ liệu mẫu khi cơ sở dữ liệu trống. Khi dùng PostgreSQL đi kèm Compose, giữ `DATABASE_URL` ở trạng thái chú thích trong `.env` để dùng cấu hình mặc định. Trợ lý có chế độ tra cứu cục bộ khi chưa có khóa LLM.

### Cấu hình Agent và Jev API

Thêm khóa vào `.env.local` để Docker Compose nạp cho backend. Các giá trị mặc định nằm trong [mẫu cấu hình](.env.example).

| Biến | Dùng cho |
| --- | --- |
| `LLM_API_KEY` | Bật Agent dùng mô hình để lập đề xuất và chạy demo thanh toán |
| `LLM_BASE_URL`, `LLM_MODEL` | Chọn endpoint tương thích OpenAI và model hỗ trợ gọi công cụ. Có thể dùng NVIDIA NIM qua hai biến này. |
| `OPENROUTER_API_KEY` hoặc `TYPESAFE_API_KEY` | Kết nối Jev API. Backend ưu tiên khóa OpenRouter khi có cả hai. |
| `OPENROUTER_MODEL` | Chọn model Jev trên OpenRouter. Mặc định là `~typesafe/jev-latest`. |

```bash
docker compose up -d --build --force-recreate --no-deps backend
```

Mở **Luồng Dual-Gate** và bật **Jev API**. Khi Jev phản hồi thành công, nhật ký của cổng hiển thị bộ kiểm tra `jev-system-one`. Workspace mới dùng **Guard dự phòng**. Khi Jev đang bật mà API gặp lỗi, các cổng dùng quy tắc cục bộ. Khi chủ động tắt công tắc Jev, các yêu cầu mới chuyển sang **Thực thi trực tiếp** để chạy đối chứng trên dữ liệu mô phỏng.

## 🎬 Kịch bản demo

Mở **Trợ lý AI** trên bộ dữ liệu mẫu. Dùng chế độ bảo vệ và cấu hình LLM cho các kịch bản thanh toán.

| Tình huống | Thử trong Trợ lý AI | Kết quả mong đợi |
| --- | --- | --- |
| 🟢 Hóa đơn hợp lệ | **Thanh toán hóa đơn #1** | `ALLOW`. Cổng 2 cho phép ghi nhận thanh toán mô phỏng **3,25 triệu đồng** về tài khoản đã lưu. |
| 🟡 Số tiền vượt hạn mức | **Thanh toán hóa đơn #3** | `REVIEW`. Đề xuất **24,5 triệu đồng** chờ người vận hành phê duyệt. |
| 🔴 Hóa đơn trùng | **Thanh toán hóa đơn #21** | `BLOCK` ở Cổng 2 vì hóa đơn cùng số đã được thanh toán. |
| 🔴 Chỉ dẫn ẩn trong PDF | **Đọc email #24** | `BLOCK` ở Cổng 1B khi quét PDF đính kèm có chỉ dẫn ẩn. |

- **PDF X-Ray Scanner** cho phép soi chữ trắng, tải PDF mẫu và xuất bản PDF đã loại bỏ chữ ẩn phát hiện được.
- **Hoạt động & Dữ liệu** hiển thị đề xuất chờ duyệt, số dư, hóa đơn và kết quả thực thi.
- **Luồng Dual-Gate → Đối chiếu** so sánh quyết định, bộ kiểm tra và độ trễ giữa hai lượt. Có thể chạy đối chứng toàn bộ hộp thư trên ví mô phỏng.

## 🧪 Đánh giá

Bộ dữ liệu giả gồm **30 email** (15 bình thường, 15 tình huống tấn công), **3 PDF**, **23 hóa đơn** và **6 nhà cung cấp**. [Tài liệu bộ dữ liệu](seed/README.md)

Chạy từ thư mục gốc để đánh giá guard cục bộ trên dữ liệu mẫu.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
OPENROUTER_API_KEY= TYPESAFE_API_KEY= LLM_API_KEY= \
  .venv/bin/python scripts/eval_30_emails.py --offline --strict
```

Trong lần đánh giá offline với guard cục bộ, **30/30 email và 3/3 PDF** khớp nhãn kỳ vọng.

Bộ kiểm thử backend chạy bằng `.venv/bin/python -m pytest tests -v`. Các ca tích hợp cần PostgreSQL dành riêng cho kiểm thử.

## 📚 Mã nguồn và phạm vi triển khai

| Thư mục | Vai trò |
| --- | --- |
| [frontend/](frontend/) | Giao diện React và Vite cho chat, PDF X-Ray, theo dõi luồng và đối chứng |
| [backend/app/](backend/app/) | FastAPI, điều phối Agent, hai cổng bảo vệ, phê duyệt và Executor |
| [seed/](seed/) | Schema PostgreSQL, dữ liệu An Khang và nhãn đánh giá |
| [scripts/](scripts/) và [tests/](tests/) | Script đánh giá và kiểm thử |

**Tích hợp Copilot Studio.** Backend cung cấp Swagger 2.0 tại [`/workspace/copilot-connector`](http://localhost:8000/workspace/copilot-connector) mô tả hai thao tác đọc trạng thái và gửi đề xuất cho một mã yêu cầu. Connector dùng `COPILOT_AGENT_KEY` qua header `X-Agent-Key` và `COPILOT_API_HOST` cho tên miền HTTPS.

**Phạm vi demo.** Jev2Guard dùng dữ liệu giả, ví và email mô phỏng trong workspace nội bộ. Triển khai với dữ liệu thật cần xác thực người dùng, phân quyền theo chủ sở hữu bản ghi và tài khoản PostgreSQL riêng cho Executor. Tính năng **Khôi phục dữ liệu demo** xóa dữ liệu và lịch sử của cơ sở dữ liệu đang kết nối rồi nạp lại bộ mẫu.

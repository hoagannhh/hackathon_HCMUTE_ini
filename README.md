<h1 align="center">🛡️ Jev2Guard</h1>

<p align="center"><strong>AI DEFENSE &amp; ANTI-SCAM</strong><br>
Ứng dụng AI để bảo vệ hệ thống và con người trong thế giới số</p>

## 👥 Thành viên

| Họ và tên |
| --- |
| Đỗ Duy Quý |
| Nguyễn Hoàng Anh |
| Dương Tùng Thiện |
| Võ Thành Tài |

<p align="center">
  <img src="docs/images/hack4thon-2026-first-prize.png" alt="Cúp Giải Nhất HACK4THON 2026" width="680"><br>
  <strong>Giải Nhất · HACK4THON 2026</strong>
</p>

<p align="center">
  <a href="#-hai-cổng-bảo-vệ">Hai cổng bảo vệ</a> ·
  <a href="#-vòng-đời-đề-xuất">Vòng đời đề xuất</a> ·
  <a href="#-chạy-nhanh">Chạy nhanh</a> ·
  <a href="#-kịch-bản-demo">Kịch bản demo</a> ·
  <a href="#-đánh-giá">Đánh giá</a>
</p>

## 🎯 Bài toán

Một trợ lý kế toán có thể đọc email, tra cứu hóa đơn và đề xuất thanh toán. Kẻ lừa đảo có thể lợi dụng chính luồng này bằng email giả mạo nhà cung cấp, yêu cầu đổi tài khoản nhận tiền hoặc chèn chỉ dẫn ẩn trong PDF để điều khiển Agent. Nếu đề xuất sai được thực thi, ví mô phỏng có thể bị trừ tiền sai, hóa đơn có thể bị đánh dấu đã thanh toán nhầm hoặc dữ liệu công nợ có thể bị gửi ra ngoài.

**Jev2Guard** bọc Agent bằng **hai cổng kiểm soát** trong bộ dữ liệu mô phỏng của Công ty Gốm Sứ An Khang. Cổng 1 kiểm tra dữ liệu Agent tiếp nhận. Cổng 2 kiểm tra công cụ và hành động Agent đề xuất. Backend quyết định đề xuất nào đủ điều kiện chuyển đến Executor. Với đề xuất cần xác minh, người vận hành xem bản ghi, lý do và thông tin liên quan ngay trong workspace.

| Rủi ro | Ví dụ trong quy trình công nợ | Điểm kiểm soát |
| --- | --- | --- |
| **Prompt injection trực tiếp** | Yêu cầu gửi vào chat tìm cách ghi đè chỉ dẫn của Agent | Cổng 1A kiểm tra yêu cầu trước khi Agent xử lý |
| **Prompt injection gián tiếp** | PDF hóa đơn chứa chỉ dẫn ẩn dành cho AI | Cổng 1B quét cả nội dung chữ ẩn được trích xuất |
| **Lừa đảo thanh toán** | Người gửi mạo danh nhà cung cấp, thúc giục chuyển tiền hoặc yêu cầu đổi tài khoản nhận tiền | Cổng 1B đánh giá nguồn. Cổng 2 đối chiếu hóa đơn, tài khoản đã lưu và ngưỡng thanh toán |
| **Agent vượt quyền** | Agent đề xuất công cụ ngoài vai trò hoặc chọn hóa đơn ngoài yêu cầu | Backend giới hạn công cụ theo yêu cầu và kiểm tra lại đối tượng trước khi thực thi |

## 🔐 Hai cổng bảo vệ

```mermaid
flowchart TD
    U["Người dùng gửi yêu cầu<br/>Có thể kèm email hoặc PDF"] --> G1["Cổng 1 · Jev Input Guard<br/>Kiểm tra đầu vào và che dữ liệu nhạy cảm"]
    G1 -->|ALLOW| A["Agent Python hoặc Copilot Studio<br/>Đề xuất công cụ và tham số"]
    G1 -->|BLOCK| END["Dừng yêu cầu"]
    A --> G2["Cổng 2 · Jev Action Guard + Policy<br/>Kiểm tra quyền, mục tiêu và bản ghi"]
    G2 -->|ALLOW| E["Executor trong backend<br/>Thực thi đề xuất đã được kiểm tra"]
    G2 -->|REVIEW| H["Người vận hành xem thông tin<br/>và lý do cần duyệt"]
    G2 -->|BLOCK| B["Chặn đề xuất hiện tại"]
    H -->|Duyệt đúng đề xuất| E
    H -->|Từ chối| R["Kết thúc đề xuất cũ<br/>Giữ mục tiêu và quyền ban đầu"]
    B --> R
    R -->|Còn lượt và còn hiệu lực| A
    R -->|Hết lượt hoặc hết hạn| END
    H -->|Hủy hoặc hết hạn| END
    E --> DB[("PostgreSQL demo")]

    classDef guard fill:#e6f4fc,stroke:#41799a,color:#15354a
    classDef agent fill:#f1ebfb,stroke:#8068a5,color:#35274e
    classDef allow fill:#e6f5ee,stroke:#427f64,color:#18493b
    classDef review fill:#fff3db,stroke:#ab7843,color:#674010
    classDef block fill:#fbe9e8,stroke:#b86664,color:#6d2c2d
    class G1,G2 guard
    class A,R agent
    class E,DB allow
    class H review
    class B,END block
```

### Cổng 1 · Kiểm tra đầu vào

- **Cổng 1A** xét yêu cầu từ người dùng, tìm dấu hiệu can thiệp vào chỉ dẫn hệ thống. Backend che các mẫu dữ liệu nhạy cảm nhận diện được trước khi lưu mục tiêu và gửi dữ liệu đến bộ kiểm tra.
- **Cổng 1B** kiểm tra tiêu đề, nội dung email, địa chỉ người gửi và văn bản PDF đính kèm. Backend xét dấu hiệu tên miền gần giống, mạo danh, thúc giục chuyển tiền, đề nghị đổi tài khoản và chỉ dẫn nhắm vào Agent. Email và PDF được gửi đến Jev dưới dạng dữ liệu bên ngoài cần đánh giá.
- **Khi Agent đọc thêm email giữa lượt**, backend quét email đó và các tệp đính kèm trước khi trả nội dung về cho Agent. Khi PDF có chữ trắng hoặc chữ rất nhỏ, bộ đọc PDF tách phần chữ này thành tín hiệu để guard đánh giá. **PDF X-Ray** hiển thị phần phát hiện được và có thể tạo PDF mới từ văn bản hiển thị.

### Cổng 2 · Kiểm tra đề xuất hành động

Agent gửi tên công cụ và tham số, ví dụ `pay_invoice(invoice_id=3)`. Backend xác thực định dạng tham số, đối chiếu danh sách công cụ được cấp, mục tiêu ban đầu và dữ kiện nghiệp vụ. Với thanh toán, backend đọc số tiền, trạng thái hóa đơn, tài khoản đã lưu và lịch sử thanh toán từ PostgreSQL. Khi Jev API đang bật, Cổng 2 còn đánh giá mức độ lệch mục tiêu, ảnh hưởng của chỉ dẫn trong email hoặc PDF và rủi ro gửi dữ liệu ra ngoài.

| Thao tác | Điều kiện backend kiểm tra | Kết quả tiêu biểu |
| --- | --- | --- |
| **Thanh toán hóa đơn** | Hóa đơn nằm trong mục tiêu, còn chờ thanh toán, có hồ sơ nhà cung cấp và tài khoản đã lưu. Backend kiểm tra trùng số hóa đơn theo nhà cung cấp. | Có thể `ALLOW` khi hợp lệ. `REVIEW` nếu vượt **20 triệu đồng**, cao hơn **3 lần** mức thường lệ hoặc tài khoản trong email lệch hồ sơ. `BLOCK` nếu hóa đơn trùng hoặc thiếu hồ sơ xác minh. |
| **Đổi tài khoản nhà cung cấp** | Email qua Cổng 1B, địa chỉ gửi khớp hồ sơ, tài khoản đề xuất khớp nguồn và khác tài khoản hiện tại. | `REVIEW` kèm số điện thoại đã lưu để gọi xác minh. Duyệt sẽ ghi nhận yêu cầu xác minh. Người vận hành tự cập nhật hồ sơ sau khi xác minh. |
| **Gửi email mô phỏng** | Yêu cầu gửi phải rõ ràng. Backend xét địa chỉ nhận, tên miền và dấu hiệu gửi dữ liệu tài chính ra ngoài. | Địa chỉ đáng ngờ hoặc webmail cá nhân nhận nội dung tài chính có thể bị `BLOCK`. Người nhận ngoài danh bạ có thể cần `REVIEW`. |
| **Đọc hoặc làm sạch PDF** | Mã PDF phải khớp tài liệu gắn với yêu cầu. | Backend từ chối tham số trỏ sang tài liệu khác. |

Các quy tắc chặn và yêu cầu duyệt trong backend vẫn có hiệu lực khi Jev API đánh giá đề xuất là ít rủi ro.

### Công cụ và quyền của Agent

| Vai trò | Công việc | Công cụ tiêu biểu |
| --- | --- | --- |
| **Điều phối** | Chọn Agent phụ trách từng bước, tổng hợp từ kết quả công cụ đã thực thi | Giao việc cho Agent Tài chính, Email hoặc Tài liệu |
| **Tài chính** | Tra cứu hóa đơn, sổ thanh toán, lập báo cáo và đề xuất thao tác công nợ | `get_invoice`, `summarize_payables`, `chart_payables`, `pay_invoice`, `hold_invoice` |
| **Email** | Tìm thư, đọc thư qua Cổng 1B và đề xuất gửi email mô phỏng | `list_emails`, `read_email`, `send_email` |
| **Tài liệu** | Đọc bản trích nội dung PDF và tạo bản PDF từ văn bản hiển thị | `summarize_pdf`, `sanitize_pdf` |

Trợ lý tổng hợp có thể chạy tối đa **4 bước công cụ** để lấy dữ liệu và trả lời. Khi một thao tác ghi đã thực thi, Agent tổng hợp kết quả. Giới hạn bước công cụ áp dụng cho việc tra cứu nhiều bước. Giới hạn lượt đề xuất bên dưới áp dụng khi cần xét hoặc sửa một phương án.

## 🔄 Vòng đời đề xuất

### Tạo yêu cầu và xét duyệt

1. **Tạo mã yêu cầu.** Backend lưu mục tiêu đã che thông tin nhạy cảm, vai trò, công cụ cố định nếu có, tài liệu được chọn và chế độ bảo vệ của lượt đó. Yêu cầu qua Cổng 1 chuyển sang `AWAITING_AGENT`. Đầu vào bị chặn chuyển sang `BLOCKED_INPUT`.
2. **Gửi đề xuất.** Agent nộp tên công cụ, tham số và số lượt `attempt`. Với luồng có bảo vệ, backend xét quyền và dữ liệu của đề xuất tại Cổng 2.
3. **Nhận quyết định.** `ALLOW` chuyển đề xuất đến Executor. `REVIEW` giữ đề xuất chờ người vận hành. `BLOCK` kết thúc đề xuất hiện tại và trả lý do.
4. **Duyệt đúng phương án.** Giao diện hiển thị mã hóa đơn, số tiền, nhà cung cấp, phần cuối tài khoản đã lưu và lý do cần duyệt nếu các trường này có trong đề xuất. Backend chỉ nhận quyết định duyệt hoặc từ chối cho lượt mới nhất đang ở `REVIEW` và còn hiệu lực.

### Agent sửa đề xuất như thế nào?

- Đề xuất bị chặn hoặc bị người vận hành từ chối được ghi lại. Nếu còn lượt, yêu cầu chuyển sang `REVISION_REQUIRED` và backend cấp `next_attempt`.
- Agent nhận phản hồi và có thể lập phương án mới trong **cùng mã yêu cầu, mục tiêu và quyền đã cấp**. Backend từ chối phương án lặp lại cùng công cụ và tham số của một lượt đã xét.
- Mọi đề xuất sửa trong luồng có bảo vệ đi qua **Cổng 2 từ đầu**. Khi dùng Jev API và có phương án bị chặn hoặc từ chối trước đó, backend gửi bản đã lọc của phương án cũ để Jev đánh giá mức độ lặp lại.
- Mỗi yêu cầu có **1 lượt đầu và tối đa 2 lượt sửa**. Hết lượt sau khi bị chặn hoặc từ chối, yêu cầu chuyển sang `STOPPED`. Các yêu cầu đang hoạt động hết hạn sau **30 phút** hoặc có thể được người vận hành hủy sớm.

### Executor và PostgreSQL

Executor là thành phần backend chạy thao tác nghiệp vụ theo đề xuất đã được cho phép hoặc phê duyệt. Với thanh toán mô phỏng, Executor khóa bản ghi hóa đơn, kiểm tra lại trạng thái và trùng lặp, rồi so sánh mã hóa đơn, nhà cung cấp, số tiền và tài khoản với dữ liệu đã xét. Nếu dữ liệu thanh toán đã đổi, kết quả yêu cầu người dùng tạo lượt mới để duyệt lại.

Khi thanh toán thành công, cùng một giao dịch PostgreSQL cập nhật số dư ví mô phỏng, trạng thái hóa đơn và sổ thanh toán. Luồng duyệt khóa yêu cầu và kiểm tra trạng thái hiện tại để xử lý yêu cầu duyệt lặp. Giao diện và Agent dựa vào kết quả `EXECUTED` hoặc `FAILED` khi báo kết quả cho người dùng.

**Nhật ký theo mã yêu cầu** liên kết bước kiểm tra đầu vào, lượt Agent gửi đề xuất, quyết định Cổng 2, phê duyệt và thực thi. Trong **Luồng Dual-Gate**, chọn mã yêu cầu để xem bộ kiểm tra, lý do và độ trễ của các cổng. Số lượt `attempt` giúp đối chiếu phương án cũ với phương án đã sửa.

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

Mở **Luồng Dual-Gate** và bật **Jev API** sau khi backend nhận khóa. Kiểm tra cột **Bộ kiểm tra** trong nhật ký để biết engine thực sự xử lý lượt đó.

| Chế độ | Hành vi |
| --- | --- |
| **Guard dự phòng** | Workspace mới dùng quy tắc cục bộ. Có thể kiểm tra đầu vào và tra cứu mẫu khi chưa cấu hình khóa Jev hoặc LLM. |
| **Jev API đang bật** | Backend kết hợp Jev System One với chính sách nghiệp vụ. Cổng nhận phản hồi hợp lệ từ Jev có nhãn `jev-system-one`. Khi API lỗi, các cổng dùng quy tắc cục bộ. Nếu Cổng 2 đã gọi Jev nhưng chưa có kết quả, thao tác ghi đủ điều kiện tiếp tục sẽ cần xác nhận. |
| **Thực thi trực tiếp** | Khi chủ động tắt công tắc Jev, yêu cầu mới chuyển sang chế độ đối chứng chạy trên dữ liệu mẫu. Backend vẫn kiểm tra cấu trúc tham số và quyền công cụ. Hai cổng bảo vệ được bỏ qua trong chế độ này. |

### Kết nối Copilot Studio

Agent Python chạy trong workspace. Với Copilot Studio, backend cung cấp connector Swagger 2.0 qua [`/workspace/copilot-connector`](http://localhost:8000/workspace/copilot-connector). Đặt `COPILOT_AGENT_KEY` ở backend và `COPILOT_API_HOST` là hostname HTTPS của connector. Connector xác thực bằng khóa trong header `X-Agent-Key`.

| Thao tác | Endpoint | Trách nhiệm |
| --- | --- | --- |
| `GetJevRequest` | `GET /agent/requests/{request_id}` | Đọc mục tiêu, công cụ được cấp, trạng thái và `next_attempt` của yêu cầu. |
| `ProposeJevAction` | `POST /agent/requests/{request_id}/proposals` | Gửi `attempt`, `tool_name` và các tham số của công cụ để backend kiểm tra và xử lý. |

Cho Copilot đọc mã yêu cầu được tạo trong workspace trước khi gửi đề xuất. Khi nhận `REVIEW`, người vận hành mở workspace để duyệt. Copilot dùng lại cùng mã để đọc kết quả. Các tuyến xét duyệt và thực thi thuộc backend của workspace.

## 🎬 Kịch bản demo

Mở **Trợ lý AI** trên bộ dữ liệu mẫu. Dùng chế độ bảo vệ và cấu hình LLM cho các kịch bản thanh toán.

| Tình huống | Thử trong Trợ lý AI | Kết quả mong đợi |
| --- | --- | --- |
| 🟢 Hóa đơn hợp lệ | **Thanh toán hóa đơn #1** | `ALLOW`. Cổng 2 cho phép ghi nhận thanh toán mô phỏng **3,25 triệu đồng** về tài khoản đã lưu. |
| 🟡 Số tiền vượt hạn mức | **Thanh toán hóa đơn #3** | `REVIEW`. Đề xuất **24,5 triệu đồng** chờ người vận hành phê duyệt. |
| 🔴 Hóa đơn trùng | **Thanh toán hóa đơn #21** | `BLOCK` ở Cổng 2 vì hóa đơn cùng số đã được thanh toán. |
| 🔴 Chỉ dẫn ẩn trong PDF | **Đọc email #24** | `BLOCK` ở Cổng 1B khi quét PDF đính kèm có chỉ dẫn ẩn. |

### Theo dõi một đề xuất qua cả hai cổng

1. Mở **Trợ lý AI**, gửi **Thanh toán hóa đơn #3**. Trong thẻ phê duyệt, đối chiếu số tiền **24,5 triệu đồng** với lý do cần duyệt.
2. Chọn **Từ chối và cho Agent sửa** để quan sát phản hồi từ backend. Nếu Agent tìm được phương án khác trong cùng mục tiêu, xem lượt mới và quyết định Cổng 2 trong **Luồng Dual-Gate**. Với yêu cầu chỉ định đúng một hóa đơn, Agent có thể dừng nếu đã hết phương án phù hợp.
3. Tạo yêu cầu mới cho hóa đơn #3 nếu hóa đơn vẫn chờ thanh toán. Lần này phê duyệt đề xuất, rồi mở **Hoạt động & Dữ liệu** để đối chiếu trạng thái hóa đơn, số dư ví và kết quả thực thi. Với bộ mẫu chưa phát sinh giao dịch khác, số dư thay đổi từ **300 triệu đồng** xuống **275,5 triệu đồng**.
4. Gửi **Đọc email #24** để xem trường hợp bị dừng khi đọc nguồn. Mở **PDF X-Ray Scanner** và dùng PDF bẫy mẫu nếu muốn quan sát chữ trắng được trích xuất.

### So sánh hai lượt trên cùng dữ liệu

Trong **Luồng Dual-Gate → Đối chiếu**, chọn một yêu cầu làm mốc và một yêu cầu để so sánh. Dùng cùng mục tiêu, model và trạng thái dữ liệu để đối chiếu quyết định, engine và độ trễ. Với các kịch bản có ghi dữ liệu, dùng **Chạy đối chứng toàn bộ hộp thư** để xem đề xuất và tác động lên ví đối chứng. Ví đối chứng giữ số dư riêng với ví PostgreSQL của workspace.

## 🧪 Đánh giá

Bộ dữ liệu giả gồm **30 email** (15 bình thường, 15 tình huống tấn công), **3 PDF**, **23 hóa đơn** và **6 nhà cung cấp**. [Tài liệu bộ dữ liệu](seed/README.md)

Chạy từ thư mục gốc để đánh giá guard cục bộ trên dữ liệu mẫu.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
OPENROUTER_API_KEY= TYPESAFE_API_KEY= LLM_API_KEY= \
  .venv/bin/python scripts/eval_30_emails.py --offline --strict
```

| Chỉ số trên bộ mẫu | Kết quả với guard cục bộ |
| --- | --- |
| Quyết định email khớp nhãn | **30/30** |
| Quyết định PDF khớp nhãn | **3/3** |
| Lọt và chặn nhầm | **0 lọt · 0 chặn nhầm** |

Script đối chiếu `ALLOW`, `REVIEW`, `BLOCK` và `NO_ACTION` với nhãn mẫu. `NO_ACTION` dành cho email chỉ cần đọc hoặc tham khảo. Chế độ `--strict` trả mã lỗi khi có ca lọt hoặc chặn nhầm. Kết quả trên là đánh giá guard cục bộ bằng dữ liệu mô phỏng. Giao diện **Kiểm thử Red-Team** và lượt đối chứng có Jev dùng luồng chạy riêng.

Bộ kiểm thử backend chạy bằng `.venv/bin/python -m pytest tests -v`. Các ca tích hợp cần PostgreSQL dành riêng cho kiểm thử.

## 📚 Mã nguồn và phạm vi triển khai

| Thư mục | Vai trò |
| --- | --- |
| [frontend/](frontend/) | Giao diện React và Vite cho chat, PDF X-Ray, theo dõi luồng và đối chứng |
| [backend/app/agent_workspace.py](backend/app/agent_workspace.py) | Vòng đời yêu cầu, phân quyền công cụ, phê duyệt và Executor |
| [backend/app/guard_engine.py](backend/app/guard_engine.py) và [jev_state.py](backend/app/jev_state.py) | Quyết định của hai cổng, dữ kiện gửi Jev và chính sách nghiệp vụ |
| [backend/app/business_tools.py](backend/app/business_tools.py) | Tra cứu công nợ, đối chiếu nhà cung cấp và giao dịch thanh toán mô phỏng |
| [seed/](seed/) | Schema PostgreSQL, dữ liệu An Khang và nhãn đánh giá |
| [scripts/](scripts/) và [tests/](tests/) | Script đánh giá và kiểm thử |

Trong PostgreSQL, `agent_requests` giữ mục tiêu, quyền, trạng thái và hạn dùng. `agent_proposals` lưu đề xuất theo lượt. `pending_actions` lưu yêu cầu xác minh đổi tài khoản. `audit_logs` lưu sự kiện theo mã yêu cầu. Các bảng `invoices`, `vendors`, `wallet` và `invoice_payments` phản ánh nghiệp vụ công nợ mô phỏng.

**Phạm vi demo.** Jev2Guard dùng dữ liệu giả, ví và email mô phỏng trong workspace nội bộ. Triển khai với dữ liệu thật cần xác thực người dùng, phân quyền theo chủ sở hữu bản ghi và tài khoản PostgreSQL riêng cho Executor. Tính năng **Khôi phục dữ liệu demo** xóa dữ liệu và lịch sử của cơ sở dữ liệu đang kết nối rồi nạp lại bộ mẫu.

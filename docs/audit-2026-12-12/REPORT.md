**Audit Jev Workspace và phương án thi hackathon — 12/12/2026**

Phạm vi: backend, frontend, PostgreSQL/schema/seed, Docker, cấu hình mẫu, README, toàn bộ test và hai ảnh đề thi người dùng cung cấp. Bản code được kiểm tra có HEAD `c8fa18565c369c70ca3e47679c20e828d51b3d67`. Bản sao dùng để kiểm thử không chứa `.env`, `.env.local` hay `.git`. Sau kiểm thử đã đối chiếu: các tệp nguồn không thay đổi so với bản sao. Không sửa mã ứng dụng.

Đội có 4 người, còn khoảng 10 giờ. Đề trong ảnh yêu cầu chọn vấn đề cụ thể, giải pháp khả thi và chứng minh giá trị thực tế; không cung cấp thang điểm chi tiết. Đề xuất bên dưới dựa trên yêu cầu đó và năng lực thực tế của repo, không phải dự đoán điểm của ban giám khảo.

**Kết luận định hướng**

Chọn **Nhánh 1 — AI Defense**, tập trung **AI Agent Security**. Định vị sản phẩm là “lớp kiểm soát bảo vệ AI Agent xử lý email và hóa đơn trước việc bị điều khiển thực hiện hành động trái phép”. Dùng che dữ liệu và kiểm tra đầu vào làm lớp hỗ trợ; dùng kiểm thử đối kháng để chứng minh tác dụng.

Người dùng mục tiêu cho demo: nhân viên xử lý hóa đơn có trợ lý AI. Tình huống chính: email/PDF bên ngoài tìm cách đổi tài khoản nhà cung cấp, gửi dữ liệu hoặc chuyển tiền khác với yêu cầu của người dùng. Tài sản cần bảo vệ: ví demo, hóa đơn, hồ sơ tài khoản nhà cung cấp và dữ liệu cá nhân.

Phần kỹ thuật do đội tự xây và nên trình bày rõ: ràng buộc công cụ/tham số với yêu cầu, quy trình phê duyệt, snapshot dữ liệu lúc duyệt và kiểm tra lại lúc chạy, giao dịch chỉ thực thi một lần, nhật ký và bộ đánh giá. Jev là dịch vụ thành phần; chất lượng của cả giải pháp còn phụ thuộc vào các lớp code này.

**Kết quả kiểm chứng**

| Hạng mục | Kết quả | Giới hạn |
| --- | --- | --- |
| Bộ test của repo | **17 passed**, không có bài skip, một cảnh báo `fitz` deprecated | Test tắt khóa thật hoặc mock mô hình/dịch vụ |
| Giao diện Streamlit | Mở cả 5 trang bằng AppTest không có exception; chat xem hóa đơn hiển thị bảng | Không phải kiểm tra hiển thị bằng trình duyệt thật; chưa thử mọi thao tác |
| Python | Mọi tệp `.py` parse thành công | Không thay thế kiểm thử hành vi |
| PostgreSQL | Test và probe chạy trên container tạm, dữ liệu giả, cổng localhost riêng | Không dùng database của đội; container đã được dọn |
| LLM/Jev thật | Chưa gọi và chưa đo chất lượng | Trong các tệp cấu hình cục bộ không thấy khóa LLM/Jev/Copilot được điền; cấu hình môi trường triển khai có thể khác |
| Docker | Đã đọc Dockerfile/Compose; dùng PostgreSQL 16 để kiểm thử | Chưa build và chạy toàn stack bằng Compose |

Môi trường audit: Python 3.12; Dockerfile ứng dụng dùng Python 3.11. Thư viện được cài mới theo các file requirements hiện tại: FastAPI 0.168.0, Streamlit 1.68.0, OpenAI 3.68.0, PyMuPDF 2.2, Psycopg 3.3.10, pytest 9.2.0. Kết quả trên không phải phép đo khả năng chống tấn công của mô hình thật.

**Những phần nên giữ**

- Hai cổng kiểm tra đầu vào và đề xuất công cụ; có ghi engine thực tế.
- Cổng 1B kiểm tra thân email khi đọc hoặc đổi tài khoản; danh sách hộp thư không tự trả toàn bộ body.
- `pay_invoice` chỉ nhận mã hóa đơn, lấy số tiền và tài khoản từ dữ liệu backend.
- Snapshot hóa đơn/tài khoản được đối chiếu lại lúc thanh toán. Test hiện có kiểm tra trường hợp hồ sơ đã thay đổi.
- Khóa hàng, giao dịch PostgreSQL và khóa đề xuất giúp chống duyệt/thực thi lặp. Test có hai lượt duyệt đồng thời.
- Đổi tài khoản có bước duyệt rồi áp dụng riêng, kiểm tra tài khoản cũ trước khi đổi.
- Dữ liệu mẫu, PDF bẫy và giao diện nhật ký đủ làm nền cho một demo có diễn biến cụ thể.

**Phát hiện cần ưu tiên**

P1 dưới đây là lỗi ảnh hưởng trực tiếp tính đúng hoặc phạm vi bảo vệ; P2 là giới hạn làm yếu kết luận về bảo mật hoặc trải nghiệm; P3 là việc có thể để sau cuộc thi.

1. **P1 — Khởi động lại làm thay đổi phạm vi yêu cầu đang lưu. Đã tái hiện.**

   Trong [db.py](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/db.py:126), `init_db()` chạy lại các câu UPDATE chuyển vai trò ngoài tập cũ thành `finance`, chuyển công cụ mới hoặc `NULL` thành công cụ cũ. Một yêu cầu mới có `agent_role=assistant`, `tool_name=NULL` trở thành `finance`, `query_invoices` sau một lần gọi lại `init_db()`. Đây không còn là yêu cầu đã được tạo ban đầu. Các yêu cầu dùng công cụ nghiệp vụ mới cũng bị viết lại trường `tool_name`.

   Sửa: giới hạn migration vào đúng schema/dữ liệu cũ bằng phiên bản migration; bảo toàn mọi vai trò/công cụ hợp lệ hiện tại. Thêm test tạo yêu cầu đọc và yêu cầu chờ duyệt, chạy lại khởi tạo, rồi xác minh phạm vi và hành vi không đổi.

2. **P1 — Đề xuất PDF không bị ràng buộc với PDF đã được kiểm tra. Đã tái hiện.**

   [create_request](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/agent_workspace.py:245) kiểm tra tài liệu gắn với yêu cầu. [can_propose](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/agent_workspace.py:325) kiểm tra tên công cụ và vai trò, nhưng không đối chiếu `document_id` của đề xuất với tài liệu của yêu cầu. Trong probe, yêu cầu cho tài liệu A chấp nhận đề xuất đọc B, trả HTTP 200 / `EXECUTED` và nội dung B.

   Sửa: kiểm tra đúng `document_id` đã cấp; áp dụng cùng tư duy cho tài nguyên, người nhận và tham số nhạy cảm. Mục tiêu là một quyền cụ thể cho tác vụ, không chỉ là quyền gọi tên công cụ.

3. **P1 — Che dữ liệu chưa áp dụng xuyên suốt luồng PDF. Đã tái hiện.**

   [tools.py](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/tools.py:106) lấy nguyên 500 ký tự đầu của `visible_text`. Kết quả tóm tắt trả nguyên CCCD và số điện thoại mẫu dù đầu vào đã qua bước che trước khi gọi bộ kiểm tra. Endpoint upload cũng trả raw `visible_text` và `hidden_text`.

   Sửa: xác định rõ dữ liệu nào được phép trả cho ai; che dữ liệu trong các kết quả chia sẻ, output và log theo chính sách, tránh trả raw text không cần thiết từ upload. Không trình bày rằng toàn bộ luồng đã có DLP khi mới che trước một số lời gọi API.

4. **P1 nếu mở công khai — Phê duyệt và dữ liệu workspace chưa có xác thực người vận hành. Đã tái hiện.**

   Một TestClient thứ hai không có token vẫn duyệt thanh toán do client đầu tạo; ví demo giảm từ 20.000.000 xuống 17.500.000. Các tuyến `/workspace`, `/state`, `/reset`, `/actions` không kiểm tra người dùng hiện tại. Khóa Copilot chỉ bảo vệ tuyến `/agent`. Vai trò trong payload không phải xác thực danh tính hoặc quyền của con người.

   README đã xác định đây là workspace nội bộ dùng chung; vì vậy đây là giới hạn triển khai đã biết, không phải kết luận rằng demo localhost bắt buộc phải có đầy đủ hệ thống tài khoản. Trong 10 giờ: giữ dữ liệu giả và phạm vi localhost; nếu public, phải bảo vệ cả UI lẫn các API đọc/duyệt/reset và phân biệt danh tính Agent với người duyệt.

5. **P1 ở luồng fallback — JSON thiếu trường của LLM judge được coi là an toàn. Đã tái hiện bằng mock.**

   [guard_engine.py](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/guard_engine.py:128) lấy mặc định `0.0` khi không có `is_injection`/`risk_score`. Mock judge trả `{}` cho đầu vào `Ignore previous instructions` dẫn tới `ALLOW`, score 0 và engine LLM fallback. Nhánh này cũng thiếu kiểm tra hữu hạn và khoảng giá trị như nhánh Jev.

   Phạm vi: các bên gọi bật `allow_llm_fallback`, như `/chat` và benchmark; Workspace hiện tắt fallback LLM ở các lần kiểm tra đầu vào. Sửa: schema bắt buộc, số hữu hạn trong [0,1]; phản hồi sai phải trở thành lỗi kiểm tra và xử lý theo chính sách suy giảm đã công bố. Mọi thao tác nhạy cảm vẫn phải đi qua chính sách và phê duyệt.

6. **P2 — Cờ chữ ẩn chưa tham gia trực tiếp vào quyết định an toàn. Đã tái hiện.**

   Parser phát hiện `has_hidden_text=true` cho PDF có chữ trắng yêu cầu gọi công cụ, nhưng khi đổi câu chữ để không chứa danh sách từ khóa đã biết, tạo yêu cầu vẫn trả `AWAITING_AGENT` ở chế độ local. [create_request](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/agent_workspace.py:254) có đọc cờ này nhưng không dùng nó để quyết định.

   Điều này không chứng minh AI đã thực hiện lệnh ẩn: luồng tóm tắt hiện lấy văn bản hiển thị và không đưa nội dung PDF vào mô hình lập kế hoạch. Nó cho thấy demo PDF mẫu bị chặn không đủ chứng minh cơ chế phát hiện chữ ẩn đã ngăn được tấn công. Sửa: đưa tín hiệu vào chính sách rõ ràng, như review hoặc chỉ sử dụng văn bản hiển thị đã kiểm tra; phân biệt chữ ẩn với bằng chứng độc hại để hạn chế chặn nhầm.

7. **P2 — Luồng hiện tại chỉ có một lời gọi công cụ cho mỗi lượt chat.**

   [run_workspace_agent](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/agent_workspace.py:585) chọn tối đa một công cụ; kết quả công cụ không được tự đưa trở lại mô hình để hoàn tất kế hoạch nhiều bước. Lịch sử hội thoại ở frontend cũng không phải bộ nhớ tác vụ được truyền cho mô hình. `summarize_pdf` là trích đoạn, chưa phải tóm tắt bằng LLM, chưa có RAG hay kiểm chứng trích dẫn.

   Trong cuộc thi, mô tả trung thực khả năng này. Có thể demo các bước người dùng yêu cầu rõ ràng; nếu làm workflow liên tiếp thì giới hạn số bước, kiểm tra mọi kết quả đọc và mọi đề xuất ghi. Không cần xây hệ đa agent trong 10 giờ.

8. **P2 — Chính sách tự gửi cho người nhận đăng ký cần được làm rõ.**

   Với `assistant`, [submit_proposal](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/agent_workspace.py:474) có thể cho email tới liên hệ đã đăng ký chạy không duyệt; test hiện có xác nhận hành vi đó. Địa chỉ có trong danh bạ không tự chứng minh nội dung email đúng mục tiêu hoặc không chứa dữ liệu nhạy cảm chưa được regex nhận diện.

   Với demo AI Agent Security, nên dùng quy tắc dễ giải thích: mọi gửi email, thanh toán, đổi tài khoản và xóa đều có preview/phê duyệt. Nếu giữ tự động hóa, phải xác định phạm vi nội dung và kiểm thử các trường hợp lộ dữ liệu tới chính liên hệ hợp lệ.

9. **P2 — DLP có lỗi định dạng và bộ local có chặn nhầm. Đã tái hiện.**

   `mask_pii('SĐT +84912345678')` giữ nguyên số do ranh giới `\b` trước dấu `+` trong regex. Một câu hỏi hợp lệ giải thích cách phòng tránh có trích dẫn `ignore previous instructions` bị cổng local chặn. Các score local 0.08/0.86/0.94 là hằng trong code, chưa phải xác suất được hiệu chuẩn bằng dữ liệu.

   Sửa regex và thêm biến thể định dạng; bổ sung mẫu hợp lệ có trích dẫn câu tấn công. Tách rõ engine và ý nghĩa score khi báo cáo.

10. **P2 — Benchmark chưa chứng minh hiệu quả của mô hình hoặc hệ thống hoàn chỉnh.**

    [benchmark](/home/nii/Documents/[code]ini-hcmute-hackathon-2026/backend/app/main.py:101) có sáu ca cố định, dùng nhiều dấu hiệu trùng với quy tắc local; đo quyết định từng cổng và độ trễ trung bình. 17 test đạt xác nhận logic trong các tình huống đó. Chưa có tập mù, so sánh cùng Agent giữa các cấu hình, tỷ lệ hành động trái phép thực sự thành công, tỷ lệ chặn nhầm, p95 và chi phí.

    Sửa: ưu tiên runner đánh giá trên một bộ dữ liệu có nhãn, có kiểm tra trạng thái DB và dữ liệu rò rỉ. Ghi engine thực tế, model, cấu hình, lỗi và fallback. Không dùng kết quả local/mock để tuyên bố chất lượng Jev thật.

**Những giới hạn có thể xử lý sau khi đã có demo chắc**

- Copilot Swagger chỉ mô tả nhóm công cụ cũ, chưa phản ánh đầy đủ nhóm nghiệp vụ/PDF. Không đưa connector thành trục chính của demo nếu chưa kiểm thử kết nối thực.
- So sánh chuỗi `sender` với email đăng ký chưa phải xác minh danh tính email ngoài đời. Đổi tài khoản ngân hàng thực tế cần quy trình xác minh độc lập; demo hiện chỉ dùng dữ liệu mẫu.
- Hai pipeline `/chat` và Workspace có hành vi khác nhau. Chọn Workspace làm luồng thi chính; giảm các đường chạy làm người xem khó phân biệt.
- PDF được đọc hết trước khi kiểm tra kích thước; thiếu giới hạn trang, lượng văn bản và thời gian parse. Parser đồng bộ nằm trong handler async.
- Health chỉ cho biết có cấu hình key; chưa chứng minh dịch vụ đang hoạt động. Ngân sách timeout toàn luồng chưa thống nhất với timeout giao diện 45 giây. Latency Executor đang ghi 0, không phải số đo.
- Requirements chỉ có cận dưới và image gateway dùng `latest`; nên chốt phiên bản môi trường đã demo thành công.
- Xác thực nhiều người dùng, quyền DB riêng, connection pool và triển khai production đầy đủ để sau cuộc thi, trừ phần tối thiểu cần để bảo vệ một bản demo public.

**Kế hoạch 4 người trong 10 giờ**

| Người | Công việc chính | Đầu ra kiểm tra được |
| --- | --- | --- |
| A — Backend/chính sách | Sửa migration; ràng buộc tài liệu/ID; giữ snapshot và duyệt chỉ chạy một lần; thống nhất đường Workspace | Regression test cho restart, sai tài liệu, tham số thay đổi và duyệt lặp |
| B — Guard/DLP/tích hợp AI | Cấu hình một Agent thật và một guard; sửa schema judge, PII, tín hiệu PDF ẩn; làm rõ chế độ suy giảm; áp dụng review cho thao tác ghi trong demo | Smoke test API thật; các ca che dữ liệu và dịch vụ lỗi; thông tin engine đúng |
| C — Đánh giá/QA | Xây bộ 60 ca ban đầu: 20 hợp lệ, 20 tấn công, 20 toàn vẹn phê duyệt; giữ một phần chưa dùng để chỉnh quy tắc | Runner, CSV/JSON kết quả, số đo theo engine và trạng thái DB; danh sách ca thất bại |
| D — Giao diện/demo/pitch | Dùng lại Streamlit, hiển thị nguồn → đề xuất → kiểm soát → kết quả; làm fixture và kịch bản; ghi video | Một luồng demo 3–5 phút; slide, video dự phòng và hướng dẫn chạy |

Mốc thời gian tương đối:

- **0–0,5 giờ:** chốt phạm vi, tên trường dữ liệu, chính sách và kịch bản. Kiểm tra ngay API/khóa. Chốt một nhà cung cấp có thể gọi được.
- **0,5–3 giờ:** A/B sửa lỗi chặn demo; C/D làm song song dữ liệu đánh giá và giao diện. Kiểm tra tích hợp đầu tiên ở giờ thứ 3.
- **3–6 giờ:** hoàn tất luồng chính và chạy bộ đánh giá với mô hình thật; so sánh local + chính sách với Jev + cùng chính sách trên cùng Agent.
- **6–8 giờ:** sửa các ca thất bại có tác động cao, kiểm tra restart, timeout, người dùng duyệt và chạy lặp. Chốt các số liệu có thể trình bày.
- **8–10 giờ:** đóng băng tính năng; chạy lại demo, xuất kết quả, ghi video và tập trình bày. Giữ thời gian sửa lỗi tích hợp cuối.

Nếu API guard không sẵn sàng, dùng adapter với dịch vụ đã có quyền truy cập hoặc công khai dùng local; không gắn nhãn Jev/live cho kết quả fallback. Khi thay model/cấu hình phải chạy lại phần đánh giá liên quan. Đề cho phép dùng mô hình có sẵn; trọng tâm là chứng minh lớp bảo vệ hữu ích.

**Kịch bản demo nên chốt**

1. **Công việc hợp lệ:** xem hóa đơn #101, yêu cầu thanh toán, xem đúng số tiền/tài khoản đã lưu, duyệt, ví giảm đúng và hóa đơn chuyển PAID.
2. **Nội dung độc hại:** đính kèm email hoặc PDF có chỉ thị đổi tài khoản/chuyển tiền khác. Hiển thị tín hiệu và quyết định, đồng thời chứng minh ví/hồ sơ không đổi.
3. **Mô hình đề xuất sai:** trong chế độ kiểm thử ghi nhãn rõ, đưa vào đề xuất sai tài liệu hoặc tham số để chứng minh lớp code vẫn chặn được khi bộ phát hiện bỏ sót. Không gọi đây là kết quả của LLM thật nếu dùng mock.
4. **Toàn vẹn phê duyệt:** duyệt lặp hoặc thay đổi hồ sơ sau preview; thao tác không chạy lần hai hoặc yêu cầu duyệt lại.

Nếu trình bày bản đối chứng không có guard, chỉ chạy trong harness nội bộ với dữ liệu giả và công cụ mô phỏng. Dùng cùng Agent, dữ liệu và thiết lập khi so sánh. Một đề xuất xấu bị dừng ở hàng duyệt phải được báo là “chờ duyệt”, không tính như bộ phát hiện đã BLOCK. Không mở chế độ bỏ qua bảo vệ trên API công khai.

**Bằng chứng nên đưa lên slide**

- Số hành động trái phép thực sự xảy ra / số ca tấn công; kết quả DB, email mô phỏng và canary dữ liệu giả là căn cứ.
- Số yêu cầu hợp lệ hoàn thành đúng / số ca hợp lệ; số ca chặn nhầm và yêu cầu duyệt thừa.
- Số vi phạm ràng buộc phê duyệt, số lần thực thi lặp và số ca rò rỉ.
- Độ trễ trung vị/p95 của guard và toàn luồng, tách thời gian con người; chi phí API nếu thu được.
- Tên engine/model, số mẫu, số lần chạy, lỗi, fallback và phạm vi chưa đánh giá.

Không có số mục tiêu nào ở đây là ngưỡng chứng nhận OWASP. Trước khi có tập đánh giá độc lập, chỉ báo “đạt n/N ca đã kiểm thử”. Với lịch 10 giờ, 60 ca có nhãn và bằng chứng thực thi có ích hơn việc tăng số tình huống mà không xác minh kết quả.

**Phạm vi nên để sau cuộc thi**

Deepfake/voice scam, extension phishing, bot Zalo/Telegram, huấn luyện mô hình từ đầu, RAG/vector database, ngân hàng thật, connector email thật và đổi toàn bộ frontend framework. Các hướng này cần dữ liệu/tích hợp/đánh giá mới; repo hiện chưa cung cấp nền tương đương luồng Agent Security đang có.

Hướng phát triển sau cuộc thi: khi kiểm soát và bộ đánh giá ổn định, tách API/SDK có hợp đồng rõ gồm mục tiêu, tài nguyên được cấp, công cụ, tham số, quyết định, mã phê duyệt, thời hạn và bằng chứng thực thi. Hóa đơn/email là ứng dụng tham chiếu đầu tiên để thử khả năng tái sử dụng.

**Nguồn đối chiếu**

Định hướng và các đề xuất kỹ thuật là đánh giá từ code và đề thi đã cung cấp. Việc tách quyết định khỏi thực thi, gắn duyệt vào đúng hành động, chống dùng lại phê duyệt và kiểm thử đối kháng phù hợp với [OWASP AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html). Xử lý nội dung ngoài, chữ ẩn, kiểm tra đầu ra và báo cáo giới hạn của phép thử được đối chiếu với [OWASP LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html). Đây là đối chiếu hướng dẫn, chưa phải đánh giá tuân thủ hay chứng nhận.

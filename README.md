# AgentGuard — Dual-Gate AI Agent Security (Hackathon HCMUTE 2026)

Lớp khiên phòng thủ **2 cổng (Dual-Gate)** bảo vệ AI Agent cá nhân khỏi **Prompt Injection (trực tiếp & gián tiếp)**, **rò rỉ dữ liệu cá nhân (PII)** và **thao tác nguy hiểm ngoài ý muốn**.

## Kiến trúc
- **Cổng 1 (`Jev Input Guard`)**: Quét Prompt Injection & che PII trước khi đẩy dữ liệu lên LLM.
- **AI Agent System (`System 2`)**: Suy luận & đề xuất `tool_call` (OpenAI-compatible: Gemini / Groq / FreeLLMAPI).
- **Cổng 2 (`Jev Action Guard + Action Policy`)**: Đối chiếu mục tiêu gốc của người dùng với thao tác AI sắp gọi → `Allow (<0.45)` / `Human-in-the-Loop (0.45–0.85)` / `Auto-Block (≥0.85)`.
- **Database**: **PostgreSQL 16** (chạy sẵn qua Docker Compose hoặc nối trực tiếp **Supabase PostgreSQL** qua `DATABASE_URL`).

## Chạy nhanh bằng Docker Compose *(Khuyên dùng)*

```powershell
Copy-Item .env.example .env
docker compose up --build
```
- Dashboard Demo: http://localhost:8501
- Swagger API Docs: http://localhost:8000/docs
- PostgreSQL: `localhost:5432` (`agentguard` / `agentguard`)

## Chạy Local (Dev nhanh)

```powershell
# 1. Tạo .env và bật riêng PostgreSQL bằng Docker (hoặc điền DATABASE_URL của Supabase vào .env)
Copy-Item .env.example .env
docker compose up -d postgres

# 2. Cài thư viện
pip install -r backend/requirements.txt -r frontend/requirements.txt

# 3. Terminal 1: Chạy Backend FastAPI
uvicorn app.main:app --app-dir backend --reload --port 8000

# 4. Terminal 2: Chạy Frontend Streamlit
streamlit run frontend/app.py
```

## Chạy Test

```powershell
pytest tests/ -v
```

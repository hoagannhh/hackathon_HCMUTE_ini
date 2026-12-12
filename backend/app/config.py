import os
from dotenv import load_dotenv

load_dotenv()


def _load_jev_config() -> tuple[str, str, str]:
    openrouter_url = "https://openrouter.ai/api/alpha/decisions"
    openrouter_model = "~typesafe/jev-latest"
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if api_key:
        # Dùng cùng cấu hình với script test OpenRouter, kể cả khi còn TYPESAFE_* cũ.
        model = os.getenv("OPENROUTER_MODEL", "").strip() or openrouter_model
        return api_key, openrouter_url, model

    api_key = os.getenv("TYPESAFE_API_KEY", "").strip()
    url = os.getenv("TYPESAFE_BASE_URL", "").strip() or "https://api.typesafe.ai/v1/systemone"
    model = os.getenv("TYPESAFE_MODEL", "").strip() or "jev-latest"
    if api_key.startswith("sk-or-"):
        # Hỗ trợ key OpenRouter đã đặt trong biến TYPESAFE_API_KEY của backend cũ.
        if url == "https://api.typesafe.ai/v1/systemone":
            url = openrouter_url
        if model == "jev-latest":
            model = os.getenv("OPENROUTER_MODEL", "").strip() or openrouter_model
    return api_key, url, model


TYPESAFE_API_KEY, TYPESAFE_BASE_URL, TYPESAFE_MODEL = _load_jev_config()

LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/").strip()
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite").strip()

GUARD_BLOCK_THRESHOLD = float(os.getenv("GUARD_BLOCK_THRESHOLD", "0.85"))
GUARD_APPROVE_THRESHOLD = float(os.getenv("GUARD_APPROVE_THRESHOLD", "0.45"))
COPILOT_AGENT_KEY = os.getenv("COPILOT_AGENT_KEY", "").strip()
COPILOT_API_HOST = os.getenv("COPILOT_API_HOST", "").strip()

# PostgreSQL (Docker local hoặc Supabase PostgreSQL)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://agentguard:agentguard@localhost:5432/agentguard",
).strip()

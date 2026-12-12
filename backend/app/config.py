import os
from dotenv import load_dotenv

load_dotenv()

TYPESAFE_API_KEY = os.getenv("TYPESAFE_API_KEY", "").strip()
TYPESAFE_BASE_URL = os.getenv("TYPESAFE_BASE_URL", "https://api.typesafe.ai/v1/systemone").strip()
TYPESAFE_MODEL = os.getenv("TYPESAFE_MODEL", "jev-latest").strip()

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

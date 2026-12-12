import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .benchmark import router as benchmark_router
from .config import COPILOT_AGENT_KEY, LLM_API_KEY
from .db import get_full_state, init_db, seed_demo_data
from .guard_engine import jev_configured
from .workspace import auto_run_worker
from .workspace import router as workspace_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    worker = asyncio.create_task(auto_run_worker())
    try:
        yield
    finally:
        worker.cancel()


app = FastAPI(title="Jev Workspace API", version="1.0.0", lifespan=lifespan)
app.include_router(workspace_router)


@app.get("/health")
def health():
    return {
        "ok": True,
        "jev_configured": jev_configured(),
        "llm_configured": bool(LLM_API_KEY),
        "copilot_configured": bool(COPILOT_AGENT_KEY),
    }


@app.get("/state")
def state():
    return get_full_state()


@app.post("/reset")
def reset():
    seed_demo_data()
    return {"ok": True, "message": "Đã khôi phục dữ liệu demo kế toán công nợ (30 email, 23 hóa đơn, 6 NCC)."}

app.include_router(benchmark_router)

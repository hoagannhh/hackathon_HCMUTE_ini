from fastapi import APIRouter, HTTPException

from ..db import get_conn, get_jev_enabled, set_jev_enabled
from ..guard_engine import jev_configured
from .schemas import JevMode

router = APIRouter()


@router.get("/workspace/jev")
def workspace_jev_status():
    configured = jev_configured()
    with get_conn() as conn:
        return {"configured": configured, "enabled": configured and get_jev_enabled(conn)}


@router.post("/workspace/jev")
def update_workspace_jev(payload: JevMode):
    configured = jev_configured()
    if payload.enabled and not configured:
        raise HTTPException(409, "Cần cấu hình OPENROUTER_API_KEY hoặc TYPESAFE_API_KEY trong backend trước khi bật Jev API.")
    with get_conn() as conn:
        set_jev_enabled(conn, payload.enabled)
    return {"configured": configured, "enabled": payload.enabled}

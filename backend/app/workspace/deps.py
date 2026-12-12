from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ..config import COPILOT_AGENT_KEY
from .constants import AGENT_KEY_HEADER


def require_agent_key(key: Annotated[str | None, Depends(AGENT_KEY_HEADER)]) -> None:
    if not COPILOT_AGENT_KEY:
        raise HTTPException(503, "Chưa cấu hình khóa kết nối Copilot Studio.")
    if key is None or not compare_digest(key.encode(), COPILOT_AGENT_KEY.encode()):
        raise HTTPException(401, "Khóa kết nối agent không hợp lệ.")


agent_router = APIRouter(prefix="/agent", dependencies=[Depends(require_agent_key)])

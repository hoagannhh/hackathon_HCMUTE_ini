from fastapi import APIRouter

from . import (
    connector_api,
    documents_api,
    inbox_api,
    proposals,
    requests_api,
    review,
    runner,
    settings_api,
)
from .deps import agent_router
from .inbox_api import auto_run_worker

__all__ = ["router", "auto_run_worker"]

router = APIRouter()
router.include_router(settings_api.router)
router.include_router(documents_api.router)
router.include_router(inbox_api.router)
router.include_router(requests_api.router)
router.include_router(review.router)
router.include_router(runner.router)
router.include_router(connector_api.router)
agent_router.include_router(proposals.router)
router.include_router(agent_router)

from fastapi import APIRouter

from .workspace import (
    connector_api,
    documents_api,
    inbox_api,
    requests_api,
    review,
    runner,
    settings_api,
)
from .workspace import proposals as proposals
from .workspace.deps import agent_router
from .workspace.inbox_api import auto_run_worker as auto_run_worker

router = APIRouter()
router.include_router(settings_api.router)
router.include_router(documents_api.router)
router.include_router(inbox_api.router)
router.include_router(requests_api.router)
router.include_router(review.router)
router.include_router(runner.router)
router.include_router(connector_api.router)
router.include_router(agent_router)

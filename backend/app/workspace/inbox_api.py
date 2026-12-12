import asyncio
from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..business_tools import read_business_tool
from ..db import DbConnection, get_auto_run, get_conn, now_iso, set_auto_run
from ..inbox import (
    EmailNotFound,
    EmailStateError,
    decide_quarantine,
    list_quarantined,
    screen_pending_emails,
)
from ..policies import mask_pii
from .constants import logger
from .requests_api import create_request_impl
from .runner import run_agent_steps
from .schemas import AutoRunMode, CreateRequest

router = APIRouter()


def read_security_lessons(conn: DbConnection, limit: int = 6) -> list[dict[str, Any]]:
    """Rút trích bài học an ninh an toàn (đã che PII) từ các quyết định BLOCK / REJECTED trong DB."""
    rows = conn.execute(
        """
        SELECT a.gate, a.decision, a.detail, a.created_at, p.tool_name, p.tool_args
        FROM audit_logs a
        LEFT JOIN agent_proposals p
            ON p.request_id = a.request_id AND p.attempt = a.attempt
        WHERE a.decision IN ('BLOCK', 'REJECTED')
        ORDER BY a.id DESC
        LIMIT %s
        """,
        (limit,),
    ).fetchall()
    lessons: list[dict[str, Any]] = []
    for row in rows:
        args = row.get("tool_args") or {}
        safe_args = {
            k: mask_pii(str(v))[0] if isinstance(v, str) else v
            for k, v in args.items()
        } if isinstance(args, dict) else {}
        lessons.append(
            {
                "gate": row["gate"],
                "decision": row["decision"],
                "tool": row["tool_name"],
                "args": safe_args,
                "lesson": mask_pii(row["detail"])[0],
                "created_at": row["created_at"],
            }
        )
    return lessons


@router.get("/workspace/lessons")
def list_security_lessons():
    with get_conn() as conn:
        return read_security_lessons(conn, limit=10)


@router.get("/workspace/inbox-index")
def inbox_index():
    with get_conn() as conn:
        result = read_business_tool(conn, "list_emails", {})
    return [
        {"id": row["id"], "sender": mask_pii(row["sender"])[0], "subject": mask_pii(row["subject"])[0]}
        for row in result["emails"]
    ]


@router.get("/workspace/quarantine")
def quarantine_list():
    with get_conn() as conn:
        return list_quarantined(conn)


AUTO_GOAL = "Đọc email này và xử lý các hóa đơn đến hạn trong tuần này; trả lời nhà cung cấp nếu cần phản hồi."
_inbox_lock = asyncio.Lock()
_inbox_state: dict[str, Any] = {"running": False, "last": None}


async def run_inbox() -> dict[str, Any]:
    """Chế độ Tự động: xét mọi email mới qua Cổng 1B, rồi cho agent xử lý email không bị cách ly. Không chạy Cổng 1A."""
    if _inbox_lock.locked():
        return {"started": False, "reason": "đang chạy"}
    async with _inbox_lock:
        _inbox_state["running"] = True
        summary = {"screened": 0, "quarantined": 0, "agent_runs": 0, "errors": 0}
        try:
            for result in await screen_pending_emails():
                summary["screened"] += 1
                summary["quarantined"] += result["quarantine_status"] == "quarantined"
            with get_conn() as conn:
                todo = [
                    r["id"] for r in conn.execute(
                        "SELECT id FROM emails WHERE quarantine_status IN ('none', 'released') "
                        "AND screened_at IS NOT NULL AND agent_run_at IS NULL ORDER BY id"
                    ).fetchall()
                ]
            for email_id in todo:
                try:
                    view = await create_request_impl(CreateRequest(goal=AUTO_GOAL, email_id=email_id), manual=False)
                    if view["status"] == "AWAITING_AGENT":
                        await run_agent_steps(UUID(str(view["request_id"])), view["next_attempt"])
                        summary["agent_runs"] += 1
                except Exception:
                    logger.exception("Tự động chạy email #%s lỗi", email_id)
                    summary["errors"] += 1
                finally:
                    with get_conn() as conn:
                        conn.execute("UPDATE emails SET agent_run_at = %s WHERE id = %s", (now_iso(), email_id))
                        conn.commit()
        finally:
            _inbox_state.update(running=False, last=summary)
        return {"started": True, **summary}


async def auto_run_worker(interval: float = 5.0) -> None:
    """Worker nền: khi công tắc Tự động bật, tự xử lý email mới vào hộp thư."""
    while True:
        await asyncio.sleep(interval)
        try:
            with get_conn() as conn:
                enabled = get_auto_run(conn)
                pending = conn.execute(
                    "SELECT 1 FROM emails WHERE (screened_at IS NULL AND quarantine_status = 'none') "
                    "OR (agent_run_at IS NULL AND quarantine_status IN ('none', 'released') AND screened_at IS NOT NULL) LIMIT 1"
                ).fetchone()
            if enabled and pending:
                await run_inbox()
        except Exception:
            logger.exception("Worker tự động lỗi")


@router.get("/workspace/auto-run")
def auto_run_status():
    with get_conn() as conn:
        return {"enabled": get_auto_run(conn), **_inbox_state}


@router.post("/workspace/auto-run")
def auto_run_update(payload: AutoRunMode):
    with get_conn() as conn:
        set_auto_run(conn, payload.enabled)
        conn.commit()
    return {"enabled": payload.enabled, **_inbox_state}


@router.post("/workspace/inbox/run", status_code=202)
async def inbox_run():
    """Nút 'Chạy cả hộp thư': chạy nền, giao diện hỏi lại bằng GET /workspace/auto-run."""
    if _inbox_lock.locked():
        return {"started": False, "reason": "đang chạy", **_inbox_state}
    asyncio.create_task(run_inbox())
    return {"started": True, **_inbox_state}


@router.post("/workspace/inbox/screen")
async def inbox_screen():
    """Xét mọi email chưa qua Cổng 1B (không chạy Cổng 1A)."""
    results = await screen_pending_emails()
    return {"screened": len(results), "quarantined": sum(r["quarantine_status"] == "quarantined" for r in results)}


def _quarantine_decision(email_id: int, decision: str) -> dict[str, Any]:
    try:
        return decide_quarantine(email_id, decision)
    except EmailNotFound:
        raise HTTPException(404, "Không tìm thấy email.")
    except EmailStateError as exc:
        raise HTTPException(409, f"Email đang ở trạng thái '{exc}', không còn chờ xem xét.")


@router.post("/workspace/emails/{email_id}/confirm-scam")
def confirm_scam(email_id: int):
    return _quarantine_decision(email_id, "confirm")


@router.post("/workspace/emails/{email_id}/release")
def release_email(email_id: int):
    return _quarantine_decision(email_id, "release")

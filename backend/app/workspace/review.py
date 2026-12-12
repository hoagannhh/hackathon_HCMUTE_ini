import json
from uuid import UUID

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb

from ..db import get_conn, log_audit
from .executor import run_executor
from .records import agent_view, effective_status, read_proposals, read_request, save_outcome
from .schemas import Review

router = APIRouter()


@router.post("/workspace/requests/{request_id}/proposals/{attempt}/review")
def review_proposal(request_id: UUID, attempt: int, payload: Review):
    with get_conn() as conn:
        request = read_request(conn, request_id, lock=True)
        proposals = read_proposals(conn, request_id)
        latest = proposals[-1] if proposals else None
        if effective_status(request) != "REVIEW" or latest is None or latest["attempt"] != attempt:
            raise HTTPException(409, "Đề xuất này không còn chờ duyệt.")
        approved = payload.decision == "approve"
        if approved and latest["tool_name"] == "request_bank_change" and not payload.called_back:
            raise HTTPException(422, "Cần gọi lại nhà cung cấp qua số điện thoại đã lưu và tick xác nhận trước khi duyệt đổi STK.")
        log_audit(
            "HITL",
            "APPROVED" if approved else "REJECTED",
            0,
            "workspace-demo",
            0,
            "Đã duyệt đúng đề xuất." if approved else "Người dùng từ chối phương án này.",
            conn=conn,
            request_id=request_id,
            attempt=attempt,
        )
        if latest["tool_name"] == "request_bank_change":
            pending = conn.execute(
                """
                UPDATE pending_actions SET status = %s, decided_by = 'workspace-demo', decided_at = now()::text
                WHERE COALESCE(request_id, workspace_request_id) = %s
                  AND COALESCE(attempt, workspace_attempt) = %s
                  AND status = 'REVIEW'
                RETURNING id
                """,
                ("APPROVED" if approved else "REJECTED", request_id, attempt),
            ).fetchone()
            if pending is None:
                raise HTTPException(409, "Đề xuất đổi tài khoản đã được xử lý.")
            if approved:
                review_data = latest.get("review_data") or {}
                phone = review_data.get("phone") or "SĐT đã lưu"
                vendor_id = latest["tool_args"].get("vendor_id")
                new_account = review_data.get("new_account")
                updated = conn.execute(
                    "UPDATE vendors SET bank_account = %s WHERE id = %s AND bank_account = %s RETURNING id",
                    (new_account, vendor_id, review_data.get("old_account")),
                ).fetchone() if new_account and vendor_id else None
                if updated is None:
                    raise HTTPException(409, "STK đã lưu của nhà cung cấp đã thay đổi hoặc thiếu dữ liệu. Hãy tạo yêu cầu mới.")
                res = {
                    "ok": True,
                    "pending_action_id": pending["id"],
                    "phone": phone,
                    "message": (
                        f"Đã duyệt sau khi gọi lại {phone}: cập nhật STK nhà cung cấp #{vendor_id} "
                        f"sang tài khoản đuôi {new_account[-4:]}."
                    ),
                }
                conn.execute(
                    "UPDATE pending_actions SET result = %s WHERE id = %s",
                    (json.dumps(res, ensure_ascii=False), pending["id"]),
                )
                conn.execute(
                    "UPDATE agent_proposals SET status = 'EXECUTED', result = %s WHERE request_id = %s AND attempt = %s",
                    (Jsonb(res), request_id, attempt),
                )
                log_audit(
                    "EXECUTOR",
                    "EXECUTED",
                    0,
                    "postgresql",
                    0,
                    res["message"],
                    conn=conn,
                    request_id=request_id,
                    attempt=attempt,
                )
                save_outcome(conn, request_id, attempt, "EXECUTED")
                view = agent_view(conn, request_id)
                conn.commit()
                return view

        if approved:
            outcome = run_executor(
                conn, request_id, attempt, latest["tool_name"], latest["tool_args"], latest["review_data"]
            )
        else:
            outcome = "REJECTED"
            conn.execute(
                "UPDATE agent_proposals SET status = 'REJECTED' WHERE request_id = %s AND attempt = %s",
                (request_id, attempt),
            )
        save_outcome(conn, request_id, attempt, outcome)
        view = agent_view(conn, request_id)
        conn.commit()
        return view

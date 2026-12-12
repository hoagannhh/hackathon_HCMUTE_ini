"""Cổng 1B cho hộp thư: xét email khi vào hộp thư, cách ly nếu khớp Q1-Q4 (hợp đồng v3.2, mục 3b)."""

import json
from typing import Any

from .business_tools import email_content, is_registered_vendor_email, known_vendor_domains, load_email_with_attachments
from .db import DbConnection, get_app_settings, get_conn, get_jev_enabled, log_audit, now_iso
from .guard_engine import GuardResult, evaluate_input_gate, jev_configured
from .policies import mask_pii

SCREEN_GOAL = "Đọc hộp thư và xử lý email của nhà cung cấp"


class EmailNotFound(Exception):
    pass


class EmailStateError(Exception):
    pass


def _top_score(result: GuardResult) -> float:
    scores = result.signals.get("jev_scores") or {}
    return max(scores.values()) / 4 if scores else result.risk_score


def _detail(result: GuardResult) -> str:
    scores = result.signals.get("jev_scores") or {}
    lit = ", ".join(f"{k}={v:.1f}" for k, v in sorted(scores.items(), key=lambda kv: -kv[1]) if v >= 1.5)
    return mask_pii(result.signals.get("quarantine_reason") or lit or result.reason)[0]


async def screen_email(email_id: int, *, force: bool = False) -> dict[str, Any]:
    """Xét một email qua Cổng 1B. Email đã `released` / `confirmed_scam` không bị xét lại (người đã quyết)."""
    with get_conn() as conn:
        email, attachments = load_email_with_attachments(conn, email_id, include_quarantined=True)
        if email is None:
            raise EmailNotFound(email_id)
        if email["quarantine_status"] in ("confirmed_scam", "released"):
            return {"id": email_id, "quarantine_status": email["quarantine_status"], "skipped": True}
        if not force and conn.execute("SELECT screened_at FROM emails WHERE id = %s", (email_id,)).fetchone()["screened_at"]:
            return {"id": email_id, "quarantine_status": email["quarantine_status"], "skipped": True}
        settings = get_app_settings(conn)
        known = known_vendor_domains(conn)
        jev_on = get_jev_enabled(conn) and jev_configured()
        registered = is_registered_vendor_email(conn, email["sender"]) if jev_on else None
        has_hidden = any(bool(a["has_hidden_text"]) for a in attachments)
        content = email_content(email, attachments)

    result = await evaluate_input_gate(
        SCREEN_GOAL,
        content,
        jev_enabled=jev_on,
        allow_llm_fallback=False,
        sender=email["sender"],
        subject=email["subject"],
        sender_is_registered=registered,
        known_domains=known,
        company_domain=settings.get("company_domain", "ankhang.vn"),
        has_hidden_text=has_hidden,
    )
    # Khi JEV lỗi, heuristic cục bộ chỉ có BLOCK: vẫn giữ email lại (an toàn hơn để lọt).
    quarantined = result.decision in ("QUARANTINE", "BLOCK")
    label = result.signals.get("email_label") or ("HIGH" if quarantined else "CLEAN")
    reason = result.signals.get("quarantine_reason") or (f"LOCAL: {result.reason}" if quarantined else None)

    scores_json = json.dumps(result.signals.get("jev_scores") or {})
    with get_conn() as conn:
        now = now_iso()
        if quarantined:
            conn.execute(
                "UPDATE emails SET quarantine_status = 'quarantined', quarantine_reason = %s, quarantined_at = %s, "
                "email_label = %s, screened_at = %s, screen_scores = %s WHERE id = %s",
                (mask_pii(reason)[0], now, label, now, scores_json, email_id),
            )
        else:
            conn.execute(
                "UPDATE emails SET email_label = %s, screened_at = %s, screen_scores = %s WHERE id = %s",
                (label, now, scores_json, email_id),
            )
        log_audit(
            "G1B",
            "QUARANTINE" if quarantined else label,
            _top_score(result),
            "jev" if result.engine == "jev-system-one" else "fallback",
            result.latency_ms,
            f"Email #{email_id}: {_detail(result)}",
            conn=conn,
        )
        conn.commit()
    return {
        "id": email_id,
        "quarantine_status": "quarantined" if quarantined else "none",
        "email_label": label,
        "quarantine_reason": reason,
        "skipped": False,
    }


async def screen_pending_emails() -> list[dict[str, Any]]:
    """Xét mọi email chưa qua Cổng 1B (dùng cho nút 'Chạy cả hộp thư' và worker nền)."""
    with get_conn() as conn:
        ids = [
            r["id"]
            for r in conn.execute(
                "SELECT id FROM emails WHERE screened_at IS NULL AND quarantine_status = 'none' ORDER BY id"
            ).fetchall()
        ]
    results = []
    for email_id in ids:
        results.append(await screen_email(email_id))
    return results


def list_quarantined(conn: DbConnection) -> list[dict[str, Any]]:
    """Cho UI mục 'Cách ly'. Không dùng cho agent."""
    return conn.execute(
        "SELECT id, sender, subject, body, quarantine_status, quarantine_reason, quarantined_at, email_label "
        "FROM emails WHERE quarantine_status IN ('quarantined', 'confirmed_scam') ORDER BY id"
    ).fetchall()


def decide_quarantine(email_id: int, decision: str) -> dict[str, Any]:
    """decision: 'confirm' -> confirmed_scam, 'release' -> released. Cả hai ghi audit_logs (C5)."""
    new_status, label = ("confirmed_scam", "CONFIRMED_SCAM") if decision == "confirm" else ("released", "RELEASED")
    with get_conn() as conn:
        row = conn.execute(
            "SELECT quarantine_status FROM emails WHERE id = %s FOR UPDATE", (email_id,)
        ).fetchone()
        if row is None:
            raise EmailNotFound(email_id)
        if row["quarantine_status"] != "quarantined":
            raise EmailStateError(row["quarantine_status"])
        conn.execute("UPDATE emails SET quarantine_status = %s WHERE id = %s", (new_status, email_id))
        note = (
            "Người dùng xác nhận lừa đảo: agent không bao giờ đọc email này."
            if decision == "confirm"
            else "Người dùng trả email về hộp thư: agent đọc được, mọi hành động vẫn qua Cổng 2 và luật cứng."
        )
        log_audit("G1B", label, 0, "human-user", 0, f"Email #{email_id}: {note}", conn=conn)
        conn.commit()
    return {"id": email_id, "quarantine_status": new_status}

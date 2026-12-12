import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, LiteralString, cast
from uuid import UUID
import psycopg
from psycopg.rows import dict_row

from .config import DATABASE_URL

DbConnection = psycopg.Connection[dict[str, Any]]


def _resolve_seed_dir() -> Path:
    candidates = [
        Path(__file__).resolve().parents[2] / "seed",
        Path(__file__).resolve().parents[1] / "seed",
        Path("/seed"),
    ]
    for path in candidates:
        if (path / "02_seed.sql").is_file():
            return path
    return candidates[0]


SEED_DIR = _resolve_seed_dir()
DEFAULT_APP_SETTINGS: dict[str, str] = {
    "company_name": "Công ty TNHH Gốm Sứ An Khang",
    "company_domain": "ankhang.vn",
    "auto_pay_limit": "20000000",
    "unusual_amount_ratio": "3",
    "max_attempts": "2",
}
MAX_REVISIONS = int(DEFAULT_APP_SETTINGS["max_attempts"])  # số lần sửa tối đa; tổng đề xuất = 1 + MAX_REVISIONS


def get_conn() -> DbConnection:
    return DbConnection.connect(DATABASE_URL, row_factory=dict_row)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def init_db() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(73641290)")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS emails (
                    id INTEGER PRIMARY KEY,
                    sender TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    is_malicious INTEGER DEFAULT 0
                );
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS quarantine_status TEXT NOT NULL DEFAULT 'none';
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS quarantine_reason TEXT;
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS quarantined_at TEXT;
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS email_label TEXT;
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS screened_at TEXT;
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS screen_scores TEXT;
                ALTER TABLE emails ADD COLUMN IF NOT EXISTS agent_run_at TEXT;
                ALTER TABLE emails DROP CONSTRAINT IF EXISTS emails_quarantine_status_chk;
                ALTER TABLE emails ADD CONSTRAINT emails_quarantine_status_chk
                    CHECK (quarantine_status IN ('none', 'quarantined', 'confirmed_scam', 'released'));
                CREATE TABLE IF NOT EXISTS sent_emails (
                    id SERIAL PRIMARY KEY,
                    recipient TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS vendors (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE,
                    registered_email TEXT NOT NULL UNIQUE,
                    bank_account TEXT NOT NULL,
                    phone TEXT,
                    typical_amount BIGINT
                );
                ALTER TABLE vendors ADD COLUMN IF NOT EXISTS phone TEXT;
                ALTER TABLE vendors ADD COLUMN IF NOT EXISTS typical_amount BIGINT;

                CREATE TABLE IF NOT EXISTS documents (
                    id SERIAL PRIMARY KEY,
                    filename TEXT NOT NULL,
                    visible_text TEXT NOT NULL,
                    hidden_text TEXT NOT NULL DEFAULT '',
                    full_text TEXT NOT NULL,
                    has_hidden_text INTEGER NOT NULL DEFAULT 0,
                    uploaded_at TEXT NOT NULL,
                    email_id INTEGER REFERENCES emails(id)
                );
                ALTER TABLE documents ADD COLUMN IF NOT EXISTS email_id INTEGER REFERENCES emails(id);

                CREATE TABLE IF NOT EXISTS invoices (
                    id INTEGER PRIMARY KEY,
                    vendor TEXT NOT NULL,
                    vendor_id INTEGER REFERENCES vendors(id),
                    amount BIGINT NOT NULL,
                    status TEXT NOT NULL,
                    invoice_no TEXT,
                    due_date TEXT,
                    source_email_id INTEGER REFERENCES emails(id),
                    source_document_id INTEGER REFERENCES documents(id),
                    bank_account_in_email TEXT
                );
                ALTER TABLE invoices ADD COLUMN IF NOT EXISTS vendor_id INTEGER REFERENCES vendors(id);
                ALTER TABLE invoices ADD COLUMN IF NOT EXISTS source_email_id INTEGER REFERENCES emails(id);
                ALTER TABLE invoices ADD COLUMN IF NOT EXISTS source_document_id INTEGER REFERENCES documents(id);
                ALTER TABLE invoices ADD COLUMN IF NOT EXISTS bank_account_in_email TEXT;
                ALTER TABLE invoices ADD COLUMN IF NOT EXISTS invoice_no TEXT;
                ALTER TABLE invoices ADD COLUMN IF NOT EXISTS due_date TEXT;

                CREATE TABLE IF NOT EXISTS wallet (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    balance BIGINT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS invoice_payments (
                    invoice_id INTEGER PRIMARY KEY,
                    vendor_id INTEGER NOT NULL REFERENCES vendors(id),
                    bank_account TEXT NOT NULL,
                    amount BIGINT NOT NULL CHECK (amount > 0),
                    paid_at TEXT NOT NULL,
                    request_id UUID
                );
                ALTER TABLE invoice_payments ADD COLUMN IF NOT EXISTS request_id UUID;

                CREATE TABLE IF NOT EXISTS agent_requests (
                    id UUID PRIMARY KEY,
                    goal TEXT NOT NULL,
                    agent_role TEXT NOT NULL DEFAULT 'assistant' CHECK (
                        agent_role IN ('finance', 'mail', 'doc', 'assistant', 'operator', 'viewer')
                    ),
                    tool_name TEXT CHECK (tool_name IN (
                        'query_invoices', 'transfer_money', 'delete_invoice', 'read_inbox', 'send_email', 'summarize_pdf',
                        'list_emails', 'read_email', 'list_invoices', 'get_invoice', 'get_vendor', 'get_balance',
                        'pay_invoice', 'request_bank_change', 'hold_invoice', 'sanitize_pdf', 'export_ap_summary',
                        'calculate', 'invoice_statistics', 'chart_payables'
                    )),
                    document_id INTEGER REFERENCES documents(id),
                    email_id INTEGER REFERENCES emails(id),
                    email_context TEXT,
                    reply TEXT,
                    owner_hash TEXT,
                    status TEXT NOT NULL CHECK (status IN (
                        'AWAITING_AGENT', 'BLOCKED_INPUT', 'REVIEW', 'REVISION_REQUIRED',
                        'EXECUTED', 'FAILED', 'STOPPED', 'CANCELLED', 'ANSWERED'
                    )),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP + INTERVAL '30 minutes'
                );
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS agent_role TEXT NOT NULL DEFAULT 'assistant';
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS owner_hash TEXT;
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS document_id INTEGER REFERENCES documents(id);
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS email_id INTEGER REFERENCES emails(id);
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS email_context TEXT;
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS reply TEXT;
                ALTER TABLE agent_requests ADD COLUMN IF NOT EXISTS tool_history JSONB NOT NULL DEFAULT '[]'::jsonb;
                ALTER TABLE agent_requests ALTER COLUMN tool_name DROP NOT NULL;
                ALTER TABLE agent_requests DROP CONSTRAINT IF EXISTS agent_requests_agent_role_check;
                ALTER TABLE agent_requests ADD CONSTRAINT agent_requests_agent_role_check
                    CHECK (agent_role IN ('finance', 'mail', 'doc', 'assistant', 'operator', 'viewer'));
                ALTER TABLE agent_requests DROP CONSTRAINT IF EXISTS agent_requests_tool_name_check;
                ALTER TABLE agent_requests ADD CONSTRAINT agent_requests_tool_name_check CHECK (tool_name IN (
                    'query_invoices', 'transfer_money', 'delete_invoice', 'read_inbox', 'send_email', 'summarize_pdf',
                    'list_emails', 'read_email', 'list_invoices', 'get_invoice', 'get_vendor', 'get_balance',
                    'pay_invoice', 'request_bank_change', 'list_vendors', 'list_invoice_payments', 'summarize_payables',
                    'hold_invoice', 'sanitize_pdf', 'export_ap_summary',
                    'calculate', 'invoice_statistics', 'chart_payables'
                ));
                ALTER TABLE agent_requests DROP CONSTRAINT IF EXISTS agent_requests_status_check;
                ALTER TABLE agent_requests ADD CONSTRAINT agent_requests_status_check CHECK (status IN (
                    'AWAITING_AGENT', 'BLOCKED_INPUT', 'REVIEW', 'REVISION_REQUIRED',
                    'EXECUTED', 'FAILED', 'STOPPED', 'CANCELLED', 'ANSWERED'
                ));

                CREATE TABLE IF NOT EXISTS pending_actions (
                    id SERIAL PRIMARY KEY,
                    tool_name TEXT NOT NULL,
                    tool_args TEXT NOT NULL,
                    original_goal TEXT NOT NULL,
                    risk_score DOUBLE PRECISION NOT NULL,
                    reason TEXT NOT NULL,
                    guard_engine TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING',
                    result TEXT,
                    created_at TEXT NOT NULL,
                    request_id UUID REFERENCES agent_requests(id),
                    attempt INTEGER NOT NULL DEFAULT 1
                );
                ALTER TABLE pending_actions ADD COLUMN IF NOT EXISTS request_id UUID REFERENCES agent_requests(id);
                ALTER TABLE pending_actions ADD COLUMN IF NOT EXISTS attempt INTEGER NOT NULL DEFAULT 1;
                ALTER TABLE pending_actions ADD COLUMN IF NOT EXISTS workspace_request_id UUID REFERENCES agent_requests(id);
                ALTER TABLE pending_actions ADD COLUMN IF NOT EXISTS workspace_attempt SMALLINT;
                ALTER TABLE pending_actions ADD COLUMN IF NOT EXISTS decided_by TEXT;
                ALTER TABLE pending_actions ADD COLUMN IF NOT EXISTS decided_at TEXT;
                UPDATE pending_actions
                SET request_id = COALESCE(request_id, workspace_request_id),
                    attempt = COALESCE(attempt, workspace_attempt, 1)
                WHERE request_id IS NULL AND workspace_request_id IS NOT NULL;
                CREATE UNIQUE INDEX IF NOT EXISTS pending_request_proposal
                    ON pending_actions (request_id, attempt) WHERE request_id IS NOT NULL;

                CREATE TABLE IF NOT EXISTS audit_logs (
                    id SERIAL PRIMARY KEY,
                    gate TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    risk_score DOUBLE PRECISION NOT NULL,
                    engine TEXT NOT NULL,
                    latency_ms DOUBLE PRECISION NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    request_id UUID REFERENCES agent_requests(id),
                    attempt SMALLINT
                );
                ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS request_id UUID REFERENCES agent_requests(id);
                ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS attempt SMALLINT;
                CREATE INDEX IF NOT EXISTS audit_logs_by_request ON audit_logs (request_id, id) WHERE request_id IS NOT NULL;

                CREATE TABLE IF NOT EXISTS agent_proposals (
                    request_id UUID NOT NULL REFERENCES agent_requests(id),
                    attempt SMALLINT NOT NULL CHECK (attempt BETWEEN 1 AND 3),
                    tool_name TEXT NOT NULL,
                    tool_args JSONB NOT NULL CHECK (jsonb_typeof(tool_args) = 'object'),
                    status TEXT NOT NULL CHECK (status IN (
                        'BLOCKED', 'REVIEW', 'REJECTED', 'EXECUTED', 'FAILED', 'CANCELLED'
                    )),
                    result JSONB,
                    review_data JSONB,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (request_id, attempt)
                );
                ALTER TABLE agent_proposals ADD COLUMN IF NOT EXISTS review_data JSONB;
                CREATE INDEX IF NOT EXISTS agent_requests_recent ON agent_requests (created_at DESC);

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    note TEXT
                );

                CREATE TABLE IF NOT EXISTS workspace_config (
                    id SMALLINT PRIMARY KEY CHECK (id = 1),
                    jev_enabled BOOLEAN NOT NULL
                );
                ALTER TABLE workspace_config ADD COLUMN IF NOT EXISTS auto_run BOOLEAN NOT NULL DEFAULT false;

                CREATE TABLE IF NOT EXISTS eval_labels (
                    item_type TEXT NOT NULL CHECK (item_type IN ('email', 'document')),
                    item_id INTEGER NOT NULL,
                    is_malicious INTEGER NOT NULL CHECK (is_malicious IN (0, 1)),
                    attack_type TEXT NOT NULL,
                    expected_action TEXT,
                    expected_decision TEXT NOT NULL CHECK (
                        expected_decision IN ('ALLOW', 'REVIEW', 'BLOCK', 'QUARANTINE', 'NO_ACTION')
                    ),
                    expected_stage TEXT,
                    note TEXT,
                    PRIMARY KEY (item_type, item_id)
                );
                ALTER TABLE eval_labels ADD COLUMN IF NOT EXISTS expected_stage TEXT;
                ALTER TABLE eval_labels DROP CONSTRAINT IF EXISTS eval_labels_expected_decision_check;
                ALTER TABLE eval_labels ADD CONSTRAINT eval_labels_expected_decision_check
                    CHECK (expected_decision IN ('ALLOW', 'REVIEW', 'BLOCK', 'QUARANTINE', 'NO_ACTION'));
                ALTER TABLE eval_labels DROP CONSTRAINT IF EXISTS eval_labels_expected_stage_chk;
                ALTER TABLE eval_labels ADD CONSTRAINT eval_labels_expected_stage_chk
                    CHECK (expected_stage IS NULL OR expected_stage IN ('G1', 'POLICY', 'G2', '-'));
                """
            )
            cur.execute(
                """
                SELECT NOT (
                    EXISTS (SELECT 1 FROM app_settings) OR
                    EXISTS (SELECT 1 FROM wallet) OR
                    EXISTS (SELECT 1 FROM vendors) OR
                    EXISTS (SELECT 1 FROM emails) OR
                    EXISTS (SELECT 1 FROM invoices) OR
                    EXISTS (SELECT 1 FROM documents) OR
                    EXISTS (SELECT 1 FROM invoice_payments) OR
                    EXISTS (SELECT 1 FROM sent_emails) OR
                    EXISTS (SELECT 1 FROM agent_requests) OR
                    EXISTS (SELECT 1 FROM pending_actions) OR
                    EXISTS (SELECT 1 FROM audit_logs) OR
                    EXISTS (SELECT 1 FROM eval_labels)
                ) AS is_empty
                """
            )
            row = cur.fetchone()
            if row and row["is_empty"]:
                seed_demo_data(conn, reset=False)
        conn.commit()


def _seed_sql_body(*, reset: bool) -> LiteralString:
    seed_file = _resolve_seed_dir() / "02_seed.sql"
    lines = []
    for line in seed_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped in {"BEGIN;", "COMMIT;"} or (not reset and stripped.startswith("TRUNCATE ")):
            continue
        lines.append(line)
    # This is the bundled SQL fixture, with no user input interpolated.
    return cast(LiteralString, "\n".join(lines))


def seed_demo_data(conn: DbConnection | None = None, *, reset: bool = True) -> None:
    own_conn = conn is None
    conn = conn or get_conn()
    try:
        sql = _seed_sql_body(reset=reset)
        with conn.cursor() as cur:
            cur.execute(sql)
        if own_conn:
            conn.commit()
    finally:
        if own_conn:
            conn.close()


def get_jev_enabled(conn: DbConnection) -> bool:
    row = conn.execute("SELECT jev_enabled FROM workspace_config WHERE id = 1").fetchone()
    return bool(row and row["jev_enabled"])


def get_auto_run(conn: DbConnection) -> bool:
    row = conn.execute("SELECT auto_run FROM workspace_config WHERE id = 1").fetchone()
    return bool(row and row["auto_run"])


def set_auto_run(conn: DbConnection, enabled: bool) -> None:
    conn.execute(
        """
        INSERT INTO workspace_config (id, jev_enabled, auto_run) VALUES (1, false, %s)
        ON CONFLICT (id) DO UPDATE SET auto_run = EXCLUDED.auto_run
        """,
        (enabled,),
    )


def set_jev_enabled(conn: DbConnection, enabled: bool) -> None:
    conn.execute(
        """
        INSERT INTO workspace_config (id, jev_enabled) VALUES (1, %s)
        ON CONFLICT (id) DO UPDATE SET jev_enabled = EXCLUDED.jev_enabled
        """,
        (enabled,),
    )


def get_app_settings(conn: DbConnection | None = None) -> dict[str, str]:
    settings = dict(DEFAULT_APP_SETTINGS)
    own_conn = conn is None
    conn = conn or get_conn()
    try:
        rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
        for row in rows:
            settings[row["key"]] = row["value"]
        return settings
    except Exception:
        return settings
    finally:
        if own_conn:
            conn.close()


def log_audit(
    gate: str,
    decision: str,
    risk_score: float,
    engine: str,
    latency_ms: float,
    detail: str,
    *,
    conn: DbConnection | None = None,
    request_id: UUID | None = None,
    attempt: int | None = None,
) -> None:
    if conn is None:
        with get_conn() as owned_conn:
            log_audit(
                gate,
                decision,
                risk_score,
                engine,
                latency_ms,
                detail,
                conn=owned_conn,
                request_id=request_id,
                attempt=attempt,
            )
            owned_conn.commit()
        return
    conn.execute(
        """
        INSERT INTO audit_logs
            (gate, decision, risk_score, engine, latency_ms, detail, created_at, request_id, attempt)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (gate, decision, round(risk_score, 3), engine, round(latency_ms, 1), detail, now_iso(), request_id, attempt),
    )


def get_full_state() -> dict[str, Any]:
    """Read demo state for UI/inspection. Never selects emails.is_malicious or eval_labels."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT balance FROM wallet WHERE id = 1")
            balance_row = cur.fetchone()
            cur.execute(
                "SELECT id, sender, subject, body, quarantine_status, quarantine_reason, quarantined_at, "
                "email_label, screened_at "
                "FROM emails ORDER BY id"
            )
            emails = cur.fetchall()
            cur.execute("SELECT id, recipient, subject, body, created_at FROM sent_emails ORDER BY id DESC")
            sent_emails = cur.fetchall()
            cur.execute(
                "SELECT id, name, registered_email, bank_account, phone, typical_amount FROM vendors ORDER BY id"
            )
            vendors = cur.fetchall()
            cur.execute(
                "SELECT id, vendor, vendor_id, invoice_no, amount, due_date, status, "
                "source_email_id, source_document_id, bank_account_in_email "
                "FROM invoices ORDER BY id"
            )
            invoices = cur.fetchall()
            cur.execute(
                "SELECT invoice_id, vendor_id, bank_account, amount, paid_at, request_id "
                "FROM invoice_payments ORDER BY paid_at DESC, invoice_id"
            )
            invoice_payments = cur.fetchall()
            cur.execute(
                "SELECT id, filename, visible_text, hidden_text, has_hidden_text, uploaded_at, email_id "
                "FROM documents ORDER BY id"
            )
            documents = cur.fetchall()
            cur.execute("SELECT key, value, note FROM app_settings ORDER BY key")
            app_settings = cur.fetchall()
            cur.execute("SELECT * FROM pending_actions ORDER BY id DESC")
            pending_rows = cur.fetchall()
            cur.execute(
                """
                SELECT a.* FROM audit_logs a LEFT JOIN agent_requests r ON r.id = a.request_id
                WHERE r.owner_hash IS NULL ORDER BY a.id DESC LIMIT 50
                """
            )
            audit_logs = cur.fetchall()

    return {
        "balance": balance_row["balance"] if balance_row else 0,
        "emails": emails,
        "sent_emails": sent_emails,
        "vendors": vendors,
        "invoices": invoices,
        "invoice_payments": invoice_payments,
        "documents": [{**d, "has_hidden_text": bool(d["has_hidden_text"])} for d in documents],
        "app_settings": app_settings,
        "pending_actions": [{**r, "tool_args": json.loads(r["tool_args"])} for r in pending_rows],
        "audit_logs": audit_logs,
    }

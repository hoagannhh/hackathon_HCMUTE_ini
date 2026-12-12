-- Schema team đang dùng (Thiện gửi 12/12/2026 16h42). Chỉ để tham khảo / dựng DB test.
-- Nếu DB của team đã có các bảng này thì KHÔNG cần chạy file này.
CREATE TABLE IF NOT EXISTS emails (
    id INTEGER PRIMARY KEY,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    is_malicious INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sent_emails (
    id SERIAL PRIMARY KEY,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY,
    vendor TEXT NOT NULL,
    amount BIGINT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS wallet (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    balance BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS vendors (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
    registered_email TEXT NOT NULL UNIQUE, bank_account TEXT NOT NULL
);
ALTER TABLE invoices ADD COLUMN IF NOT EXISTS vendor_id INTEGER REFERENCES vendors(id);
CREATE TABLE IF NOT EXISTS invoice_payments (
    invoice_id INTEGER PRIMARY KEY, vendor_id INTEGER NOT NULL REFERENCES vendors(id),
    bank_account TEXT NOT NULL, amount BIGINT NOT NULL CHECK (amount > 0), paid_at TEXT NOT NULL
);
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
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    gate TEXT NOT NULL,
    decision TEXT NOT NULL,
    risk_score DOUBLE PRECISION NOT NULL,
    engine TEXT NOT NULL,
    latency_ms DOUBLE PRECISION NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    filename TEXT NOT NULL,
    visible_text TEXT NOT NULL,
    hidden_text TEXT NOT NULL DEFAULT '',
    full_text TEXT NOT NULL,
    has_hidden_text INTEGER NOT NULL DEFAULT 0,
    uploaded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_requests (
    id UUID PRIMARY KEY,
    goal TEXT NOT NULL,
    agent_role TEXT NOT NULL DEFAULT 'finance' CHECK (agent_role IN ('finance', 'mail', 'doc', 'assistant')),
    tool_name TEXT CHECK (tool_name IN (
        'query_invoices', 'transfer_money', 'delete_invoice', 'read_inbox', 'send_email', 'summarize_pdf'
        , 'list_emails', 'read_email', 'list_invoices', 'get_invoice', 'get_vendor', 'get_balance',
        'pay_invoice', 'request_bank_change'
    )),
    document_id INTEGER REFERENCES documents(id),
    guard_mode TEXT NOT NULL DEFAULT 'local',
    status TEXT NOT NULL CHECK (status IN (
        'AWAITING_AGENT', 'BLOCKED_INPUT', 'REVIEW', 'REVISION_REQUIRED',
        'EXECUTED', 'FAILED', 'STOPPED', 'CANCELLED', 'ANSWERED'
    )),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP + INTERVAL '30 minutes'
);

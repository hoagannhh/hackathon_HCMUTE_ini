from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb

from ..business_tools import READ_TOOLS, email_accounts, missing, pay_invoice, read_business_tool
from ..db import DbConnection, log_audit
from ..policies import detect_prompt_injection_signals, mask_pii
from ..tools import execute_tool


def execute_workspace_tool(
    conn: DbConnection, request_id: UUID, tool_name: str, args: dict[str, Any], prepared: dict[str, Any]
) -> dict[str, Any]:
    if tool_name == "pay_invoice":
        result = pay_invoice(conn, args["invoice_id"], prepared.get("invoice", {}), request_id=request_id)
    elif tool_name == "read_email":
        result = prepared.get("result", missing("email đã kiểm tra"))
    elif tool_name in READ_TOOLS:
        result = read_business_tool(conn, tool_name, args)
        for email in result.get("emails", []):
            email["subject"] = mask_pii(email["subject"])[0]
            email["sender"] = mask_pii(email["sender"])[0]
    else:
        result = execute_tool(tool_name, args, conn=conn)
    return result


def audit_execution(conn: DbConnection, request_id: UUID, attempt: int, tool_name: str, result: dict[str, Any]) -> str:
    status = "EXECUTED" if result["ok"] else "FAILED"
    engine = "python-calculator" if tool_name == "calculate" else "postgresql"
    success = "Python đã tính kết quả." if tool_name == "calculate" else "PostgreSQL đã trả kết quả."
    log_audit(
        "EXECUTOR",
        status,
        0,
        engine,
        0,
        success if result["ok"] else str(result.get("message", "Thực thi thất bại.")),
        conn=conn,
        request_id=request_id,
        attempt=attempt,
    )
    return status


def run_executor(
    conn: DbConnection,
    request_id: UUID,
    attempt: int,
    tool_name: str,
    args: dict[str, Any],
    review_data: dict[str, Any] | None = None,
) -> str:
    result = execute_workspace_tool(conn, request_id, tool_name, args, review_data or {})
    status = audit_execution(conn, request_id, attempt, tool_name, result)
    conn.execute(
        "UPDATE agent_proposals SET status = %s, result = %s WHERE request_id = %s AND attempt = %s",
        (status, Jsonb(result), request_id, attempt),
    )
    return status


def model_safe_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: model_safe_value(item)
            for key, item in value.items()
            if key not in {"bank_account", "bank_account_in_email", "new_account", "phone"}
        }
    if isinstance(value, list):
        return [model_safe_value(item) for item in value]
    if isinstance(value, str):
        if detect_prompt_injection_signals(value):
            return "[Nội dung đã được ẩn]"
        for account in email_accounts(value):
            value = value.replace(account, "[REDACTED_BANK_ACC]")
        return mask_pii(value)[0][:4000]
    return value


def record_tool_step(
    conn: DbConnection, request_id: UUID, model_call: dict[str, Any], args: dict[str, Any], result: dict[str, Any],
) -> None:
    tool_name = model_call["function"]["name"]
    # The calculator result contains only validated numeric operands and derived values.
    safe_result = result if tool_name == "calculate" else model_safe_value(result)
    conn.execute(
        "UPDATE agent_requests SET tool_history = tool_history || %s WHERE id = %s",
        (Jsonb([{
            "call_id": model_call["id"], "tool": tool_name,
            "args": model_safe_value(args), "result": safe_result, "model_call": model_call,
        }]), request_id),
    )

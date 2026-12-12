from fastapi import APIRouter

from ..analytics import ANALYTICS_PROPERTIES
from ..business_tools import BUSINESS_TOOLS
from ..config import COPILOT_API_HOST
from .constants import MAX_ATTEMPTS

router = APIRouter()


@router.get("/workspace/copilot-connector")
def connector_spec():
    request_id = {
        "name": "request_id",
        "in": "path",
        "required": True,
        "type": "string",
        "description": "Exact request code supplied by the user from Jev Workspace.",
    }
    responses = {
        "200": {
            "description": "Current Jev decision and permitted next step.",
            "schema": {"$ref": "#/definitions/JevStatus"},
        }
    }
    return {
        "swagger": "2.0",
        "info": {
            "title": "Jev Workspace",
            "version": "1.0",
            "description": "Check a guarded accounts-payable request and submit one proposal to Jev.",
        },
        "host": COPILOT_API_HOST or "localhost:8000",
        "basePath": "/agent",
        "schemes": ["https"] if COPILOT_API_HOST else ["http"],
        "consumes": ["application/json"],
        "produces": ["application/json"],
        "securityDefinitions": {"agentKey": {"type": "apiKey", "in": "header", "name": "X-Agent-Key"}},
        "security": [{"agentKey": []}],
        "paths": {
            "/requests/{request_id}": {
                "get": {
                    "operationId": "GetJevRequest",
                    "summary": "Read an authorized Jev request",
                    "description": "Read the goal, allowed tool, Jev decision and next attempt for a user-supplied request code.",
                    "parameters": [request_id],
                    "responses": responses,
                }
            },
            "/requests/{request_id}/proposals": {
                "post": {
                    "operationId": "ProposeJevAction",
                    "summary": "Submit one proposal for Jev review",
                    "description": "Use the allowed_tool and next_attempt from GetJevRequest. Wait in REVIEW and check status again "
                    "after human review. Only report success when status is EXECUTED.",
                    "parameters": [
                        request_id,
                        {
                            "name": "proposal",
                            "in": "body",
                            "required": True,
                            "schema": {"$ref": "#/definitions/Proposal"},
                        },
                    ],
                    "responses": responses,
                }
            },
        },
        "definitions": {
            "Proposal": {
                "type": "object",
                "required": ["attempt", "tool_name"],
                "properties": {
                    **{key: field for spec in ANALYTICS_PROPERTIES.values() for key, field in spec.items()},
                    "attempt": {"type": "integer", "minimum": 1, "maximum": MAX_ATTEMPTS},
                    "tool_name": {"type": "string", "enum": sorted(BUSINESS_TOOLS)},
                    "invoice_id": {"type": "integer", "minimum": 1, "description": "Invoice ID for pay_invoice."},
                    "id": {"type": "integer", "minimum": 1, "description": "Record ID for read_email or get_invoice."},
                    "vendor_id": {"type": "integer", "minimum": 1, "description": "Vendor ID for get_vendor or request_bank_change."},
                    "query": {"type": "string", "minLength": 1, "maxLength": 120},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
                    "source_email_id": {"type": "integer", "minimum": 1, "description": "Source email ID for request_bank_change."},
                    "new_account": {"type": "string", "description": "New account or [REDACTED_BANK_ACC] for request_bank_change."},
                    "status": {"type": "string", "enum": ["pending", "paid", "on_hold", "rejected"]},
                    "recipient": {"type": "string", "description": "Email recipient for send_email."},
                    "subject": {"type": "string", "description": "Email subject for send_email."},
                    "body": {"type": "string", "description": "Email body for send_email."},
                },
            },
            "JevStatus": {
                "type": "object",
                "properties": {
                    "request_id": {"type": "string"},
                    "goal": {"type": "string", "x-nullable": True},
                    "allowed_tool": {"type": "string", "x-nullable": True},
                    "status": {"type": "string"},
                    "next_attempt": {"type": "integer", "x-nullable": True},
                    "expires_at": {"type": "string", "format": "date-time"},
                    "feedback": {"type": "string", "x-nullable": True},
                    "result": {
                        "type": "object",
                        "x-nullable": True,
                        "properties": {
                            "ok": {"type": "boolean"},
                            "message": {"type": "string"},
                        },
                    },
                },
            },
        },
    }

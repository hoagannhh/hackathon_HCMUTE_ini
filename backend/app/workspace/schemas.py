import re
from typing import Annotated, Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from ..analytics import (
    ANALYTICS_TOOLS,
    ChartType,
    Grouping,
    ISODate,
    Metric,
    Operand,
    Operation,
    Source,
    parse_analytics_args,
)
from ..business_tools import PARAMETERS, normalize_invoice_status
from .constants import AGENT_PERMISSIONS, MAX_ATTEMPTS, TOOL_DEFAULT_AGENT, AgentRole, Tool


class CreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    tool_name: Tool | None = None
    agent_role: AgentRole | None = None
    document_id: Annotated[int, Field(strict=True, gt=0)] | None = None
    email_id: Annotated[int, Field(strict=True, gt=0)] | None = None

    def resolved_role(self) -> AgentRole:
        role = self.agent_role or (TOOL_DEFAULT_AGENT[self.tool_name] if self.tool_name else "assistant")
        if self.tool_name is None and role != "assistant":
            raise HTTPException(422, "Chọn công cụ cho Agent chuyên trách.")
        if self.tool_name is not None and self.tool_name not in AGENT_PERMISSIONS[role]:
            raise HTTPException(422, f"Agent '{role}' không có quyền sử dụng công cụ '{self.tool_name}'.")
        return role


RecordID = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempt: Annotated[int, Field(strict=True, ge=1, le=MAX_ATTEMPTS)]
    tool_name: Tool
    recipient: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)] | None = None
    invoice_id: RecordID | None = None
    document_id: RecordID | None = None
    id: RecordID | None = None
    vendor_id: RecordID | None = None
    source_email_id: RecordID | None = None
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)] | None = None
    limit: Annotated[int, Field(strict=True, ge=1, le=100)] | None = None
    new_account: Annotated[str, StringConstraints(pattern=r"^(?:[0-9]{6,18}|\[REDACTED_BANK_ACC\])$")] | None = None
    status: Literal["pending", "paid", "on_hold", "rejected", "UNPAID", "PAID"] | None = None
    subject: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)] | None = None
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)] | None = None
    operation: Operation | None = None
    a: Operand | None = None
    b: Operand | None = None
    source: Source | None = None
    group_by: Grouping | None = None
    start_date: ISODate | None = None
    end_date: ISODate | None = None
    chart_type: ChartType | None = None
    metric: Metric | None = None

    def tool_args(self) -> dict[str, Any]:
        args = self.model_dump(exclude={"attempt", "tool_name"}, exclude_none=True)
        if self.tool_name in PARAMETERS:
            spec = PARAMETERS[self.tool_name]
            keys = set(spec["properties"])
            required = set(spec["required"])
        elif self.tool_name in {"summarize_pdf", "sanitize_pdf"}:
            keys = required = {"document_id"}
        elif self.tool_name == "hold_invoice":
            keys, required = {"invoice_id", "reason"}, {"invoice_id"}
        elif self.tool_name == "export_ap_summary":
            keys = required = set()
        else:
            keys = required = {"document_id"}
        if not required <= args.keys() <= keys:
            raise HTTPException(422, "Tham số chưa phù hợp với công cụ đã chọn.")
        if "status" in args:
            args["status"] = normalize_invoice_status(args["status"])
        if self.tool_name in ANALYTICS_TOOLS:
            try:
                args = parse_analytics_args(self.tool_name, args).model_dump(exclude_none=True)
            except ValidationError as exc:
                error = exc.errors(include_input=False, include_url=False)[0]
                detail = str(error.get("ctx", {}).get("error") or "Tham số tính toán hoặc thống kê chưa hợp lệ.")
                raise HTTPException(422, detail) from exc
        if self.tool_name == "send_email":
            args["to"] = args.pop("recipient")
            if not re.fullmatch(r"[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+", args["to"]):
                raise HTTPException(422, "Địa chỉ email người nhận chưa hợp lệ.")
        return args


class Review(BaseModel):
    decision: Literal["approve", "reject"]
    called_back: bool = False  # bắt buộc true khi duyệt request_bank_change: "Đã gọi lại số đã lưu"


class RunRequest(BaseModel):
    attempt: Annotated[int, Field(strict=True, ge=1, le=MAX_ATTEMPTS)]


class JevMode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: Annotated[bool, Field(strict=True)]


class AutoRunMode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: Annotated[bool, Field(strict=True)]

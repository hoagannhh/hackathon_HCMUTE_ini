from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Annotated, Any, Literal, Self, get_args

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from .db import DbConnection

Operation = Literal["add", "subtract", "multiply", "divide", "percent_of", "percent_change"]
Source = Literal["invoices", "payments"]
Grouping = Literal["status", "vendor", "month"]
ChartType = Literal["bar", "line", "pie"]
Metric = Literal["count", "total_amount", "average_amount"]
InvoiceStatus = Literal["pending", "paid", "on_hold", "rejected"]
ISODate = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]
Operand = Annotated[int, Field(strict=True, ge=-10**18, le=10**18)] | Annotated[
    float, Field(strict=True, allow_inf_nan=False, ge=-10**18, le=10**18)
]

ANALYTICS_TOOLS = frozenset({"calculate", "invoice_statistics", "chart_payables"})
DATE_FILTER = {"type": "string", "description": "Inclusive date in YYYY-MM-DD format."}
REPORT_PROPERTIES = {
    "source": {"type": "string", "enum": list(get_args(Source))},
    "group_by": {"type": "string", "enum": list(get_args(Grouping))},
    "status": {"type": "string", "enum": list(get_args(InvoiceStatus))},
    "vendor_id": {"type": "integer", "minimum": 1},
    "start_date": DATE_FILTER,
    "end_date": DATE_FILTER,
    "limit": {"type": "integer", "minimum": 1, "maximum": 100},
}
ANALYTICS_PROPERTIES = {
    "calculate": {
        "operation": {"type": "string", "enum": list(get_args(Operation))},
        "a": {"type": "number"},
        "b": {"type": "number"},
    },
    "invoice_statistics": REPORT_PROPERTIES,
    "chart_payables": {
        **REPORT_PROPERTIES,
        "chart_type": {"type": "string", "enum": list(get_args(ChartType))},
        "metric": {"type": "string", "enum": list(get_args(Metric))},
    },
}


class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Operation
    a: Operand
    b: Operand


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source: Source = "invoices"
    group_by: Grouping = "status"
    status: InvoiceStatus | None = None
    vendor_id: Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)] | None = None
    start_date: ISODate | None = None
    end_date: ISODate | None = None
    limit: Annotated[int, Field(strict=True, ge=1, le=100)] = 30

    @model_validator(mode="after")
    def check_filters(self) -> Self:
        try:
            start = date.fromisoformat(self.start_date) if self.start_date else None
            end = date.fromisoformat(self.end_date) if self.end_date else None
        except ValueError as exc:
            raise ValueError("Ngày lọc cần hợp lệ và có định dạng YYYY-MM-DD.") from exc
        if start and end and start > end:
            raise ValueError("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
        if self.source == "payments" and self.status not in (None, "paid"):
            raise ValueError("Sổ thanh toán chỉ có giao dịch đã trả.")
        return self


class Chart(Report):
    chart_type: ChartType | None = None
    metric: Metric = "total_amount"

    @model_validator(mode="after")
    def check_chart(self) -> Self:
        if self.chart_type == "line" and self.group_by != "month":
            raise ValueError("Biểu đồ đường cần dữ liệu nhóm theo tháng.")
        if self.chart_type == "pie" and self.metric == "average_amount":
            raise ValueError("Biểu đồ tròn cần số lượng hoặc tổng tiền để tính tỷ trọng.")
        return self


def parse_analytics_args(tool: str, args: dict[str, Any]) -> Calculation | Report | Chart:
    if tool == "calculate":
        return Calculation.model_validate(args)
    if tool == "chart_payables":
        return Chart.model_validate(args)
    return Report.model_validate(args)


def calculate(args: Calculation) -> dict[str, Any]:
    a, b = Decimal(str(args.a)), Decimal(str(args.b))
    operation = args.operation
    if (operation == "divide" and not b) or (operation == "percent_change" and not a):
        return {"ok": False, "message": "Không thể chia cho 0."}
    with localcontext() as context:
        context.prec = 64
        match operation:
            case "add":
                value = a + b
            case "subtract":
                value = a - b
            case "multiply":
                value = a * b
            case "divide":
                value = a / b
            case "percent_of":
                value = (a / 100) * b
            case "percent_change":
                value = (b - a) * 100 / a
        value = value.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
        result = format(value.normalize(), "f") if value else "0"
    return {
        "ok": True,
        "calculation": {
            "operation": operation, "a": str(args.a), "b": str(args.b), "value": result,
            "unit": "%" if operation == "percent_change" else "",
        },
    }


def run_analytics(conn: DbConnection, tool: str, args: dict[str, Any]) -> dict[str, Any]:
    try:
        report = parse_analytics_args(tool, args)
    except ValidationError as exc:
        first = exc.errors(include_input=False, include_url=False)[0]
        message = str(first.get("ctx", {}).get("error") or "Tham số tính toán hoặc thống kê chưa hợp lệ.")
        return {"ok": False, "message": message}
    if isinstance(report, Calculation):
        return calculate(report)

    metric = report.metric if isinstance(report, Chart) else "total_amount"
    params = {
        "source": report.source, "group_by": report.group_by, "status": report.status,
        "vendor_id": report.vendor_id, "limit": report.limit, "metric": metric,
        "start_date": report.start_date, "end_date": report.end_date,
    }
    rows = conn.execute(
        """
        WITH records AS (
            SELECT i.amount, i.vendor_id, coalesce(v.name, i.vendor) AS vendor_name,
                   CASE lower(i.status) WHEN 'unpaid' THEN 'pending' ELSE lower(i.status) END AS status,
                   left(i.due_date, 10) AS record_date
            FROM invoices i LEFT JOIN vendors v ON v.id = i.vendor_id
            WHERE %(source)s = 'invoices'
            UNION ALL
            SELECT p.amount, p.vendor_id, v.name, 'paid', left(p.paid_at, 10)
            FROM invoice_payments p JOIN vendors v ON v.id = p.vendor_id
            WHERE %(source)s = 'payments'
        ), groups AS (
            SELECT CASE %(group_by)s
                       WHEN 'vendor' THEN vendor_name
                       WHEN 'month' THEN left(record_date, 7)
                       ELSE status
                   END AS category,
                   count(*) AS count, sum(amount) AS total_amount,
                   round(avg(amount), 2) AS average_amount,
                   min(amount) AS min_amount, max(amount) AS max_amount
            FROM records
            WHERE (%(status)s::text IS NULL OR status = %(status)s)
              AND (%(vendor_id)s::integer IS NULL OR vendor_id = %(vendor_id)s)
              AND (%(group_by)s <> 'month' OR record_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$')
              AND (%(start_date)s::text IS NULL OR record_date >= %(start_date)s)
              AND (%(end_date)s::text IS NULL OR record_date <= %(end_date)s)
            GROUP BY 1, CASE WHEN %(group_by)s = 'vendor' THEN vendor_id END
        )
        SELECT *, count(*) OVER () AS group_count, sum(count) OVER () AS total_count,
               sum(total_amount) OVER () AS grand_total
        FROM groups
        ORDER BY CASE WHEN %(group_by)s = 'month' THEN category END,
                 CASE %(metric)s WHEN 'count' THEN count WHEN 'average_amount' THEN average_amount
                                 ELSE total_amount END DESC,
                 category, count, min_amount, max_amount
        LIMIT %(limit)s
        """,
        params,
    ).fetchall()
    first = rows[0] if rows else {}
    chart_type = None
    if isinstance(report, Chart):
        chart_type = report.chart_type or ("line" if report.group_by == "month" else "bar")
        if chart_type == "pie" and rows and (
            any(row[metric] < 0 for row in rows) or not any(row[metric] > 0 for row in rows)
        ):
            return {"ok": False, "message": "Biểu đồ tròn cần giá trị không âm và ít nhất một giá trị dương."}
    return {
        "ok": True,
        "analytics": {
            "source": report.source, "group_by": report.group_by, "metric": metric, "chart_type": chart_type,
            "start_date": params["start_date"], "end_date": params["end_date"], "status": report.status,
            "vendor_id": report.vendor_id, "group_count": int(first.get("group_count", 0)),
            "total_count": int(first.get("total_count", 0)), "grand_total": int(first.get("grand_total", 0)),
            "rows": [
                {
                    "category": row["category"], "count": row["count"], "total_amount": int(row["total_amount"]),
                    "average_amount": float(row["average_amount"]), "min_amount": row["min_amount"], "max_amount": row["max_amount"],
                }
                for row in rows
            ],
        },
    }

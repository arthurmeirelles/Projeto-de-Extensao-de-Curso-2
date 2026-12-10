import json
import logging
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.constants import INFINITY_DATE
from app.models import Department as DepartmentModel
from app.queries.departments import (
    build_budget_query,
    DEPARTMENT_MONTHLY_METRICS_SQL,
    DEPARTMENT_OVERVIEW_SQL,
)
from app.schemas import (
    DateWindow,
    DepartmentMetrics,
    DepartmentOverview,
    ManagerRef,
    MonthlyData,
)
from app.schemas import DepartmentOverview, ManagerRef


logger = logging.getLogger(__name__)


async def get_overview(db: AsyncSession) -> list[DepartmentOverview]:
    result = await db.execute(
        DEPARTMENT_OVERVIEW_SQL, {"current": INFINITY_DATE}
    )
    rows = result.mappings().all()

    overviews: list[DepartmentOverview] = []
    for r in rows:
        employee_count = r["employee_count"]
        total_salary = int(r["total_salary"])
        average_salary = (
            round(total_salary / employee_count, 2) if employee_count > 0 else None
        )

        raw_managers = r["managers"]
        if isinstance(raw_managers, str):
            raw_managers = json.loads(raw_managers) if raw_managers else []

        overviews.append(
            DepartmentOverview(
                id=r["id"],
                dept_name=r["dept_name"],
                employee_count=employee_count,
                total_salary=total_salary,
                average_salary=average_salary,
                managers=[ManagerRef(**m) for m in raw_managers],
            )
        )
    return overviews


def _month_label(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def _month_starts(window_start: date, window_end: date) -> list[date]:
    """First-of-month dates for every month in [window_start, window_end]."""
    result: list[date] = []
    y, m = window_start.year, window_start.month
    while True:
        d = date(y, m, 1)
        if d > window_end:
            break
        result.append(d)
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return result


def _paydays_for(month_starts: list[date]) -> list[date]:
    """5th of each month — matches the budget's "payday" convention."""
    return [date(ms.year, ms.month, 5) for ms in month_starts]


def _quarter_start(d: date) -> date:
    return date(d.year, ((d.month - 1) // 3) * 3 + 1, 1)


def _compute_window(as_of: date) -> tuple[date, date]:
    """Last 4 full quarters before the quarter containing as_of."""
    current_q_start = _quarter_start(as_of)
    window_end = current_q_start - timedelta(days=1)
    window_start = date(current_q_start.year - 1, current_q_start.month, 1)
    return window_start, window_end


async def get_metrics(
    db: AsyncSession, dept_id: str, as_of: date | None = None
) -> DepartmentMetrics:
    as_of = as_of or date.today()
    window_start, window_end = _compute_window(as_of)
    months = _month_starts(window_start, window_end)
    paydays = _paydays_for(months)

    dept_row = (
        await db.execute(
            select(DepartmentModel.id, DepartmentModel.dept_name)
            .where(DepartmentModel.id == dept_id)
        )
    ).mappings().first()
    if dept_row is None:
        raise HTTPException(
            status_code=404, detail=f"Department with id {dept_id} not found"
        )

    params = {
        "dept_id": dept_id,
        "window_start": window_start,
        "window_end": window_end,
    }

    try:
        budget_rows = (
            await db.execute(build_budget_query(paydays, dept_id))
        ).all()
        metric_rows = (
            await db.execute(DEPARTMENT_MONTHLY_METRICS_SQL, params)
        ).mappings().all()
    except Exception:
        logger.exception(
            "department metrics failed (dept=%s, as_of=%s)", dept_id, as_of
        )
        raise HTTPException(status_code=500, detail="Internal server error")

    # One payday per month in this window → key by month label directly.
    budget_by_month: dict[str, float] = {
        _month_label(p): round(float(b), 2) for p, b in budget_rows
    }

    data = [
        MonthlyData(
            month=_month_label(r["month_start"]),
            budget=budget_by_month.get(_month_label(r["month_start"]), 0.0),
            headcount=int(r["headcount"]),
            transfers_out=int(r["transfers_out"]),
            transfers_in=int(r["transfers_in"]),
            layoffs=int(r["layoffs"]),
            hires=int(r["hires"]),
            promotions=int(r["promotions"]),
        )
        for r in metric_rows
    ]

    return DepartmentMetrics(
        department_id=dept_row["id"],
        dept_name=dept_row["dept_name"],
        as_of=as_of,
        window=DateWindow(from_=window_start, to=window_end),
        data=data,
    )
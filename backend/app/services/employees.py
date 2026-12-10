import logging

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.queries.employees import (
    build_active_employee_count_query,
    build_employee_query,
)
from app.schemas import (
    ActiveEmployeeCount,
    EmployeeList,
    EmployeeListResponse,
    SearchRequest,
)

logger = logging.getLogger(__name__)


async def count_active(db: AsyncSession) -> ActiveEmployeeCount:
    try:
        n = (await db.execute(build_active_employee_count_query())).scalar_one()
    except Exception:
        logger.exception("active employee count failed")
        raise HTTPException(status_code=500, detail="Internal server error")
    return ActiveEmployeeCount(active_employees=n)


async def run_search(req: SearchRequest, db: AsyncSession) -> EmployeeListResponse:
    count_stmt, data_stmt = build_employee_query(req)
    limit = req.rows_per_page
    offset = (req.page - 1) * req.rows_per_page

    try:
        total_rows = (await db.execute(count_stmt)).scalar_one()
        rows = (
            await db.execute(data_stmt.limit(limit).offset(offset))
        ).mappings().all()
    except Exception:
        logger.exception(
            "employee search failed (page=%s, q=%r, sort_by=%s)",
            req.page, req.q, req.sort_by,
        )
        raise HTTPException(status_code=500, detail="Internal server error")

    total_pages = (total_rows + req.rows_per_page - 1) // req.rows_per_page

    return EmployeeListResponse(
        page=req.page,
        rows_per_page=req.rows_per_page,
        total_rows=total_rows,
        total_pages=total_pages,
        has_next=req.page < total_pages,
        has_prev=req.page > 1,
        data=[EmployeeList(**dict(r)) for r in rows],
    )
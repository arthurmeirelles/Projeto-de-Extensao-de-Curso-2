from datetime import date

from fastapi import APIRouter
from sqlalchemy import select

from app.dependencies import SessionDep
from app.models import Department as DepartmentModel
from app.schemas import (
    Department,
    DepartmentMetrics,
    DepartmentOverview,
)
from app.services import departments as department_service

router = APIRouter()


# ---------------------------------------------------------------------------------------------------------------------------------------
# GET /departments
# ---------------------------------------------------------------------------------------------------------------------------------------
@router.get("/departments", response_model=list[Department])
async def get_departments(db: SessionDep):
    result = await db.execute(
        select(DepartmentModel.id, DepartmentModel.dept_name).order_by(DepartmentModel.dept_name)
    )
    return [Department(**row) for row in result.mappings()]


# ---------------------------------------------------------------------------------------------------------------------------------------
# GET /departments/overview
# ---------------------------------------------------------------------------------------------------------------------------------------
@router.get("/departments/overview", response_model=list[DepartmentOverview])
async def get_departments_overview(db: SessionDep):
    return await department_service.get_overview(db)


# ---------------------------------------------------------------------------
# GET /department/{id}  — budget/retention/promotions/hires dashboard
# ---------------------------------------------------------------------------
@router.get("/department/{department_id}", response_model=DepartmentMetrics)
async def get_department_metrics(
    department_id: str,
    db: SessionDep,
    as_of: date | None = None,
):
    """
    Last 4 full quarters of department metrics, ending the day before the
    quarter containing `as_of` (defaults to today). See endpoint planning.
    """
    return await department_service.get_metrics(db, department_id, as_of)
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.constants import PG_INT_MAX
from app.dependencies import SessionDep
from app.models import (
    Department as DepartmentModel,
    DepartmentEmployee as DepartmentEmployeeModel,
    DepartmentManager as DepartmentManagerModel,
    Employee as EmployeeModel,
    Salary as SalaryModel,
    Title as TitleModel,
)
from app.schemas import (
    ActiveEmployeeCount,
    DepartmentEmployee,
    DepartmentManager,
    EmployeeFull,
    EmployeeListResponse,
    EmployeeResponse,
    Salary,
    SearchRequest,
    Title,
)
from app.services import employees as employee_service

router = APIRouter()


# ---------------------------------------------------------------------------------------------------------------------------------------
# GET /employee/{id}
# ---------------------------------------------------------------------------------------------------------------------------------------
@router.get("/employee/{id}", response_model=EmployeeResponse)
async def get_employee(id: int, db: SessionDep):
    # An id outside the INTEGER range cannot exist, and binding it would error.
    if not -PG_INT_MAX - 1 <= id <= PG_INT_MAX:
        raise HTTPException(status_code=404, detail=f"Employee with id {id} not found")

    employee_row = (
        await db.execute(
            select(
                EmployeeModel.id,
                EmployeeModel.birth_date,
                EmployeeModel.first_name,
                EmployeeModel.last_name,
                EmployeeModel.gender,
                EmployeeModel.hire_date,
            ).where(EmployeeModel.id == id)
        )
    ).mappings().one_or_none()

    if employee_row is None:
        raise HTTPException(status_code=404, detail=f"Employee with id {id} not found")

    dept_rows = (
        await db.execute(
            select(
                DepartmentEmployeeModel.department_id,
                DepartmentModel.dept_name,
                DepartmentEmployeeModel.from_date,
                DepartmentEmployeeModel.to_date,
            )
            .join(
                DepartmentModel,
                DepartmentModel.id == DepartmentEmployeeModel.department_id,
            )
            .where(DepartmentEmployeeModel.employee_id == id)
            .order_by(DepartmentEmployeeModel.from_date)
        )
    ).mappings().all()

    mgr_rows = (
        await db.execute(
            select(
                DepartmentManagerModel.department_id,
                DepartmentModel.dept_name,
                DepartmentManagerModel.from_date,
                DepartmentManagerModel.to_date,
            )
            .join(
                DepartmentModel,
                DepartmentModel.id == DepartmentManagerModel.department_id,
            )
            .where(DepartmentManagerModel.employee_id == id)
            .order_by(DepartmentManagerModel.from_date)
        )
    ).mappings().all()

    salary_rows = (
        await db.execute(
            select(
                SalaryModel.amount,
                SalaryModel.from_date,
                SalaryModel.to_date,
            )
            .where(SalaryModel.employee_id == id)
            .order_by(SalaryModel.from_date)
        )
    ).mappings().all()

    title_rows = (
        await db.execute(
            select(
                TitleModel.title,
                TitleModel.from_date,
                TitleModel.to_date,
            )
            .where(TitleModel.employee_id == id)
            .order_by(TitleModel.from_date)
        )
    ).mappings().all()

    return EmployeeResponse(
        employee=EmployeeFull(**employee_row),
        departments=[DepartmentEmployee(**r) for r in dept_rows],
        manager_roles=[DepartmentManager(**r) for r in mgr_rows],
        salaries=[Salary(**r) for r in salary_rows],
        titles=[Title(**r) for r in title_rows],
    )


# ---------------------------------------------------------------------------------------------------------------------------------------
# GET /employees
# ---------------------------------------------------------------------------------------------------------------------------------------
@router.get("/employees", response_model=ActiveEmployeeCount)
async def count_active_employees(db: SessionDep):
    return await employee_service.count_active(db)


# ---------------------------------------------------------------------------------------------------------------------------------------
# POST /employees/search
# ---------------------------------------------------------------------------------------------------------------------------------------
@router.post("/employees/search", response_model=EmployeeListResponse)
async def search_employees(req: SearchRequest, db: SessionDep):
    return await employee_service.run_search(req, db)
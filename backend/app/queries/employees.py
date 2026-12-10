from sqlalchemy import String, and_, cast, func, literal, or_, select, text, true, tuple_

from app.constants import INFINITY_DATE
from app.models import (
    Department as DepartmentModel,
    DepartmentEmployee as DepartmentEmployeeModel,
    Employee as EmployeeModel,
    Salary as SalaryModel,
    Title as TitleModel,
)
from app.schemas import SearchRequest


def _title_subquery(active: bool):
    """Current title when active=True; most recent past title otherwise."""
    base = (
        select(TitleModel.title)
        .where(TitleModel.employee_id == EmployeeModel.id)
    )
    if active:
        return base.where(TitleModel.to_date == INFINITY_DATE).limit(1).scalar_subquery()
    return (
        base.where(TitleModel.to_date != INFINITY_DATE)
        .order_by(TitleModel.to_date.desc(), TitleModel.from_date.desc())
        .limit(1)
        .scalar_subquery()
    )


def _dept_subquery(active: bool):
    """Current dept_name when active=True; most recent past dept otherwise."""
    base = (
        select(DepartmentModel.dept_name)
        .select_from(DepartmentEmployeeModel)
        .join(
            DepartmentModel,
            DepartmentModel.id == DepartmentEmployeeModel.department_id,
        )
        .where(DepartmentEmployeeModel.employee_id == EmployeeModel.id)
    )
    if active:
        return base.where(DepartmentEmployeeModel.to_date == INFINITY_DATE).limit(1).scalar_subquery()
    return (
        base.where(DepartmentEmployeeModel.to_date != INFINITY_DATE)
        .order_by(
            DepartmentEmployeeModel.to_date.desc(),
            DepartmentEmployeeModel.from_date.desc(),
        )
        .limit(1)
        .scalar_subquery()
    )


def _exists_title(req: "SearchRequest"):
    """EXISTS filter for title — current or last row, depending on active."""
    if req.active:
        return (
            select(1)
            .where(TitleModel.employee_id == EmployeeModel.id)
            .where(TitleModel.to_date == INFINITY_DATE)
            .where(TitleModel.title.in_(req.titles))
            .exists()
        )
    last = (
        select(TitleModel.to_date, TitleModel.from_date)
        .where(TitleModel.employee_id == EmployeeModel.id)
        .where(TitleModel.to_date != INFINITY_DATE)
        .order_by(TitleModel.to_date.desc(), TitleModel.from_date.desc())
        .limit(1)
        .correlate(EmployeeModel)
    )
    return (
        select(1)
        .where(TitleModel.employee_id == EmployeeModel.id)
        .where(TitleModel.title.in_(req.titles))
        .where(tuple_(TitleModel.to_date, TitleModel.from_date).in_(last))
        .exists()
    )


def _exists_dept(req: "SearchRequest"):
    """EXISTS filter for department — current or last row, depending on active."""
    if req.active:
        return (
            select(1)
            .where(DepartmentEmployeeModel.employee_id == EmployeeModel.id)
            .where(DepartmentEmployeeModel.to_date == INFINITY_DATE)
            .where(DepartmentEmployeeModel.department_id.in_(req.departments))
            .exists()
        )
    last = (
        select(
            DepartmentEmployeeModel.to_date,
            DepartmentEmployeeModel.from_date,
        )
        .where(DepartmentEmployeeModel.employee_id == EmployeeModel.id)
        .where(DepartmentEmployeeModel.to_date != INFINITY_DATE)
        .order_by(
            DepartmentEmployeeModel.to_date.desc(),
            DepartmentEmployeeModel.from_date.desc(),
        )
        .limit(1)
        .correlate(EmployeeModel)
    )
    return (
        select(1)
        .where(DepartmentEmployeeModel.employee_id == EmployeeModel.id)
        .where(DepartmentEmployeeModel.department_id.in_(req.departments))
        .where(tuple_(DepartmentEmployeeModel.to_date, DepartmentEmployeeModel.from_date).in_(last))
        .exists()
    )


def _has_current_title():
    """EXISTS: the employee has a title row that is still open-ended (= active)."""
    return (
        select(1)
        .where(TitleModel.employee_id == EmployeeModel.id)
        .where(TitleModel.to_date == INFINITY_DATE)
        .exists()
    )


def build_active_employee_count_query():
    """SELECT COUNT(*) of employees that are currently active."""
    return select(func.count()).select_from(EmployeeModel).where(_has_current_title())


def build_employee_query(req: SearchRequest):
    """Return (count_stmt, data_stmt) as SQLAlchemy Select objects."""
    conditions = []
    search_cte = None

    # ---- q filter ---------------------------------------------------------
    if req.q and req.q.strip():
        q_clean = req.q.strip()
        if q_clean.isascii() and q_clean.isdigit():
            # Numeric query: prefix-match against the id. q_clean is
            # guaranteed digits-only (isascii + isdigit), so the LIKE
            # pattern is safe to build in Python.
            conditions.append(
                cast(EmployeeModel.id, String).like(f"{q_clean}%")
            )
        else:
            search_cte = select(
                func.lower(func.split_part(func.trim(q_clean), " ", 1)).label("a"),
                func.lower(func.split_part(func.trim(q_clean), " ", 2)).label("b"),
            ).cte("search")
            conditions.append(
                or_(
                    and_(
                        func.lower(EmployeeModel.first_name).like(search_cte.c.a + literal("%")),
                        func.lower(EmployeeModel.last_name).like(search_cte.c.b + literal("%")),
                    ),
                    and_(
                        func.lower(EmployeeModel.first_name).like(search_cte.c.b + literal("%")),
                        func.lower(EmployeeModel.last_name).like(search_cte.c.a + literal("%")),
                    ),
                    and_(
                        search_cte.c.b == "",
                        func.lower(EmployeeModel.last_name).like(search_cte.c.a + literal("%")),
                    ),
                )
            )

    # ---- active scope -----------------------------------------------------
    current_exists = _has_current_title()
    conditions.append(current_exists if req.active else ~current_exists)

    # ---- departments / titles --------------------------------------------
    if req.departments:
        conditions.append(_exists_dept(req))
    if req.titles:
        conditions.append(_exists_title(req))

    # ---- date ranges ------------------------------------------------------
    if req.birth_date:
        if req.birth_date.from_:
            conditions.append(EmployeeModel.birth_date >= req.birth_date.from_)
        if req.birth_date.to:
            conditions.append(EmployeeModel.birth_date <= req.birth_date.to)
    if req.hire_date:
        if req.hire_date.from_:
            conditions.append(EmployeeModel.hire_date >= req.hire_date.from_)
        if req.hire_date.to:
            conditions.append(EmployeeModel.hire_date <= req.hire_date.to)

    # ---- salary range (current row only) ----------------------------------
    if req.salary and (req.salary.min is not None or req.salary.max is not None):
        salary_conds = [
            SalaryModel.employee_id == EmployeeModel.id,
            SalaryModel.to_date == INFINITY_DATE,
        ]
        if req.salary.min is not None:
            salary_conds.append(SalaryModel.amount >= req.salary.min)
        if req.salary.max is not None:
            salary_conds.append(SalaryModel.amount <= req.salary.max)
        conditions.append(select(1).where(*salary_conds).exists())

    # ---- response subqueries ----------------------------------------------
    title_subq = _title_subquery(req.active).label("title")
    dept_subq = _dept_subquery(req.active).label("dept_name")

    # ---- ORDER BY ---------------------------------------------------------
    # group_by columns are ordered by their SELECT aliases. The strings here
    # are not user-controlled — direction is Literal["asc","desc"].
    order_parts = []
    for field, direction in req.group_by:
        order_parts.append(text(f"{field} {direction.upper()} NULLS LAST"))
    #   ^ "field" is Literal["department","title"], and the SELECT aliases
    #     are "dept_name" and "title". The department case needs special
    #     handling so it resolves against the alias. Do that:
    order_parts = []
    for field, direction in req.group_by:
        alias = "dept_name" if field == "department" else "title"
        order_parts.append(text(f"{alias} {direction.upper()} NULLS LAST"))

    if req.sort_by == "salary":
        order_parts.append(text(f"salary {req.sort_dir.upper()} NULLS LAST"))
    else:
        col = getattr(EmployeeModel, req.sort_by)
        order_parts.append(
            col.asc().nulls_last() if req.sort_dir == "asc"
            else col.desc().nulls_last()
        )

    # ---- FROM clause ------------------------------------------------------
    from_clause = EmployeeModel.__table__
    if search_cte is not None:
        from_clause = from_clause.join(search_cte, true())

    # ---- count ------------------------------------------------------------
    count_stmt = select(func.count()).select_from(from_clause)
    if conditions:
        count_stmt = count_stmt.where(and_(*conditions))
    if search_cte is not None:
        count_stmt = count_stmt.add_cte(search_cte)

    # ---- data -------------------------------------------------------------
    data_cols = [
        EmployeeModel.id,
        EmployeeModel.birth_date,
        EmployeeModel.first_name,
        EmployeeModel.last_name,
        EmployeeModel.hire_date,
        title_subq,
        dept_subq,
    ]

    data_cols.append(
        select(SalaryModel.amount)
        .where(SalaryModel.employee_id == EmployeeModel.id)
        .where(SalaryModel.to_date == INFINITY_DATE)
        .limit(1)
        .correlate(EmployeeModel)
        .scalar_subquery()
        .label("salary")
    )

    data_stmt = select(*data_cols).select_from(from_clause)
    if conditions:
        data_stmt = data_stmt.where(and_(*conditions))
    if order_parts:
        data_stmt = data_stmt.order_by(*order_parts)
    if search_cte is not None:
        data_stmt = data_stmt.add_cte(search_cte)

    return count_stmt, data_stmt
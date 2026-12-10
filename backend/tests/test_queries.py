from app.queries.employees import (
    build_active_employee_count_query,
    build_employee_query,
)
from app.schemas import SearchRequest, SalaryRange


def _sql(stmt) -> str:
    return str(stmt.compile(compile_kwargs={"literal_binds": True}))


def test_default_query_has_salary_subquery():
    _, data = build_employee_query(SearchRequest())
    assert "salary" in _sql(data).lower()
    assert "FROM public.employee" in _sql(data)


def test_numeric_q_uses_like():
    count, _ = build_employee_query(SearchRequest(q="100"))
    sql = _sql(count)
    assert "LIKE" in sql
    assert "100" in sql


def test_text_q_uses_cte():
    count, _ = build_employee_query(SearchRequest(q="john doe"))
    assert "search" in _sql(count)


def test_active_uses_exists():
    count, _ = build_employee_query(SearchRequest(active=True))
    assert "EXISTS" in _sql(count)


def test_inactive_uses_negated_exists():
    count, _ = build_employee_query(SearchRequest(active=False))
    sql = _sql(count)
    assert "EXISTS" in sql
    assert "NOT" in sql


def test_dept_filter_in_sql():
    count, _ = build_employee_query(SearchRequest(departments=["d001"]))
    assert "d001" in _sql(count)


def test_title_filter_in_sql():
    count, _ = build_employee_query(SearchRequest(titles=["Engineer"]))
    assert "Engineer" in _sql(count)


def test_salary_min_in_sql():
    count, _ = build_employee_query(SearchRequest(salary=SalaryRange(min=80000)))
    assert "80000" in _sql(count)


def test_group_by_department_uses_alias():
    _, data = build_employee_query(SearchRequest(group_by=[("department", "asc")]))
    assert "dept_name ASC NULLS LAST" in _sql(data)


def test_sort_by_salary():
    _, data = build_employee_query(SearchRequest(sort_by="salary", sort_dir="desc"))
    sql = _sql(data)
    assert "salary DESC NULLS LAST" in sql
    # Salary ordering uses the alias of the always-present salary subquery.
    assert "9999-01-01" in sql


def test_active_count_query():
    sql = _sql(build_active_employee_count_query())
    assert "count" in sql.lower()
    assert "EXISTS" in sql
    assert "9999-01-01" in sql

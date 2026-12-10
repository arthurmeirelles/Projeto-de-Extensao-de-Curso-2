from datetime import date as DateT

from sqlalchemy import Date, cast, column, func, select, text, values
from sqlalchemy.dialects.postgresql import NUMERIC

from app.models import (
    DepartmentEmployee as DEModel,
    Salary as SalaryModel,
)


# Dashboard-shaped query. Kept as raw SQL deliberately: json_agg/json_build_object
# are more readable in SQL than in Core's function-nesting syntax.
DEPARTMENT_OVERVIEW_SQL = text("""
    SELECT
        d.dept_no AS id,
        d.dept_name,
        (
            SELECT COUNT(*)
            FROM public.dept_emp de
            WHERE de.dept_no = d.dept_no
              AND de.to_date = :current
        ) AS employee_count,
        (
            SELECT COALESCE(SUM(s.amount), 0)::bigint
            FROM public.dept_emp de
            JOIN public.salary s
              ON s.emp_no = de.emp_no
             AND s.to_date = :current
            WHERE de.dept_no = d.dept_no
              AND de.to_date = :current
        ) AS total_salary,
        (
            SELECT COALESCE(
                json_agg(
                    json_build_object(
                        'id', e.emp_no,
                        'name', e.first_name || ' ' || e.last_name
                    )
                    ORDER BY e.last_name, e.first_name
                ),
                '[]'::json
            )
            FROM public.dept_manager dm
            JOIN public.employee e ON e.emp_no = dm.emp_no
            WHERE dm.dept_no = d.dept_no
              AND dm.to_date = :current
        ) AS managers
    FROM public.department d
    ORDER BY d.dept_name
""")


def build_budget_query(paydays: list[DateT], dept_id: str):
    """Per-payday salary expense for one department (assumes at most one
    dept-assignment per employee per day; ``pairs`` defends against
    overlapping assignments anyway)."""
    pd = values(column("p", Date), name="paydays").data([(d,) for d in paydays])

    pairs = (
        select(pd.c.p, DEModel.employee_id)
        .select_from(pd)
        .join(
            DEModel,
            onclause=(
                (DEModel.department_id == dept_id)
                & (DEModel.from_date <= pd.c.p)
                & (DEModel.to_date > pd.c.p)
            ),
        )
        .distinct()
        .subquery("pairs")
    )

    return (
        select(
            pd.c.p,
            func.coalesce(
                func.sum(cast(SalaryModel.amount, NUMERIC) / 12), 0
            ).label("budget"),
        )
        .select_from(pd)
        .outerjoin(pairs, pairs.c.p == pd.c.p)
        .outerjoin(
            SalaryModel,
            (SalaryModel.employee_id == pairs.c.employee_id)
            & (SalaryModel.from_date <= pd.c.p)
            & (SalaryModel.to_date > pd.c.p),
        )
        .group_by(pd.c.p)
        .order_by(pd.c.p)
    )
    
    
# Per-month metrics for a single department, over a window whose endpoints
# are guaranteed to be first-of-month and last-of-month (so generate_series
# yields exactly 12 rows and the LEFT JOINs zero-fill quiet months).
DEPARTMENT_MONTHLY_METRICS_SQL = text("""
    WITH months AS (
        SELECT generate_series(
            CAST(:window_start AS timestamp),
            CAST(:window_end   AS timestamp),
            interval '1 month'
        )::date AS month_start
    ),
    -- Read this department's history once and reuse it everywhere.
    dept_history AS MATERIALIZED (
        SELECT emp_no, from_date, to_date
        FROM public.dept_emp
        WHERE dept_no = :dept_id
    ),
    headcount_by_month AS (
        SELECT m.month_start, COUNT(DISTINCT de.emp_no) AS headcount
        FROM months m
        JOIN dept_history de
          ON de.from_date <= m.month_start
         AND de.to_date   >  m.month_start
        GROUP BY m.month_start
    ),
    -- One title lookup per departure; LIMIT keeps it from being duplicated.
    leavers_by_month AS (
        SELECT
            date_trunc('month', de.to_date)::date AS month_start,
            COUNT(*) FILTER (
                WHERE lt.to_date IS NULL OR lt.to_date > :window_end
            ) AS transfers_out,
            COUNT(*) FILTER (WHERE lt.to_date <= :window_end) AS layoffs
        FROM dept_history de
        LEFT JOIN LATERAL (
            SELECT t.to_date
            FROM public.title t
            WHERE t.emp_no = de.emp_no
            ORDER BY t.from_date DESC, t.to_date DESC NULLS LAST
            LIMIT 1
        ) lt ON TRUE
        WHERE de.to_date >= :window_start
          AND de.to_date <= :window_end
        GROUP BY 1
    ),
    -- Transfers in (hired before joining) and hires (hired that day),
    -- with a single pass over employee.
    joiners_by_month AS (
        SELECT
            date_trunc('month', de.from_date)::date AS month_start,
            COUNT(*) FILTER (WHERE e.hire_date < de.from_date) AS transfers_in,
            COUNT(*) FILTER (WHERE e.hire_date = de.from_date) AS hires
        FROM dept_history de
        JOIN public.employee e ON e.emp_no = de.emp_no
        WHERE de.from_date >= :window_start
          AND de.from_date <= :window_end
        GROUP BY 1
    ),
    title_lvl(title, lvl) AS (
        VALUES
            ('Assistant Engineer', 1),
            ('Engineer',           2),
            ('Staff',              2),
            ('Senior Engineer',    3),
            ('Senior Staff',       3),
            ('Technique Leader',   4),
            ('Manager',            5)
    ),
    title_transitions AS (
        SELECT
            t.emp_no,
            t.title AS prev_title,
            LEAD(t.title)     OVER w AS next_title,
            LEAD(t.from_date) OVER w AS next_from_date
        FROM public.title t
        WHERE t.emp_no IN (
            SELECT emp_no
            FROM dept_history
            WHERE to_date   >= :window_start
              AND from_date <= :window_end
        )
        WINDOW w AS (
            PARTITION BY t.emp_no
            ORDER BY t.from_date, t.to_date NULLS LAST
        )
    ),
    promotions_by_month AS (
        SELECT
            date_trunc('month', tt.next_from_date)::date AS month_start,
            COUNT(*) AS cnt
        FROM title_transitions tt
        LEFT JOIN title_lvl pr ON pr.title = tt.prev_title
        LEFT JOIN title_lvl nr ON nr.title = tt.next_title
        WHERE tt.next_from_date >= :window_start
          AND tt.next_from_date <= :window_end
          AND COALESCE(nr.lvl, 0) > COALESCE(pr.lvl, 0)
          AND EXISTS (
              SELECT 1
              FROM dept_history de
              WHERE de.emp_no = tt.emp_no
                AND de.from_date <= tt.next_from_date
                AND de.to_date   >  tt.next_from_date
          )
        GROUP BY 1
    )
    SELECT
        m.month_start,
        COALESCE(hc.headcount,    0)       AS headcount,
        COALESCE(l.transfers_out, 0)::int  AS transfers_out,
        COALESCE(j.transfers_in,  0)::int  AS transfers_in,
        COALESCE(l.layoffs,       0)::int  AS layoffs,
        COALESCE(p.cnt,           0)::int  AS promotions,
        COALESCE(j.hires,         0)::int  AS hires
    FROM months m
    LEFT JOIN headcount_by_month  hc ON hc.month_start = m.month_start
    LEFT JOIN leavers_by_month    l  ON l.month_start  = m.month_start
    LEFT JOIN joiners_by_month    j  ON j.month_start  = m.month_start
    LEFT JOIN promotions_by_month p  ON p.month_start  = m.month_start
    ORDER BY m.month_start
""")
from __future__ import annotations

from datetime import date
from typing import List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.constants import PG_INT_MAX


class EmployeeBase(BaseModel):
    """Fields common to both the Full and List shapes."""
    id: int
    birth_date: date
    first_name: str
    last_name: str
    hire_date: date
    
    
class EmployeeFull(EmployeeBase):
    """Full employee row (used by GET /employee/{id})."""
    gender: str


class EmployeeList(EmployeeBase):
    """Row shape used by list/search endpoints."""
    title: Optional[str] = None
    dept_name: Optional[str] = None
    salary: Optional[int] = None


class DepartmentEmployee(BaseModel):
    department_id: str
    dept_name: str
    from_date: date
    to_date: date


class DepartmentManager(BaseModel):
    department_id: str
    dept_name: str
    from_date: date
    to_date: date


class Salary(BaseModel):
    amount: int
    from_date: date
    to_date: date


class Title(BaseModel):
    title: str
    from_date: date
    # Nullable in the schema; kept required-but-nullable here so a missing
    # key still fails validation while a null value is accepted.
    to_date: date | None


class EmployeeResponse(BaseModel):
    employee: EmployeeFull
    departments: List[DepartmentEmployee]
    manager_roles: List[DepartmentManager]
    salaries: List[Salary]
    titles: List[Title]


class ActiveEmployeeCount(BaseModel):
    active_employees: int


class EmployeeListResponse(BaseModel):
    page: int
    rows_per_page: int
    total_rows: int
    total_pages: int
    has_next: bool
    has_prev: bool
    data: List[EmployeeList]


class Department(BaseModel):
    id: str
    dept_name: str


class DateRange(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    from_: Optional[date] = Field(None, alias="from")
    to: Optional[date] = None

    @model_validator(mode="after")
    def _check(self):
        if self.from_ and self.to and self.from_ > self.to:
            raise ValueError("'from' must be <= 'to'")
        return self


class SalaryRange(BaseModel):
    # Bounded to the range of the INTEGER salary.amount column.
    min: Optional[int] = Field(None, ge=-PG_INT_MAX - 1, le=PG_INT_MAX)
    max: Optional[int] = Field(None, ge=-PG_INT_MAX - 1, le=PG_INT_MAX)

    @model_validator(mode="after")
    def _check(self):
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError("'min' must be <= 'max'")
        return self


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: Optional[str] = None
    active: bool = True

    departments: Optional[List[str]] = None
    titles: Optional[List[str]] = None

    birth_date: Optional[DateRange] = None
    hire_date: Optional[DateRange] = None
    salary: Optional[SalaryRange] = None

    group_by: List[Tuple[Literal["department", "title"], Literal["asc", "desc"]]] = Field(default_factory=list)
    sort_by: Literal["id", "birth_date", "first_name", "last_name", "hire_date", "salary"] = "id"
    sort_dir: Literal["asc", "desc"] = "asc"

    page: int = Field(1, ge=1)
    rows_per_page: int = Field(100, ge=1, le=100)

    @field_validator("group_by")
    @classmethod
    def _validate_group_by(cls, v):
        fields = [pair[0] for pair in v]
        if len(fields) != len(set(fields)):
            raise ValueError("group_by cannot contain duplicate fields")
        return v


class ManagerRef(BaseModel):
    id: int
    name: str


class DepartmentOverview(BaseModel):
    id: str
    dept_name: str
    employee_count: int
    total_salary: int
    average_salary: Optional[float]
    managers: List[ManagerRef]
    

class DateWindow(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    from_: date = Field(alias="from")
    to: date


class MonthlyData(BaseModel):
    month: str          # "YYYY-MM"
    budget: float       # payday (5th) salary expense for this month
    headcount: int      # employees in dept on the 1st of this month
    transfers_out: int  # left dept this month, latest title still active
    transfers_in: int   # joined dept this month, hired before that
    layoffs: int        # left dept this month, latest title ended
    hires: int          # relevant employees hired this month
    promotions: int     # title-rank upgrades this month, while in this dept


class DepartmentMetrics(BaseModel):
    department_id: str
    dept_name: str
    as_of: date
    window: DateWindow
    data: list[MonthlyData]   # 12 rows, oldest → newest
from __future__ import annotations

from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """All tables live in the `public` schema.

    Python attribute names are independent of column names, so queries and
    API responses keep using `id` / `employee_id` / `department_id`.
    """
    __table_args__ = {"schema": "public"}  # overridden per model


class Department(Base):
    __tablename__ = "department"
    __table_args__ = {"schema": "public"}

    id: Mapped[str] = mapped_column("dept_no", Text, primary_key=True)
    dept_name: Mapped[str] = mapped_column(Text, nullable=False)


class Employee(Base):
    __tablename__ = "employee"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column("emp_no", Integer, primary_key=True)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    first_name: Mapped[str] = mapped_column(Text, nullable=False)
    last_name: Mapped[str] = mapped_column(Text, nullable=False)
    gender: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    hire_date: Mapped[date] = mapped_column(Date, nullable=False)


class DepartmentEmployee(Base):
    __tablename__ = "dept_emp"
    __table_args__ = {"schema": "public"}

    employee_id: Mapped[int] = mapped_column(
        "emp_no", Integer, ForeignKey("public.employee.emp_no"), primary_key=True
    )
    department_id: Mapped[str] = mapped_column(
        "dept_no", Text, ForeignKey("public.department.dept_no"), primary_key=True
    )
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date] = mapped_column(Date, nullable=False)


class DepartmentManager(Base):
    __tablename__ = "dept_manager"
    __table_args__ = {"schema": "public"}

    employee_id: Mapped[int] = mapped_column(
        "emp_no", Integer, ForeignKey("public.employee.emp_no"), primary_key=True
    )
    department_id: Mapped[str] = mapped_column(
        "dept_no", Text, ForeignKey("public.department.dept_no"), primary_key=True
    )
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date] = mapped_column(Date, nullable=False)


class Salary(Base):
    __tablename__ = "salary"
    __table_args__ = {"schema": "public"}

    employee_id: Mapped[int] = mapped_column(
        "emp_no", Integer, ForeignKey("public.employee.emp_no"), primary_key=True
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    from_date: Mapped[date] = mapped_column(Date, primary_key=True)
    to_date: Mapped[date] = mapped_column(Date, nullable=False)


class Title(Base):
    __tablename__ = "title"
    __table_args__ = {"schema": "public"}

    employee_id: Mapped[int] = mapped_column(
        "emp_no", Integer, ForeignKey("public.employee.emp_no"), primary_key=True
    )
    title: Mapped[str] = mapped_column(Text, primary_key=True)
    from_date: Mapped[date] = mapped_column(Date, primary_key=True)
    to_date: Mapped[date | None] = mapped_column(Date, nullable=True)
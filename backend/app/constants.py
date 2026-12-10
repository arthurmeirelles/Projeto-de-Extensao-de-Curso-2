from datetime import date

# The canonical "infinity date" sentinel from the MySQL employees sample DB.
# PostgreSQL would also accept 'infinity'::date, but we preserve the original
# convention so the schema stays compatible with the reference dataset.
INFINITY_DATE = date(9999, 1, 1)

# Largest value of a PostgreSQL INTEGER (emp_no, salary.amount).
PG_INT_MAX = 2**31 - 1

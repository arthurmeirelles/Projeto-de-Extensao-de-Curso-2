import pytest

pytestmark = pytest.mark.integration


async def test_employee_10001(client):
    r = await client.get("/employee/10001")
    assert r.status_code == 200
    data = r.json()
    assert data["employee"]["first_name"] == "Georgi"
    assert data["employee"]["last_name"] == "Facello"
    assert len(data["titles"]) > 0


async def test_employee_not_found(client):
    r = await client.get("/employee/999999")
    assert r.status_code == 404


async def test_departments(client):
    r = await client.get("/departments")
    assert r.status_code == 200
    assert len(r.json()) == 9


async def test_departments_overview(client):
    r = await client.get("/departments/overview")
    assert r.status_code == 200
    for dept in r.json():
        assert "employee_count" in dept
        assert isinstance(dept["managers"], list)


async def test_search_default(client):
    r = await client.post("/employees/search", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["total_rows"] > 0
    assert body["page"] == 1


async def test_search_no_match(client):
    r = await client.post("/employees/search", json={"q": "zzzzzzz"})
    assert r.status_code == 200
    assert r.json()["total_rows"] == 0
    assert r.json()["data"] == []
    
    
async def test_department_metrics(client):
    r = await client.get("/department/d001?as_of=2026-12-04")
    assert r.status_code == 200
    body = r.json()
    assert body["department_id"] == "d001"
    assert body["window"]["from"] == "2025-10-01"
    assert body["window"]["to"] == "2026-09-30"
    assert [row["month"] for row in body["data"]] == [
        "2025-10", "2025-11", "2025-12",
        "2026-01", "2026-02", "2026-03",
        "2026-04", "2026-05", "2026-06",
        "2026-07", "2026-08", "2026-09",
    ]


async def test_department_metrics_monthly_shape(client):
    r = await client.get("/department/d005?as_of=2020-06-15")
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data) == 12
    assert [row["month"] for row in data] == [
        "2019-04", "2019-05", "2019-06",
        "2019-07", "2019-08", "2019-09",
        "2019-10", "2019-11", "2019-12",
        "2020-01", "2020-02", "2020-03",
    ]
    for row in data:
        assert set(row) == {
            "month", "budget", "headcount",
            "transfers_in", "transfers_out",
            "layoffs", "hires", "promotions",
        }
        assert row["headcount"] >= 0
        assert row["budget"] >= 0.0
        assert row["transfers_in"] >= 0
        assert row["transfers_out"] >= 0
        assert row["layoffs"] >= 0
        assert row["hires"] >= 0
        assert row["promotions"] >= 0
    # Development was staffed in this period.
    assert sum(row["headcount"] for row in data) > 0
    # Budget is non-zero on payday months where the dept had staff.
    assert sum(row["budget"] for row in data) > 0


async def test_department_metrics_no_activity(client):
    # Window before any hire in the sample data → 12 zeroed monthly rows.
    r = await client.get("/department/d001?as_of=1900-01-01")
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data) == 12
    for row in data:
        assert row["budget"] == 0.0
        assert row["headcount"] == 0
        assert row["transfers_out"] == 0
        assert row["transfers_in"] == 0
        assert row["layoffs"] == 0
        assert row["promotions"] == 0
        assert row["hires"] == 0
    
    
async def test_department_metrics_not_found(client):
    r = await client.get("/department/zzzz")
    assert r.status_code == 404


async def test_department_metrics_default_as_of(client):
    r = await client.get("/department/d001")
    assert r.status_code == 200
    assert r.json()["as_of"]  # ISO date returned


async def test_active_employee_count(client):
    r = await client.get("/employees")
    assert r.status_code == 200
    count = r.json()["active_employees"]
    assert count > 0
    search = await client.post("/employees/search", json={})
    assert count == search.json()["total_rows"]

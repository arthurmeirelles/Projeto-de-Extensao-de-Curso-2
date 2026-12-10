async def test_invalid_sort_by(client):
    r = await client.post("/employees/search", json={"sort_by": "not_a_column"})
    assert r.status_code == 422


async def test_invalid_group_by_field(client):
    r = await client.post("/employees/search", json={
        "group_by": [["not_a_field", "asc"]]
    })
    assert r.status_code == 422


async def test_duplicate_group_by(client):
    r = await client.post("/employees/search", json={
        "group_by": [["department", "asc"], ["department", "desc"]]
    })
    assert r.status_code == 422


async def test_bad_date_range(client):
    r = await client.post("/employees/search", json={
        "birth_date": {"from": "2000-01-01", "to": "1990-01-01"}
    })
    assert r.status_code == 422


async def test_bad_salary_range(client):
    r = await client.post("/employees/search", json={
        "salary": {"min": 100, "max": 50}
    })
    assert r.status_code == 422


async def test_unknown_field_rejected(client):
    r = await client.post("/employees/search", json={"bogus_field": 1})
    assert r.status_code == 422
    
    
async def test_department_metrics_invalid_as_of(client):
    r = await client.get("/department/d001?as_of=not-a-date")
    assert r.status_code == 422
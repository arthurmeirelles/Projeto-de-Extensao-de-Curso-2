import pytest

from app.dependencies import get_db
from app.main import app


@pytest.fixture
def override_db():
    """Temporarily override get_db; restore afterwards."""
    original = dict(app.dependency_overrides)

    def apply(dep):
        app.dependency_overrides[get_db] = dep

    yield apply
    app.dependency_overrides = original


async def test_broken_session_returns_500_with_clean_message(client, override_db):
    """This is the check-#6 test we deferred from step 1.

    A DB failure mid-request must produce 500 with a generic message —
    no DB internals leaked to the client.
    """
    class BrokenSession:
        async def execute(self, *args, **kwargs):
            raise RuntimeError("simulated DB failure")

    async def broken_get_db():
        yield BrokenSession()

    override_db(broken_get_db)

    r = await client.post("/employees/search", json={})
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal server error"}
    # Assert no DB internals leaked:
    assert "simulated" not in r.text
    assert "RuntimeError" not in r.text


async def test_broken_dependency_returns_500(client, override_db):
    async def broken_get_db():
        raise RuntimeError("dependency failure")
        yield  # unreachable

    override_db(broken_get_db)

    r = await client.post("/employees/search", json={})
    assert r.status_code == 500


async def test_active_count_broken_session_returns_500(client, override_db):
    class BrokenSession:
        async def execute(self, *args, **kwargs):
            raise RuntimeError("simulated DB failure")

    async def broken_get_db():
        yield BrokenSession()

    override_db(broken_get_db)

    r = await client.get("/employees")
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal server error"}

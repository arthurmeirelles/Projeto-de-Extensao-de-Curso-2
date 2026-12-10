import pytest
from httpx import ASGITransport, AsyncClient

from app.db import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
async def _dispose_engine_after_tests():
    """Close the asyncpg pool before the loop tears down.

    Without this, connections are left open when the session loop closes,
    which triggers the same 'Event loop is closed' spam during teardown.
    """
    yield
    await engine.dispose()


@pytest.fixture
async def client():
    """HTTP client bound to the ASGI app, without triggering lifespan.

    ASGITransport does NOT run lifespan, so this fixture works even when
    PostgreSQL isn't running — which is what the no-DB tests rely on.
    """
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.core.db import get_session
from app.main import app


class FakeResult:
    def scalar_one(self) -> int:
        return 1


class FakeSession:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    async def execute(self, *_args: object) -> FakeResult:
        if self.fail:
            raise ConnectionError("db down")
        return FakeResult()


def use_session(session: FakeSession) -> None:
    async def override() -> FakeSession:
        return session

    app.dependency_overrides[get_session] = override


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_root_returns_app_info(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"app": "lifeline", "env": "test"}


def test_health_ok_when_db_answers(client: TestClient) -> None:
    use_session(FakeSession())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_health_503_when_db_fails(client: TestClient) -> None:
    use_session(FakeSession(fail=True))
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "db": "error"}

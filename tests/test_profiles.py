import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.db import get_session
from app.main import app
from app.models.profile import Profile
from app.repositories import profile as profile_repo

PAYLOAD = {
    "display_name": "Ayşe",
    "city": "Izmir",
    "occupation": "nurse",
    "living_situation": "lives with a flatmate",
    "interests": ["running", "cooking"],
    "goal": "speak confidently with foreign patients",
}


class FakeSession:
    async def commit(self) -> None:
        pass


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    store: dict[uuid.UUID, Profile] = {}

    async def fake_create(_session: object, data: dict[str, Any]) -> Profile:
        profile = Profile(**data, id=uuid.uuid4(), level="b1", created_at=datetime.now(UTC))
        store[profile.id] = profile
        return profile

    async def fake_get(_session: object, profile_id: uuid.UUID) -> Profile | None:
        return store.get(profile_id)

    async def fake_session() -> FakeSession:
        return FakeSession()

    monkeypatch.setattr(profile_repo, "create", fake_create)
    monkeypatch.setattr(profile_repo, "get", fake_get)
    app.dependency_overrides[get_session] = fake_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_create_then_read_profile(client: TestClient) -> None:
    created = client.post("/profiles", json=PAYLOAD)
    assert created.status_code == 201
    body = created.json()
    assert body["level"] == "b1"
    assert body["interests"] == ["running", "cooking"]

    fetched = client.get(f"/profiles/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == body


def test_unknown_profile_returns_404(client: TestClient) -> None:
    response = client.get(f"/profiles/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "profile not found"}


def test_blank_fields_are_rejected(client: TestClient) -> None:
    response = client.post("/profiles", json={**PAYLOAD, "city": "   "})
    assert response.status_code == 422

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.access import install_access_code
from app.core.config import get_settings


def make_client(code: str | None) -> TestClient:
    app = FastAPI()

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/chapters")
    async def chapters() -> list[int]:
        return [1]

    settings = get_settings().model_copy(
        update={"demo_access_code": SecretStr(code) if code else None}
    )
    install_access_code(app, settings)
    return TestClient(app)


def test_no_code_configured_means_open() -> None:
    assert make_client(None).get("/chapters").status_code == 200


def test_code_required_except_public_paths() -> None:
    client = make_client("s3cret")
    assert client.get("/health").status_code == 200
    assert client.get("/chapters").status_code == 401
    assert client.get("/chapters", headers={"x-access-code": "wrong"}).status_code == 401
    assert client.get("/chapters", headers={"x-access-code": "s3cret"}).json() == [1]

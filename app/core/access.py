"""Demo access code: a shared secret that keeps strangers from spending the llm budget.

Not user auth (that comes with supabase auth later). When DEMO_ACCESS_CODE is set, every
request except the public probes must carry the same value in the `x-access-code` header.
"""

import hmac

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.config import Settings

PUBLIC_PATHS = frozenset({"/", "/health"})
HEADER = "x-access-code"


def install_access_code(app: FastAPI, settings: Settings) -> None:
    if settings.demo_access_code is None:
        return
    expected = settings.demo_access_code.get_secret_value().encode()

    @app.middleware("http")
    async def require_access_code(request: Request, call_next):  # noqa: ANN001, ANN202
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)
        given = request.headers.get(HEADER, "").encode()
        if not hmac.compare_digest(given, expected):  # constant time: no timing leaks
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "access code required"},
            )
        return await call_next(request)

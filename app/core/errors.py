from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.ai.llm.types import LLMError


class NotFoundError(Exception):
    """Raised by services when an entity does not exist; mapped to http 404."""

    def __init__(self, entity: str, entity_id: object) -> None:
        super().__init__(f"{entity} {entity_id} not found")
        self.entity = entity


class ConflictError(Exception):
    """The request is valid but not allowed in the current state; mapped to http 409."""


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ConflictError)
    async def conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})

    @app.exception_handler(LLMError)
    async def llm_failed(_: Request, exc: LLMError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_502_BAD_GATEWAY, content={"detail": str(exc)})

    @app.exception_handler(NotFoundError)
    async def not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND, content={"detail": f"{exc.entity} not found"}
        )

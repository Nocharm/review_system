"""FastAPI 앱 진입점."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.collaboration import router as collaboration_router
from app.api.documents import router as documents_router
from app.api.export import router as export_router
from app.api.suggestions import router as suggestions_router
from app.api.workflow import router as workflow_router
from app.db import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    create_db_and_tables()
    yield


app = FastAPI(title="review_system", lifespan=lifespan)
app.include_router(documents_router)
app.include_router(collaboration_router)
app.include_router(suggestions_router)
app.include_router(workflow_router)
app.include_router(export_router)


@app.get("/health")
def get_health() -> dict[str, str]:
    return {"status": "ok"}

from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.cases import router as cases_router
from backend.storage.database import init_database
from backend.api.knowledge import (
    router as knowledge_router,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="Pratica API",
    description="Human-centered administrative AI agent",
    version="0.1.0",
    lifespan=lifespan,
)


app.include_router(
    cases_router,
    prefix="/api",
)
app.include_router(
    knowledge_router,
    prefix="/api",
)

@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "pratica",
        "version": "0.1.0",
    }
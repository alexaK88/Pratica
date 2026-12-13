from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pathlib import Path
from backend.core.release import VERSION, RELEASE, RELEASE_ID
import hashlib

from backend.api.cases import router as cases_router
from backend.storage.database import init_database
from backend.api.knowledge import (
    router as knowledge_router,
)
from backend.api.documents import (
    router as documents_router,
)

from backend.api.correspondence import (
    router as correspondence_router,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    try:
        yield
    finally:
        from backend.autopilot.gateway import close
        close()


app = FastAPI(
    title="Pratica API",
    description="Human-centered administrative AI agent",
    version=VERSION,
    lifespan=lifespan,
)

from backend.navigator.router import install_navigator
install_navigator(app)  # Pratica Navigator

from backend.connect.router import install_connect
install_connect(app)  # Pratica Connect

from backend.core.demo_middleware import install_demo_protection
install_demo_protection(app)

from backend.navigator.workspace import install_workspace
install_workspace(app)

from backend.navigator.forms import install_forms
install_forms(app)

from backend.navigator.inbox import install_inbox
install_inbox(app)

from backend.autopilot.router import install_autopilot
install_autopilot(app)


app.include_router(
    cases_router,
    prefix="/api",
)
app.include_router(
    knowledge_router,
    prefix="/api",
)

app.include_router(
    documents_router,
    prefix="/api"
)

app.include_router(
    correspondence_router,
    prefix="/api"
)

def frontend_build_id():
    try:
        return hashlib.sha256((FRONTEND_DIST / "index.html").read_bytes()).hexdigest()[:12]
    except OSError:
        return None

@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "pratica",
        "version": VERSION,
        "release": RELEASE,
        "release_id": RELEASE_ID,
        "frontend_build": frontend_build_id(),
    }

# ============================================================
# Frontend production build
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


if (FRONTEND_DIST / "index.html").is_file():

    @app.get("/", include_in_schema=False)
    @app.get("/cases", include_in_schema=False)
    @app.get("/workspace/{case_id}", include_in_schema=False)
    @app.get("/professional", include_in_schema=False)
    @app.get("/cases/{case_id}", include_in_schema=False)
    def serve_frontend(case_id: str | None = None):

        return FileResponse(
            FRONTEND_DIST / "index.html",
            headers={
                "Cache-Control": "no-cache",
            },
        )

    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIST),
        name="frontend",
    )
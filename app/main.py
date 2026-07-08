import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.auth.router import router as auth_router
from app.config import get_settings
from app.dashboard.router import router as dashboard_router
from app.database import Base, engine
from app.submissions.router import router as submissions_router
from app.widgets.router import router as widgets_router

# Import models so their tables are registered on Base.metadata before create_all.
import app.models  # noqa: F401

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Embeddable Widget & Lead-Capture Platform",
    description=(
        "A multi-tenant platform for creating embeddable signup/lead-capture "
        "widgets, collecting submissions, and viewing dashboard statistics."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(widgets_router)
app.include_router(submissions_router)
app.include_router(dashboard_router)

_STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.isdir(_STATIC_DIR):
    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")


@app.get("/", tags=["health"])
def root():
    return {
        "status": "ok",
        "service": "Embeddable Widget & Lead-Capture Platform",
        "docs": "/docs",
    }


@app.get("/health", tags=["health"])
def health():
    return {"status": "healthy"}

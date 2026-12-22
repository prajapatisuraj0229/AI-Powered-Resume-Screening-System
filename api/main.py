"""FastAPI application entrypoint for AI Resume Screening System."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import router
from src import __version__
from src.config import get_settings
from src.utils.logging_config import get_logger

settings = get_settings()
logger = get_logger(__name__, settings.log_level)

app = FastAPI(
    title="AI Resume Screening System API",
    description=(
        "Semantic resume and job description matching platform with PII-redacted NLP extraction, "
        "configurable hybrid scoring, LangGraph workflow, and session-isolated FAISS RAG. "
        "Designed exclusively for human-in-the-loop review."
    ),
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        f"http://127.0.0.1:{settings.streamlit_port}",
        f"http://localhost:{settings.streamlit_port}",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled API error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "detail": "An unexpected error occurred while processing the request.",
            "status_code": 500,
        },
    )


app.include_router(router, prefix="/api/v1")


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    return {
        "service": "AI Resume Screening System",
        "version": __version__,
        "docs": "/docs",
        "health": "/api/v1/health",
    }

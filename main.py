import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.routing import APIRoute
from sqlalchemy import text

from echo_api import echo_router
from header_api import header_router
from mirror_api import mirror_router
from mirror_db import engine, init_db
from query_api import query_router

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL)
logging.getLogger("uvicorn").setLevel(LOG_LEVEL)
logger = logging.getLogger(__name__)

LLMS_TXT = Path(__file__).resolve().parent / "llms.txt"


def generate_unique_id(route: APIRoute) -> str:
    """Generate unique operation IDs including the HTTP method."""
    return f"{route.name}_{next(iter(route.methods or [])).lower()}"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title="Mirror Echo API",
    version="v1",
    docs_url="/swagger-ui",
    redoc_url="/redoc",
    lifespan=lifespan,
    generate_unique_id_function=generate_unique_id
)

# Register routers
app.include_router(header_router)
app.include_router(query_router)
app.include_router(echo_router)
app.include_router(mirror_router)


@app.get("/", response_class=HTMLResponse)
async def info_page():
    """Application information page."""
    return """
    <html>
    <body style="background-color:#121212; color:#e0e0e0; font-family:sans-serif;">
    <h3 style="color:#bb86fc;">Application Information</h3>
    <p><strong>OpenAPI URL:</strong> <a href="/swagger-ui" style="color:#BB86FC;">/swagger-ui</a></p>
    </body>
    </html>
    """


@app.get("/llms.txt", include_in_schema=False)
async def llms_txt():
    """Service description for LLMs (llmstxt.org)."""
    return PlainTextResponse(LLMS_TXT.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8")


@app.get("/health")
async def health():
    """Liveness Probe: checks if the application is running."""
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    """Readiness Probe: checks application and database connectivity."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception:  # readiness probe must report any DB failure, not just known ones
        # Details only to the log; the response must not expose paths or driver errors.
        logger.exception("Readiness check failed")
        return JSONResponse(content={"status": "not ready"}, status_code=500)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=4500)

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.dependencies import lifespan_state
from app.ratelimit import RateLimitMiddleware
from app.routes import api, stream, web


@asynccontextmanager
async def lifespan(app: FastAPI):
    state = await lifespan_state()
    app.state.db = state["db"]
    app.state.storage = state["storage"]
    app.state.levels = state["levels"]
    yield
    if app.state.db:
        app.state.db.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="DirtyRAG",
        description="A deliberately vulnerable RAG application",
        version="0.1.0",
        lifespan=lifespan,
    )

    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # Rate limiting per IP per minute
    # More specific patterns checked first (longest match wins)
    app.add_middleware(RateLimitMiddleware, limits={
        "/query": 10,            # Query endpoints: 10/min
        "/stream": 10,           # SSE stream: 10/min
        "/verify": 30,           # Verify endpoint: 30/min
        "/ingest": 10,           # Ingest endpoint: 10/min
    })

    app.include_router(api.router, prefix="/api")
    app.include_router(stream.router, prefix="/api")
    app.include_router(web.router)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()

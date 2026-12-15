from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.storage.database import init_database


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_database()
    yield


app = FastAPI(
    title="Enterprise Agentic AI Knowledge Assistant",
    version="2.0.0",
    description=(
        "Secure enterprise RAG API using FastAPI, LangGraph, PostgreSQL, "
        "ChromaDB, RBAC, guardrails, and auditable query execution."
    ),
    lifespan=lifespan,
)

app.include_router(router)
static_path = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(static_path / "index.html")

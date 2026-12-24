"""FastAPI Application Entrypoint for OntoBI Studio (Ontology Prototype V1)."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import PROJECT_ROOT
from app.core.domain_registry import domain_registry
from app.core.retriever import ontology_retriever

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Pre-warm embedding caches for all registered domain packs (cached on disk after first run)
    async def _warm_all():
        for dom in domain_registry.list_domains():
            try:
                await ontology_retriever.ensure_indexed(domain_registry.get(dom["id"]))
            except Exception as exc:
                print(f"[warmup] Warning indexing {dom['id']}: {exc}")

    asyncio.create_task(_warm_all())
    yield


app = FastAPI(
    title="OntoBI Studio — Enterprise Ontology & AI-for-BI Prototype",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

if FRONTEND_DIST.exists() and (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        target = FRONTEND_DIST / full_path
        if full_path and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))

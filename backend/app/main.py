import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import Base, SessionLocal, engine
from .routers import auth, cases, chain, conflicts, documents, reports, verification
from .seed import seed
from .storage import get_storage

log = logging.getLogger("terraledger")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # hackathon scope: no migrations
    try:
        get_storage().ensure_bucket()
    except Exception as e:  # keep API up even if MinIO is still starting
        log.warning("object storage not ready: %s", e)
    if settings.seed_on_startup:
        with SessionLocal() as db:
            seed(db)
    yield


app = FastAPI(title="TerraLedger Backend", version="0.3.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok", "service": "terraledger-backend"}


for r in (auth.router, cases.router, documents.router, chain.router, conflicts.router, verification.router, reports.router):
    app.include_router(r)

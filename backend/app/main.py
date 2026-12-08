import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from .config import get_settings
from .db import Base, engine, SessionLocal
from .errors import validation_handler
from .routers import auth, public, reports, assignments, teams, mapdash, notifications, admin

log = logging.getLogger("openrescue")


def init_db():
    Base.metadata.create_all(engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


s = get_settings()
app = FastAPI(title="OpenRescue API", version="1.0.0", lifespan=lifespan,
              description="API de coordination d'urgence – OpenRescue. Outil d'appui : ne remplace pas les numéros officiels.",
              docs_url=None if s.is_prod else "/docs", redoc_url=None, openapi_url=None if s.is_prod else "/openapi.json")
app.add_exception_handler(RequestValidationError, validation_handler)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in s.cors_origins.split(",") if o.strip()],
                   allow_methods=["*"], allow_headers=["*"], allow_credentials=False)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault("Cache-Control", "no-store")
    return resp


API = "/api/v1"
for r in (auth, public, reports, assignments, teams, mapdash, notifications, admin):
    app.include_router(r.router, prefix=API)


@app.get("/health", tags=["ops"])
def health():
    """Sonde de supervision / page d'état (§13.1)."""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ok", "version": app.version}
    except Exception:
        return {"status": "degraded"}

"""Erreurs normalisées : {"detail": {"code": "...", "params": {...}}}.
Le frontend traduit le code (FR/EN) ; l'API reste indépendante de la langue."""
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError


def err(status: int, code: str, **params) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "params": params})


async def validation_handler(request: Request, exc: RequestValidationError):
    fields = [{"field": ".".join(str(p) for p in e["loc"] if p not in ("body", "query")), "type": e["type"]}
              for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": {"code": "validation_error", "params": {}, "fields": fields}})

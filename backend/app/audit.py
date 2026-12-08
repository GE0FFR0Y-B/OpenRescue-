import hashlib, json
from sqlalchemy.orm import Session
from sqlalchemy import select
from .models import AuditLog
from .db import utcnow


def _digest(prev: str, e: AuditLog) -> str:
    payload = json.dumps([prev, e.created_at.isoformat(), e.user_id, e.username, e.action, e.resource,
                          e.result, e.meta, e.ip], sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def log(db: Session, user, action: str, resource: str = "", result: str = "ok", ip: str = "", username: str = "", **meta):
    """Ajoute une entrée chaînée. N'enregistre que des métadonnées minimisées (RG-07)."""
    last = db.execute(select(AuditLog.hash).order_by(AuditLog.id.desc()).limit(1)).scalar() or ""
    e = AuditLog(created_at=utcnow(), user_id=getattr(user, "id", None), username=getattr(user, "username", username),
                 action=action, resource=resource, result=result, ip=ip, meta=json.dumps(meta, default=str, sort_keys=True),
                 prev_hash=last)
    e.hash = _digest(last, e)
    db.add(e)
    db.flush()
    return e


def verify_chain(db: Session) -> dict:
    prev, count = "", 0
    for e in db.execute(select(AuditLog).order_by(AuditLog.id)).scalars():
        if e.prev_hash != prev or e.hash != _digest(prev, e):
            return {"ok": False, "broken_at": e.id, "checked": count}
        prev, count = e.hash, count + 1
    return {"ok": True, "checked": count}

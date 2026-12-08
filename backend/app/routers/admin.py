"""Administration (§7.8) : comptes, rôles, référentiels, paramètres, audit, conservation."""
import json
from datetime import timedelta
from pathlib import Path
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from .. import audit, settings_store, services
from ..config import get_settings
from ..db import get_db, utcnow
from ..deps import require, client_ip
from ..errors import err
from ..models import User, Category, Zone, AuditLog, SessionRow, Report, Outbox, Team
from ..rules import ROLES, PRIORITIES, has
from ..security import hash_password, validate_password, verify_password
from .auth import user_out

router = APIRouter(prefix="/admin", tags=["admin"])


def _confirm(admin: User, password: str):
    """Toute modification de privilège est re-confirmée par mot de passe puis auditée (US-09)."""
    if not verify_password(password, admin.password_hash):
        raise err(401, "invalid_credentials")


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    display_name: str = Field(min_length=1, max_length=120)
    role: str
    team_id: str | None = None
    password: str
    lang: str = Field("fr", pattern="^(fr|en)$")
    confirm_password: str


@router.get("/users")
def users(admin: User = Depends(require("admin.users")), db: Session = Depends(get_db)):
    return [{**user_out(u), "active": u.active, "locked": bool(u.locked_until and u.locked_until > utcnow()),
             "team_name": u.team.name if u.team else None} for u in db.execute(select(User).order_by(User.username)).scalars()]


@router.post("/users", status_code=201)
def create_user(body: UserIn, request: Request, admin: User = Depends(require("admin.users")), db: Session = Depends(get_db)):
    _confirm(admin, body.confirm_password)
    if body.role not in ROLES:
        raise err(422, "invalid_role")
    if body.role in ("team_leader", "team_member") and not body.team_id:
        raise err(422, "team_required")
    validate_password(body.password)
    uname = body.username.strip().lower()
    if db.execute(select(User).where(User.username == uname)).first():
        raise err(409, "username_taken")
    u = User(username=uname, display_name=body.display_name, role=body.role, team_id=body.team_id, lang=body.lang,
             password_hash=hash_password(body.password), must_change_password=True)
    db.add(u); db.flush()
    audit.log(db, admin, "admin.user_create", resource=uname, ip=client_ip(request), role=body.role); db.commit()
    return user_out(u)


class UserPatch(BaseModel):
    display_name: str | None = None
    role: str | None = None
    team_id: str | None = None
    active: bool | None = None
    confirm_password: str


@router.patch("/users/{uid}")
def patch_user(uid: str, body: UserPatch, request: Request, admin: User = Depends(require("admin.users")), db: Session = Depends(get_db)):
    _confirm(admin, body.confirm_password)
    u = db.get(User, uid)
    if not u:
        raise err(404, "not_found")
    if u.id == admin.id and (body.active is False or (body.role and body.role != "admin")):
        raise err(409, "cannot_demote_self")
    data = body.model_dump(exclude_unset=True, exclude={"confirm_password"})
    if "role" in data and data["role"] not in ROLES:
        raise err(422, "invalid_role")
    for k, v in data.items():
        setattr(u, k, v)
    if data.get("active") is False or "role" in data:  # T08 : session révoquée, connexion bloquée
        u.token_version += 1
        for s in db.execute(select(SessionRow).where(SessionRow.user_id == u.id, SessionRow.revoked.is_(False))).scalars():
            s.revoked = True
    audit.log(db, admin, "admin.user_update", resource=u.username, ip=client_ip(request), changes=sorted(data)); db.commit()
    return user_out(u)


class ConfirmIn(BaseModel):
    confirm_password: str


@router.post("/users/{uid}/unlock")
def unlock(uid: str, body: ConfirmIn, admin: User = Depends(require("admin.users")), db: Session = Depends(get_db)):
    _confirm(admin, body.confirm_password)
    u = db.get(User, uid)
    if not u:
        raise err(404, "not_found")
    u.locked_until, u.failed_attempts = None, 0
    audit.log(db, admin, "admin.user_unlock", resource=u.username); db.commit()
    return {"ok": True}


@router.post("/users/{uid}/revoke-sessions")
def revoke_sessions(uid: str, body: ConfirmIn, admin: User = Depends(require("admin.users")), db: Session = Depends(get_db)):
    _confirm(admin, body.confirm_password)
    u = db.get(User, uid)
    if not u:
        raise err(404, "not_found")
    u.token_version += 1
    audit.log(db, admin, "admin.sessions_revoke", resource=u.username); db.commit()
    return {"ok": True}


@router.post("/users/{uid}/reset-mfa")
def reset_mfa(uid: str, body: ConfirmIn, admin: User = Depends(require("admin.users")), db: Session = Depends(get_db)):
    _confirm(admin, body.confirm_password)
    u = db.get(User, uid)
    if not u:
        raise err(404, "not_found")
    u.mfa_enabled, u.mfa_secret, u.token_version = False, None, u.token_version + 1
    audit.log(db, admin, "admin.mfa_reset", resource=u.username); db.commit()
    return {"ok": True}


# ---- référentiels ----
class CategoryIn(BaseModel):
    code: str = Field(pattern="^[a-z0-9_]{2,40}$")
    label_fr: str = Field(min_length=1, max_length=120)
    label_en: str = Field(min_length=1, max_length=120)
    default_priority: str = "P3"
    active: bool = True


@router.get("/categories")
def categories(admin: User = Depends(require("admin.reference")), db: Session = Depends(get_db)):
    return [{"id": c.id, "code": c.code, "label_fr": c.label_fr, "label_en": c.label_en,
             "default_priority": c.default_priority, "active": c.active} for c in db.execute(select(Category).order_by(Category.code)).scalars()]


@router.post("/categories", status_code=201)
def create_category(body: CategoryIn, admin: User = Depends(require("admin.reference")), db: Session = Depends(get_db)):
    if body.default_priority not in PRIORITIES:
        raise err(422, "invalid_priority")
    if db.execute(select(Category).where(Category.code == body.code)).first():
        raise err(409, "code_taken")
    c = Category(**body.model_dump()); db.add(c)
    audit.log(db, admin, "admin.category_create", resource=body.code); db.commit()
    return {"id": c.id}


@router.put("/categories/{cid}")
def update_category(cid: str, body: CategoryIn, admin: User = Depends(require("admin.reference")), db: Session = Depends(get_db)):
    c = db.get(Category, cid)
    if not c:
        raise err(404, "not_found")
    if body.default_priority not in PRIORITIES:
        raise err(422, "invalid_priority")
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    audit.log(db, admin, "admin.category_update", resource=c.code); db.commit()
    return {"ok": True}


class ZoneIn(BaseModel):
    code: str = Field(pattern="^[a-z0-9_]{2,40}$")
    name_fr: str
    name_en: str
    min_lat: float = Field(ge=-90, le=90)
    max_lat: float = Field(ge=-90, le=90)
    min_lon: float = Field(ge=-180, le=180)
    max_lon: float = Field(ge=-180, le=180)
    active: bool = True


@router.get("/zones")
def zones(user: User = Depends(require("admin.reference", "dashboard.read", "report.read")), db: Session = Depends(get_db)):
    return [{c.name: getattr(z, c.name) for c in Zone.__table__.columns} for z in db.execute(select(Zone).order_by(Zone.code)).scalars()]


@router.post("/zones", status_code=201)
def create_zone(body: ZoneIn, admin: User = Depends(require("admin.reference")), db: Session = Depends(get_db)):
    if db.execute(select(Zone).where(Zone.code == body.code)).first():
        raise err(409, "code_taken")
    z = Zone(**body.model_dump()); db.add(z)
    audit.log(db, admin, "admin.zone_create", resource=body.code); db.commit()
    return {"id": z.id}


@router.put("/zones/{zid}")
def update_zone(zid: str, body: ZoneIn, admin: User = Depends(require("admin.reference")), db: Session = Depends(get_db)):
    z = db.get(Zone, zid)
    if not z:
        raise err(404, "not_found")
    for k, v in body.model_dump().items():
        setattr(z, k, v)
    audit.log(db, admin, "admin.zone_update", resource=z.code); db.commit()
    return {"ok": True}


# ---- paramètres ----
@router.get("/settings")
def get_settings_(admin: User = Depends(require("admin.settings")), db: Session = Depends(get_db)):
    return settings_store.get_all(db)


@router.put("/settings")
def put_settings(body: dict, request: Request, admin: User = Depends(require("admin.settings")), db: Session = Depends(get_db)):
    for k, v in body.items():
        try:
            if k == "max_upload_mb" and not (isinstance(v, int) and 1 <= v <= 25):
                raise ValueError
            if k == "allowed_types" and not (isinstance(v, list) and set(v) <= set(services.MAGIC)):
                raise ValueError
            if k == "retention_days" and not (isinstance(v, int) and v >= 30):
                raise ValueError
            settings_store.put(db, k, v)
        except (KeyError, ValueError):
            raise err(422, "invalid_setting", key=k)
    audit.log(db, admin, "admin.settings_update", ip=client_ip(request), keys=sorted(body)); db.commit()
    return settings_store.get_all(db)


# ---- audit ----
@router.get("/audit")
def audit_list(user: User = Depends(require("audit.read")), db: Session = Depends(get_db), action: str | None = None,
               username: str | None = None, page: int = 1, page_size: int = 50):
    q = select(AuditLog)
    if action:
        q = q.where(AuditLog.action.like(f"{action}%"))
    if username:
        q = q.where(AuditLog.username == username)
    rows = db.execute(q.order_by(AuditLog.id.desc()).offset((max(page, 1) - 1) * page_size).limit(min(page_size, 200))).scalars()
    return [{"id": e.id, "created_at": e.created_at, "username": e.username, "action": e.action, "resource": e.resource,
             "result": e.result, "ip": e.ip, "meta": json.loads(e.meta)} for e in rows]


@router.get("/audit/verify")
def audit_verify(user: User = Depends(require("audit.read")), db: Session = Depends(get_db)):
    return audit.verify_chain(db)


# ---- conservation / anonymisation (RG-12 : durées validées avec le responsable données) ----
@router.post("/retention/run")
def retention(body: ConfirmIn, request: Request, admin: User = Depends(require("admin.settings")), db: Session = Depends(get_db)):
    _confirm(admin, body.confirm_password)
    days = settings_store.get(db, "retention_days")
    limit = utcnow() - timedelta(days=days)
    n = 0
    for r in db.execute(select(Report).where(Report.status.in_(("closed", "cancelled")), Report.anonymized_at.is_(None),
                                             Report.received_at < limit)).scalars():
        r.contact, r.tracking_hash, r.address = "", None, ""
        r.latitude, r.longitude = services.round_coord(r.latitude, 2), services.round_coord(r.longitude, 2)
        r.description = "[anonymized]"
        for m in r.messages:
            m.body = "[anonymized]"
        for a in r.attachments:
            (services.upload_dir() / a.internal_name).unlink(missing_ok=True)
            a.internal_name = ""
        r.anonymized_at = utcnow()
        services.add_event(db, r, "anonymized", user=admin)
        n += 1
    audit.log(db, admin, "admin.retention_run", ip=client_ip(request), anonymized=n); db.commit()
    return {"anonymized": n}


@router.get("/outbox")
def outbox(admin: User = Depends(require("admin.settings")), db: Session = Depends(get_db)):
    """Mode développement uniquement : liste les messages sortants (liens de réinitialisation compris)."""
    if get_settings().is_prod:
        raise err(404, "not_found")
    return [{"id": o.id, "channel": o.channel, "recipient": o.recipient, "subject": o.subject, "body": o.body,
             "status": o.status, "created_at": o.created_at} for o in db.execute(select(Outbox).order_by(Outbox.created_at.desc()).limit(50)).scalars()]

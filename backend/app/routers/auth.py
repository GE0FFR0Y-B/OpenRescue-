import secrets
from datetime import timedelta
from fastapi import APIRouter, Depends, Request, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
import pyotp
from .. import audit, notify
from ..config import get_settings
from ..db import get_db, utcnow
from ..deps import current_user, client_ip
from ..errors import err
from ..models import User, SessionRow, PasswordReset
from ..rules import has, PRIVILEGED, PERMISSIONS
from ..security import (verify_password, hash_password, create_token, validate_password, sha256,
                        new_mfa_secret, verify_totp, rate_limit)

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=200)
    otp: str = ""


def user_out(u: User) -> dict:
    s = get_settings()
    return {"id": u.id, "username": u.username, "display_name": u.display_name, "role": u.role, "team_id": u.team_id,
            "lang": u.lang, "mfa_enabled": u.mfa_enabled, "notify_email": u.notify_email,
            "must_change_password": u.must_change_password,
            "mfa_setup_required": bool(s.require_mfa_privileged and u.role in PRIVILEGED and not u.mfa_enabled),
            "permissions": sorted(PERMISSIONS[u.role])}


@router.post("/login", dependencies=[Depends(rate_limit("login", 20, 60))])
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    s = get_settings()
    ip = client_ip(request)
    u = db.execute(select(User).where(User.username == body.username.strip().lower())).scalar_one_or_none()
    now = utcnow()
    if u and u.locked_until and u.locked_until > now:
        audit.log(db, u, "auth.login", result="locked", ip=ip); db.commit()
        raise err(423, "account_locked")
    if not u or not u.active or not verify_password(body.password, u.password_hash):
        if u:
            u.failed_attempts += 1
            if u.failed_attempts >= s.max_failed_logins:
                u.locked_until = now + timedelta(minutes=s.lockout_minutes)
                u.failed_attempts = 0
        audit.log(db, u, "auth.login", result="failed", ip=ip, username=body.username[:120]); db.commit()
        raise err(401, "invalid_credentials")
    if u.mfa_enabled:
        if not body.otp:
            return {"mfa_required": True}
        if not verify_totp(u.mfa_secret, body.otp):
            audit.log(db, u, "auth.mfa", result="failed", ip=ip); db.commit()
            raise err(401, "invalid_otp")
    u.failed_attempts, u.locked_until = 0, None
    sess = SessionRow(user_id=u.id, ip=ip, user_agent=request.headers.get("user-agent", "")[:200])
    db.add(sess); db.flush()
    audit.log(db, u, "auth.login", result="ok", ip=ip)
    db.commit()
    return {"access_token": create_token(u.id, sess.id, u.token_version), "user": user_out(u)}


@router.post("/logout")
def logout(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sess = db.get(SessionRow, request.state.session_id)
    sess.revoked = True
    audit.log(db, user, "auth.logout", ip=client_ip(request)); db.commit()
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return user_out(user)


class PrefsIn(BaseModel):
    lang: str | None = Field(None, pattern="^(fr|en)$")
    notify_email: bool | None = None
    display_name: str | None = Field(None, min_length=1, max_length=120)


@router.patch("/me")
def update_me(body: PrefsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(user, k, v)
    db.commit()
    return user_out(user)


class PasswordIn(BaseModel):
    current_password: str
    new_password: str


@router.post("/password")
def change_password(body: PasswordIn, request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise err(401, "invalid_credentials")
    validate_password(body.new_password)
    user.password_hash = hash_password(body.new_password)
    user.must_change_password = False
    user.token_version += 1  # révoque les autres sessions
    sess = db.get(SessionRow, request.state.session_id)
    sess.revoked = True
    audit.log(db, user, "auth.password_change", ip=client_ip(request)); db.commit()
    return {"ok": True, "relogin": True}


class ForgotIn(BaseModel):
    username: str


@router.post("/forgot", dependencies=[Depends(rate_limit("forgot", 5, 300))])
def forgot(body: ForgotIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    """Réponse identique que le compte existe ou non (pas d'énumération)."""
    u = db.execute(select(User).where(User.username == body.username.strip().lower())).scalar_one_or_none()
    if u and u.active:
        token = secrets.token_urlsafe(32)
        db.add(PasswordReset(user_id=u.id, token_hash=sha256(token), expires_at=utcnow() + timedelta(minutes=30)))
        link = f"{get_settings().public_base_url}/reset?token={token}"
        subj = "OpenRescue – réinitialisation du mot de passe" if u.lang == "fr" else "OpenRescue – password reset"
        text = f"Lien (valable 30 min) : {link}" if u.lang == "fr" else f"Link (valid for 30 min): {link}"
        oid = notify.queue_external(db, "email", u.username, subj, text)
        audit.log(db, u, "auth.password_reset_request"); db.commit()
        background.add_task(notify.deliver_outbox, oid)
    return {"ok": True}


class ResetIn(BaseModel):
    token: str
    new_password: str


@router.post("/reset", dependencies=[Depends(rate_limit("reset", 10, 300))])
def reset(body: ResetIn, db: Session = Depends(get_db)):
    pr = db.execute(select(PasswordReset).where(PasswordReset.token_hash == sha256(body.token))).scalar_one_or_none()
    if not pr or pr.used or pr.expires_at < utcnow():
        raise err(400, "invalid_reset_token")
    validate_password(body.new_password)
    u = db.get(User, pr.user_id)
    u.password_hash, u.must_change_password, u.failed_attempts, u.locked_until = hash_password(body.new_password), False, 0, None
    u.token_version += 1
    pr.used = True
    audit.log(db, u, "auth.password_reset"); db.commit()
    return {"ok": True}


@router.post("/mfa/setup")
def mfa_setup(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.mfa_enabled:
        raise err(409, "mfa_already_enabled")
    user.mfa_secret = new_mfa_secret()
    db.commit()
    return {"secret": user.mfa_secret,
            "otpauth_uri": pyotp.TOTP(user.mfa_secret).provisioning_uri(name=user.username, issuer_name="OpenRescue")}


class OtpIn(BaseModel):
    otp: str
    password: str | None = None


@router.post("/mfa/enable")
def mfa_enable(body: OtpIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not user.mfa_secret or not verify_totp(user.mfa_secret, body.otp):
        raise err(401, "invalid_otp")
    user.mfa_enabled = True
    audit.log(db, user, "auth.mfa_enable"); db.commit()
    return user_out(user)


@router.post("/mfa/disable")
def mfa_disable(body: OtpIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = get_settings()
    if s.require_mfa_privileged and user.role in PRIVILEGED:
        raise err(403, "mfa_required_for_role")
    if not body.password or not verify_password(body.password, user.password_hash) or not verify_totp(user.mfa_secret or "", body.otp):
        raise err(401, "invalid_credentials")
    user.mfa_enabled, user.mfa_secret = False, None
    audit.log(db, user, "auth.mfa_disable"); db.commit()
    return user_out(user)


@router.get("/sessions")
def my_sessions(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(SessionRow).where(SessionRow.user_id == user.id, SessionRow.revoked.is_(False))
                      .order_by(SessionRow.last_seen.desc())).scalars()
    return [{"id": r.id, "created_at": r.created_at, "last_seen": r.last_seen, "ip": r.ip, "user_agent": r.user_agent,
             "current": r.id == request.state.session_id} for r in rows]


@router.delete("/sessions/{sid}")
def revoke_session(sid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.get(SessionRow, sid)
    if not s or s.user_id != user.id:
        raise err(404, "not_found")
    s.revoked = True
    audit.log(db, user, "auth.session_revoke", resource=sid); db.commit()
    return {"ok": True}

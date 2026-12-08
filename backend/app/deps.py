from datetime import timedelta
from fastapi import Depends, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from .config import get_settings
from .db import get_db, utcnow
from .errors import err
from .models import User, SessionRow
from .rules import has, PRIVILEGED
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "")


def current_user(request: Request, cred=Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not cred:
        raise err(401, "not_authenticated")
    data = decode_token(cred.credentials)
    sess = db.get(SessionRow, data["sid"])
    user = db.get(User, data["sub"])
    s = get_settings()
    now = utcnow()
    if (not sess or sess.revoked or not user or not user.active or user.token_version != data.get("ver")
            or now - sess.last_seen > timedelta(minutes=s.inactivity_minutes)):
        raise err(401, "session_expired")
    if now - sess.last_seen > timedelta(seconds=30):
        sess.last_seen = now
        db.commit()
    request.state.session_id = sess.id
    return user


def require(*perms: str):
    """Autorise l'accès si le rôle possède au moins une des permissions (moindre privilège)."""
    def dep(user: User = Depends(current_user)) -> User:
        if user.must_change_password:
            raise err(403, "password_change_required")
        if get_settings().require_mfa_privileged and user.role in PRIVILEGED and not user.mfa_enabled:
            raise err(403, "mfa_setup_required")  # MFA obligatoire pour les profils privilégiés (§7.1)
        if not any(has(user.role, p) for p in perms):
            raise err(403, "forbidden")
        return user
    return dep

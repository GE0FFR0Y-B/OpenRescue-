import hashlib, re, secrets, time
from collections import defaultdict, deque
from datetime import timedelta
import bcrypt, jwt, pyotp
from fastapi import Request
from .config import get_settings
from .db import utcnow
from .errors import err

PASSWORD_RE = [re.compile(p) for p in (r"[a-z]", r"[A-Z]", r"\d")]


def validate_password(pw: str):
    """Politique de robustesse (§7.1) : 10 caractères min., minuscule, majuscule, chiffre."""
    if len(pw) < 10 or not all(r.search(pw) for r in PASSWORD_RE):
        raise err(422, "weak_password")


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt(rounds=12)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode()[:72], hashed.encode())
    except ValueError:
        return False


def create_token(user_id: str, sid: str, version: int) -> str:
    s = get_settings()
    exp = utcnow() + timedelta(hours=s.token_max_hours)
    return jwt.encode({"sub": user_id, "sid": sid, "ver": version, "exp": exp}, s.secret_key, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_settings().secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise err(401, "invalid_token")


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans caractères ambigus


def new_tracking_code() -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(12))
    return f"{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def norm_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", code.upper())


def new_mfa_secret() -> str:
    return pyotp.random_base32()


def verify_totp(secret: str, code: str) -> bool:
    return bool(code) and pyotp.TOTP(secret).verify(code.strip().replace(" ", ""), valid_window=1)


# --- limitation de débit (en mémoire ; en multi-instances, utiliser Redis – voir docs) ---
_hits: dict[str, deque] = defaultdict(deque)


def rate_limit(name: str, limit: int, window: int):
    def dep(request: Request):
        if not get_settings().rate_limit_enabled:
            return
        ip = request.client.host if request.client else "?"
        q = _hits[f"{name}:{ip}"]
        now = time.monotonic()
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            raise err(429, "rate_limited")
        q.append(now)
    return dep


def reset_rate_limits():
    _hits.clear()

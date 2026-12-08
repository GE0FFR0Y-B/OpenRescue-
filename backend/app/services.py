"""Logique métier : localisation, doublons, événements, sérialisation selon les droits."""
import math, secrets, socket, struct
from datetime import timedelta
from pathlib import Path
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from .config import get_settings
from .db import utcnow
from .errors import err
from .models import Report, ReportEvent, Zone, Assignment, Team, ReportLink, User
from .rules import has, PUBLIC_STATUS, ACTIVE_ASSIGNMENT_STATES, allowed_transitions
from . import settings_store


def new_reference(db: Session) -> str:
    """RG-01 : référence unique, non séquentielle et non réutilisable."""
    day = utcnow().strftime("%Y%m%d")
    for _ in range(10):
        ref = f"OR-{day}-{''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))}"
        if not db.execute(select(Report.id).where(Report.reference == ref)).first():
            return ref
    raise err(500, "reference_generation_failed")


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def find_zone(db: Session, lat, lon) -> str | None:
    if lat is None or lon is None:
        return None
    z = db.execute(select(Zone).where(Zone.active.is_(True), Zone.min_lat <= lat, Zone.max_lat >= lat,
                                      Zone.min_lon <= lon, Zone.max_lon >= lon)).scalars().first()
    return z.id if z else None


def add_event(db: Session, report: Report, type_: str, old="", new="", reason="", user: User | None = None, label=""):
    db.add(ReportEvent(report_id=report.id, type=type_, old_value=str(old or ""), new_value=str(new or ""),
                       reason=reason or "", user_id=user.id if user else None,
                       author_label=label or (user.display_name if user else "")))


def find_duplicates(db: Session, report: Report) -> list[dict]:
    """T10 / RG-06 : candidats uniquement (proximité temporelle et géographique), jamais de fusion automatique."""
    if report.latitude is None:
        return []
    radius = settings_store.get(db, "duplicate_radius_m")
    window = timedelta(hours=settings_store.get(db, "duplicate_window_h"))
    q = select(Report).where(Report.id != report.id, Report.latitude.is_not(None),
                             Report.received_at.between(report.received_at - window, report.received_at + window),
                             Report.status != "cancelled")
    out = []
    for r in db.execute(q).scalars():
        d = haversine_m(report.latitude, report.longitude, r.latitude, r.longitude)
        if d <= radius:
            out.append({"id": r.id, "reference": r.reference, "distance_m": round(d), "category": r.category.code,
                        "status": r.status, "same_category": r.category_id == report.category_id,
                        "received_at": r.received_at})
    return sorted(out, key=lambda x: x["distance_m"])


def active_assignments(report: Report):
    return [a for a in report.assignments if a.state in ACTIVE_ASSIGNMENT_STATES]


def visible_to_team(report: Report, user: User) -> bool:
    return bool(user.team_id) and any(a.team_id == user.team_id and a.state in ("sent", "accepted") for a in report.assignments)


def can_view(report: Report, user: User) -> bool:
    if has(user.role, "report.read") or has(user.role, "report.read_masked"):
        return True
    if has(user.role, "mission.read"):
        return visible_to_team(report, user)
    return False


def round_coord(v, nd):
    return None if v is None else round(v, nd)


def _cat(c):
    return {"id": c.id, "code": c.code, "label_fr": c.label_fr, "label_en": c.label_en}


def ser_assignment(a: Assignment):
    return {"id": a.id, "report_id": a.report_id, "team_id": a.team_id, "team_name": a.team.name, "state": a.state,
            "progress": a.progress, "instructions": a.instructions, "reason": a.reason, "created_at": a.created_at,
            "sent_at": a.sent_at, "accepted_at": a.accepted_at, "received_at": a.received_at, "updated_at": a.updated_at}


def ser_report(r: Report, user: User, detail=False) -> dict:
    """Sérialisation selon le rôle : moindre privilège (RG-07, RG-09), masquage des coordonnées."""
    staff = has(user.role, "report.read")
    masked = has(user.role, "report.read_masked") and not staff
    lat, lon = r.latitude, r.longitude
    if masked:
        lat, lon = round_coord(lat, 2 if r.vulnerable else 3), round_coord(lon, 2 if r.vulnerable else 3)
    d = {
        "id": r.id, "reference": r.reference, "category": _cat(r.category), "status": r.status,
        "suggested_priority": r.suggested_priority, "validated_priority": r.validated_priority,
        "received_at": r.received_at, "occurred_at": r.occurred_at, "address": r.address if not (masked and r.vulnerable) else "",
        "latitude": lat, "longitude": lon, "precision": r.precision, "loc_source": r.loc_source,
        "accuracy_m": r.accuracy_m, "zone": ({"id": r.zone.id, "name_fr": r.zone.name_fr, "name_en": r.zone.name_en} if r.zone else None),
        "vulnerable": r.vulnerable, "uncertain": r.uncertain, "description": r.description,
        "coords_masked": masked,
    }
    if staff:
        d.update(contact=r.contact, consent=r.consent, channel=r.channel, closed_reason=r.closed_reason)
    if detail:
        d["assignments"] = [ser_assignment(a) for a in r.assignments if staff or masked or a.team_id == user.team_id]
        d["attachments"] = [{"id": a.id, "name": a.original_name, "mime": a.mime, "size": a.size, "scan_status": a.scan_status,
                             "created_at": a.created_at} for a in r.attachments] if not masked else []
        if staff or masked:
            d["events"] = [{"id": e.id, "type": e.type, "old": e.old_value, "new": e.new_value, "reason": e.reason,
                            "author": e.author_label, "created_at": e.created_at} for e in r.events]
        if staff:
            d["messages"] = [{"id": m.id, "visibility": m.visibility, "author_type": m.author_type, "author": m.author_label,
                              "body": m.body, "created_at": m.created_at} for m in r.messages]
        d["allowed_transitions"] = allowed_transitions(user.role, r.status)
    return d


def public_view(r: Report) -> dict:
    """Vue déclarant : état simplifié, aucune donnée de localisation précise ni note interne."""
    return {"reference": r.reference, "category": _cat(r.category), "status": PUBLIC_STATUS[r.status],
            "received_at": r.received_at, "updated_at": max([r.received_at] + [e.created_at for e in r.events]),
            "messages": [{"author_type": m.author_type, "body": m.body, "created_at": m.created_at}
                         for m in r.messages if m.visibility == "declarant"],
            "attachments": [{"name": a.original_name, "created_at": a.created_at} for a in r.attachments],
            "disclaimer": True}


# --- pièces jointes (RG-08) ---
MAGIC = {"image/jpeg": [b"\xff\xd8\xff"], "image/png": [b"\x89PNG\r\n\x1a\n"], "image/webp": [b"RIFF"], "application/pdf": [b"%PDF-"]}


def sniff_mime(data: bytes) -> str | None:
    for mime, sigs in MAGIC.items():
        if any(data.startswith(s) for s in sigs):
            if mime == "image/webp" and data[8:12] != b"WEBP":
                continue
            return mime
    return None


def clamav_scan(data: bytes) -> str:
    """Retourne 'clean' / 'not_scanned' ; lève 'infected_file' si ClamAV détecte une menace."""
    s = get_settings()
    if not s.clamav_host:
        return "not_scanned"
    try:
        with socket.create_connection((s.clamav_host, s.clamav_port), timeout=10) as sock:
            sock.sendall(b"zINSTREAM\0")
            for i in range(0, len(data), 8192):
                chunk = data[i:i + 8192]
                sock.sendall(struct.pack("!I", len(chunk)) + chunk)
            sock.sendall(struct.pack("!I", 0))
            resp = sock.recv(1024)
        if b"FOUND" in resp:
            raise err(422, "infected_file")
        return "clean"
    except OSError:
        return "not_scanned"


def upload_dir() -> Path:
    p = Path(get_settings().upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p

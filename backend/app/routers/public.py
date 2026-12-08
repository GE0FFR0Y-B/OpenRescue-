"""Endpoints publics (déclarant) : formulaire, suivi par code sécurisé, géocodage."""
from datetime import datetime
from fastapi import APIRouter, Depends, Header, BackgroundTasks, UploadFile, File, Form, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
import httpx
from .. import audit, notify, settings_store
from ..config import get_settings
from ..db import get_db, utcnow
from ..deps import client_ip
from ..errors import err
from ..models import Report, Category, IdempotencyKey, Attachment, ReportMessage, User
from ..security import new_tracking_code, sha256, norm_code, rate_limit
from .. import services
from .files import store_attachment

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/config")
def public_config(db: Session = Depends(get_db)):
    s = settings_store.get_all(db)
    cats = db.execute(select(Category).where(Category.active.is_(True)).order_by(Category.label_fr)).scalars()
    return {"emergency_numbers": s["emergency_numbers"], "max_upload_mb": s["max_upload_mb"],
            "allowed_types": s["allowed_types"], "map_center": s["map_center"], "timezone": s["timezone"],
            "geocoder_enabled": get_settings().geocoder_enabled,
            "categories": [{"id": c.id, "code": c.code, "label_fr": c.label_fr, "label_en": c.label_en} for c in cats]}


class ReportIn(BaseModel):
    category_id: str
    description: str = Field(min_length=10, max_length=2000)
    occurred_at: datetime | None = None
    address: str = Field("", max_length=300)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    accuracy_m: float | None = Field(None, ge=0)
    loc_source: str = Field("address", pattern="^(gps|map|address|manual)$")
    contact: str = Field("", max_length=160)
    consent: bool = False
    lang: str = Field("fr", pattern="^(fr|en)$")


def create_report(db: Session, body: ReportIn, channel="web", by: User | None = None):
    cat = db.get(Category, body.category_id)
    if not cat or not cat.active:
        raise err(422, "invalid_category")
    has_geo = body.latitude is not None and body.longitude is not None
    if not body.address.strip() and not has_geo:
        raise err(422, "location_required")  # T02 : au moins une indication de lieu
    if body.contact and not body.consent:
        raise err(422, "consent_required")
    if has_geo:
        precision = "exact" if body.loc_source in ("gps", "map") and (body.accuracy_m is None or body.accuracy_m <= 50) else "approximate"
    else:
        precision = "unknown"
    code = new_tracking_code()
    r = Report(reference=services.new_reference(db), tracking_hash=sha256(norm_code(code)), category_id=cat.id,
               description=body.description.strip(), occurred_at=body.occurred_at or utcnow(), address=body.address.strip(),
               latitude=body.latitude, longitude=body.longitude, accuracy_m=body.accuracy_m, loc_source=body.loc_source,
               precision=precision, suggested_priority=cat.default_priority, contact=body.contact.strip(),
               consent=body.consent, channel=channel, lang=body.lang, zone_id=services.find_zone(db, body.latitude, body.longitude))
    db.add(r); db.flush()
    services.add_event(db, r, "created", new="new", user=by, label=by.display_name if by else "declarant")
    notify.notify_role(db, ["operator", "supervisor"], "new_report", r)
    return r, code


@router.post("/reports", status_code=201, dependencies=[Depends(rate_limit("report", 10, 600))])
def submit_report(body: ReportIn, request: Request, background: BackgroundTasks, db: Session = Depends(get_db),
                  idempotency_key: str | None = Header(None)):
    """T01 : la confirmation n'est renvoyée qu'après enregistrement serveur (US-01)."""
    if idempotency_key:  # protège contre le double envoi accidentel
        prev = db.execute(select(IdempotencyKey).where(IdempotencyKey.scope == "report", IdempotencyKey.key == idempotency_key[:80])).scalar_one_or_none()
        if prev:
            raise err(409, "duplicate_submission", id=prev.result_id)
    r, code = create_report(db, body)
    if idempotency_key:
        db.add(IdempotencyKey(scope="report", key=idempotency_key[:80], result_id=r.id))
    audit.log(db, None, "report.create", resource=r.reference, ip=client_ip(request), username="declarant")
    db.commit()
    return {"reference": r.reference, "tracking_code": code, "received_at": r.received_at}


class TrackIn(BaseModel):
    reference: str
    code: str


def _load(db: Session, ref: str, code: str) -> Report:
    r = db.execute(select(Report).where(Report.reference == ref.strip().upper())).scalar_one_or_none()
    if not r or not r.tracking_hash or r.tracking_hash != sha256(norm_code(code)) or r.anonymized_at:
        raise err(404, "tracking_not_found")  # message identique : pas d'énumération
    return r


@router.post("/track", dependencies=[Depends(rate_limit("track", 15, 300))])
def track(body: TrackIn, db: Session = Depends(get_db)):
    return services.public_view(_load(db, body.reference, body.code))


class TrackMsgIn(TrackIn):
    body: str = Field(min_length=1, max_length=1000)


@router.post("/track/message", status_code=201, dependencies=[Depends(rate_limit("trackmsg", 15, 300))])
def track_message(body: TrackMsgIn, db: Session = Depends(get_db)):
    r = _load(db, body.reference, body.code)
    if r.status in ("closed", "cancelled"):
        raise err(409, "report_closed")
    db.add(ReportMessage(report_id=r.id, visibility="declarant", author_type="declarant", author_label="declarant", body=body.body.strip()))
    if r.status == "awaiting_info":
        services.add_event(db, r, "declarant_reply", label="declarant")
    notify.notify_role(db, ["operator", "supervisor"], "declarant_reply", r)
    db.commit()
    return services.public_view(r)


@router.post("/track/attachment", status_code=201, dependencies=[Depends(rate_limit("trackatt", 10, 600))])
async def track_attachment(reference: str = Form(...), code: str = Form(...), file: UploadFile = File(...),
                           db: Session = Depends(get_db)):
    r = _load(db, reference, code)
    if len(r.attachments) >= 5:
        raise err(422, "too_many_attachments")
    att = await store_attachment(db, r, file, None)
    services.add_event(db, r, "attachment_added", new=att.original_name, label="declarant")
    db.commit()
    return {"ok": True}


@router.get("/geocode", dependencies=[Depends(rate_limit("geocode", 30, 60))])
def geocode(q: str, lang: str = "fr"):
    """Proxy vers le fournisseur de géocodage (abstraction du fournisseur, RG-10 : échec non bloquant)."""
    s = get_settings()
    if not s.geocoder_enabled or len(q.strip()) < 3:
        raise err(503, "geocoder_unavailable")
    try:
        resp = httpx.get(s.geocoder_url, params={"q": q, "format": "jsonv2", "limit": 5, "accept-language": lang},
                         headers={"User-Agent": "OpenRescue/1.0 (coordination platform)"}, timeout=6)
        resp.raise_for_status()
        return [{"label": x["display_name"], "latitude": float(x["lat"]), "longitude": float(x["lon"])} for x in resp.json()]
    except Exception:
        raise err(503, "geocoder_unavailable")

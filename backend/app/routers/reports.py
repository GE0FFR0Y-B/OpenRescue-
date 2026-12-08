"""Signalements, qualification, statuts, doublons, pièces jointes (§7.2–7.4)."""
from datetime import datetime
from fastapi import APIRouter, Depends, Request, BackgroundTasks, UploadFile, File, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_, case
from sqlalchemy.orm import Session
from .. import audit, notify, services, settings_store
from ..db import get_db, utcnow
from ..deps import current_user, require, client_ip
from ..errors import err
from ..models import (Report, Category, ReportMessage, ReportLink, Attachment, Assignment, User)
from ..rules import (has, allowed_transitions, REASON_REQUIRED, REOPEN_FROM, STATUSES, PRIORITIES)
from .public import ReportIn, create_report
from .files import store_attachment

router = APIRouter(tags=["reports"])


def get_report(db: Session, rid: str, user: User) -> Report:
    r = db.get(Report, rid)
    if not r or not services.can_view(r, user):
        # même réponse pour « inexistant » et « non autorisé » ; tentative journalisée (T05)
        if r:
            audit.log(db, user, "security.access_denied", resource=r.reference, result="denied"); db.commit()
        raise err(404, "not_found")
    return r


def flush_outbox(db: Session, background: BackgroundTasks):
    for oid in notify.pending_outbox_ids(db):
        background.add_task(notify.deliver_outbox, oid)


@router.get("/reports")
def list_reports(user: User = Depends(require("report.read", "report.read_masked", "mission.read")),
                 db: Session = Depends(get_db), status: str | None = None, category: str | None = None,
                 priority: str | None = None, zone: str | None = None, q: str | None = None,
                 date_from: datetime | None = None, date_to: datetime | None = None,
                 sort: str = Query("received_desc", pattern="^(received_desc|received_asc|priority)$"),
                 page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    stmt = select(Report)
    if not (has(user.role, "report.read") or has(user.role, "report.read_masked")):  # équipes : missions attribuées (RG-09)
        stmt = stmt.where(Report.id.in_(select(Assignment.report_id).where(
            Assignment.team_id == user.team_id, Assignment.state.in_(("sent", "accepted")))))
    if status:
        stmt = stmt.where(Report.status.in_(status.split(",")))
    if category:
        stmt = stmt.where(Report.category_id == category)
    if priority:
        stmt = stmt.where(func.coalesce(Report.validated_priority, Report.suggested_priority) == priority)
    if zone:
        stmt = stmt.where(Report.zone_id == zone)
    if date_from:
        stmt = stmt.where(Report.received_at >= date_from)
    if date_to:
        stmt = stmt.where(Report.received_at <= date_to)
    if q:
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(or_(func.lower(Report.reference).like(like), func.lower(Report.description).like(like),
                              func.lower(Report.address).like(like)))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar()
    prio = func.coalesce(Report.validated_priority, Report.suggested_priority)
    order = {"received_desc": Report.received_at.desc(), "received_asc": Report.received_at.asc()}.get(sort)
    stmt = stmt.order_by(prio.asc(), Report.received_at.asc()) if sort == "priority" else stmt.order_by(order)
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {"items": [services.ser_report(r, user) for r in rows], "total": total, "page": page, "page_size": page_size}


@router.post("/reports", status_code=201)
def operator_create(body: ReportIn, request: Request, background: BackgroundTasks,
                    channel: str = Query("phone", pattern="^(phone|other|web)$"),
                    user: User = Depends(require("report.create")), db: Session = Depends(get_db)):
    """Saisie d'un signalement reçu par un canal externe (§6)."""
    r, code = create_report(db, body, channel=channel, by=user)
    audit.log(db, user, "report.create", resource=r.reference, ip=client_ip(request), channel=channel)
    db.commit()
    return {"id": r.id, "reference": r.reference, "tracking_code": code}


@router.get("/reports/{rid}")
def report_detail(rid: str, request: Request, user: User = Depends(require("report.read", "report.read_masked", "mission.read")),
                  db: Session = Depends(get_db)):
    r = get_report(db, rid, user)
    if has(user.role, "report.read_masked"):
        audit.log(db, user, "report.view", resource=r.reference, ip=client_ip(request)); db.commit()
    d = services.ser_report(r, user, detail=True)
    if has(user.role, "report.read"):
        links = db.execute(select(ReportLink).where(or_(ReportLink.report_id == r.id, ReportLink.linked_id == r.id))).scalars()
        d["links"] = []
        for l in links:
            other = db.get(Report, l.linked_id if l.report_id == r.id else l.report_id)
            d["links"].append({"id": l.id, "kind": l.kind, "other_id": other.id, "other_reference": other.reference,
                               "direction": "out" if l.report_id == r.id else "in"})
    return d


@router.get("/reports/{rid}/duplicates")
def duplicates(rid: str, user: User = Depends(require("report.read")), db: Session = Depends(get_db)):
    return find_dups(get_report(db, rid, user), db)


def find_dups(r, db):
    return services.find_duplicates(db, r)


class QualifyIn(BaseModel):
    category_id: str | None = None
    description: str | None = Field(None, min_length=10, max_length=2000)
    vulnerable: bool | None = None
    uncertain: bool | None = None
    address: str | None = Field(None, max_length=300)
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    precision: str | None = Field(None, pattern="^(exact|approximate|unknown)$")
    contact: str | None = Field(None, max_length=160)


@router.patch("/reports/{rid}")
def qualify(rid: str, body: QualifyIn, request: Request, user: User = Depends(require("report.qualify")), db: Session = Depends(get_db)):
    r = get_report(db, rid, user)
    if r.status in ("closed",):
        raise err(409, "report_closed")
    data = body.model_dump(exclude_none=True)
    if "category_id" in data and data["category_id"] != r.category_id:
        cat = db.get(Category, data["category_id"])
        if not cat:
            raise err(422, "invalid_category")
        services.add_event(db, r, "category_changed", r.category.code, cat.code, user=user)
        r.category_id, r.suggested_priority = cat.id, cat.default_priority
        data.pop("category_id")
        db.flush(); db.refresh(r)
    for k in ("vulnerable", "uncertain"):
        if k in data and data[k] != getattr(r, k):
            services.add_event(db, r, f"{k}_changed", getattr(r, k), data[k], user=user)
    for k, v in data.items():
        if k != "category_id":
            setattr(r, k, v)
    if "latitude" in data or "longitude" in data:
        r.zone_id = services.find_zone(db, r.latitude, r.longitude)
        services.add_event(db, r, "location_changed", user=user)
    audit.log(db, user, "report.update", resource=r.reference, ip=client_ip(request), fields=sorted(data))
    db.commit(); db.refresh(r)
    return services.ser_report(r, user, detail=True)


class StatusIn(BaseModel):
    status: str
    reason: str = Field("", max_length=1000)


def apply_status(db: Session, r: Report, target: str, reason: str, user: User):
    """Transitions contrôlées (T04, RG-03, RG-04)."""
    if target not in STATUSES:
        raise err(422, "invalid_status")
    if target not in allowed_transitions(user.role, r.status):
        raise err(409, "transition_not_allowed", from_=r.status, to=target)
    if (target in REASON_REQUIRED or r.status in REOPEN_FROM) and not reason.strip():
        raise err(422, "reason_required")
    old = r.status
    r.status = target
    now = utcnow()
    if old == "new" and r.first_handled_at is None:
        r.first_handled_at = now
    if target in ("resolved", "closed") and r.resolved_at is None:
        r.resolved_at = now
    if target in ("verifying",) and old in REOPEN_FROM:
        r.resolved_at = None
    if target in ("closed", "cancelled"):
        r.closed_reason = reason.strip()
        for a in r.assignments:
            if a.state in ("proposed", "sent", "accepted"):
                a.state, a.updated_at = "cancelled", now
                for tl in db.execute(select(User).where(User.team_id == a.team_id, User.active.is_(True))).scalars():
                    notify.notify_user(db, tl, "assignment_cancelled", r)
    services.add_event(db, r, "status_changed", old, target, reason.strip(), user)
    notify.notify_declarant(db, r)
    if user.role == "operator":
        notify.notify_role(db, ["supervisor"], "status_changed", r)


@router.patch("/reports/{rid}/status")
def change_status(rid: str, body: StatusIn, request: Request, background: BackgroundTasks,
                  user: User = Depends(require("report.status")), db: Session = Depends(get_db)):
    r = get_report(db, rid, user)
    old = r.status
    apply_status(db, r, body.status, body.reason, user)
    audit.log(db, user, "report.status", resource=r.reference, ip=client_ip(request), old=old, new=body.status)
    db.commit()
    flush_outbox(db, background)
    return services.ser_report(r, user, detail=True)


class PriorityIn(BaseModel):
    priority: str
    reason: str = Field("", max_length=500)


@router.patch("/reports/{rid}/priority")
def set_priority(rid: str, body: PriorityIn, request: Request, user: User = Depends(require("report.qualify")), db: Session = Depends(get_db)):
    """La priorité validée est humaine ; la priorité suggérée n'entraîne jamais d'intervention (RG-05)."""
    if body.priority not in PRIORITIES:
        raise err(422, "invalid_priority")
    r = get_report(db, rid, user)
    services.add_event(db, r, "priority_changed", r.validated_priority or r.suggested_priority, body.priority, body.reason, user)
    audit.log(db, user, "report.priority", resource=r.reference, ip=client_ip(request), new=body.priority)
    r.validated_priority = body.priority
    db.commit()
    return services.ser_report(r, user, detail=True)


class MessageIn(BaseModel):
    visibility: str = Field(pattern="^(internal|declarant)$")
    body: str = Field(min_length=1, max_length=2000)


@router.post("/reports/{rid}/messages", status_code=201)
def add_message(rid: str, body: MessageIn, background: BackgroundTasks, user: User = Depends(require("report.message")),
                db: Session = Depends(get_db)):
    r = get_report(db, rid, user)
    db.add(ReportMessage(report_id=r.id, visibility=body.visibility, author_type="staff", user_id=user.id,
                         author_label=user.display_name, body=body.body.strip()))
    if body.visibility == "declarant":
        services.add_event(db, r, "message_sent", user=user)
        notify.notify_declarant(db, r)
    db.commit()
    flush_outbox(db, background)
    return services.ser_report(r, user, detail=True)


@router.post("/reports/{rid}/attachments", status_code=201)
async def upload(rid: str, file: UploadFile = File(...), user: User = Depends(require("report.message")), db: Session = Depends(get_db)):
    r = get_report(db, rid, user)
    att = await store_attachment(db, r, file, user)
    services.add_event(db, r, "attachment_added", new=att.original_name, user=user)
    audit.log(db, user, "attachment.upload", resource=r.reference)
    db.commit()
    return {"id": att.id, "name": att.original_name}


@router.get("/attachments/{aid}")
def download(aid: str, request: Request, user: User = Depends(require("report.read", "mission.read")), db: Session = Depends(get_db)):
    att = db.get(Attachment, aid)
    if not att:
        raise err(404, "not_found")
    r = get_report(db, att.report_id, user)
    audit.log(db, user, "attachment.download", resource=r.reference, ip=client_ip(request)); db.commit()
    return FileResponse(services.upload_dir() / att.internal_name, media_type=att.mime, filename=att.original_name,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})


class LinkIn(BaseModel):
    linked_id: str
    kind: str = Field("related", pattern="^(related|merged)$")
    reason: str = Field("", max_length=500)


@router.post("/reports/{rid}/links", status_code=201)
def link(rid: str, body: LinkIn, request: Request, user: User = Depends(require("report.qualify")), db: Session = Depends(get_db)):
    """RG-06 : relier / fusionner uniquement sur décision humaine ; les références d'origine sont conservées."""
    r = get_report(db, rid, user)
    other = db.get(Report, body.linked_id)
    if not other or other.id == r.id:
        raise err(404, "not_found")
    exists = db.execute(select(ReportLink).where(or_(
        (ReportLink.report_id == r.id) & (ReportLink.linked_id == other.id),
        (ReportLink.report_id == other.id) & (ReportLink.linked_id == r.id)))).first()
    if exists:
        raise err(409, "already_linked")
    if body.kind == "merged":
        if not body.reason.strip():
            raise err(422, "reason_required")
        if other.status in ("closed",):
            raise err(409, "report_closed")
        other.status, other.closed_reason = "cancelled", f"merged into {r.reference}: {body.reason.strip()}"
    db.add(ReportLink(report_id=r.id, linked_id=other.id, kind=body.kind, by_user_id=user.id))
    services.add_event(db, r, f"linked_{body.kind}", new=other.reference, reason=body.reason, user=user)
    services.add_event(db, other, f"linked_{body.kind}", new=r.reference, reason=body.reason, user=user)
    audit.log(db, user, f"report.{body.kind}", resource=r.reference, ip=client_ip(request), other=other.reference)
    db.commit()
    return {"ok": True}

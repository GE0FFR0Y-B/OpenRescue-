"""Affectation et suivi des équipes (§7.5). Toujours une confirmation humaine (RG-05)."""
from fastapi import APIRouter, Depends, Request, BackgroundTasks, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from .. import audit, notify, services
from ..db import get_db, utcnow
from ..deps import require, client_ip
from ..errors import err
from ..models import Assignment, Report, Team, User, IdempotencyKey
from ..rules import has, PROGRESS
from .reports import get_report, flush_outbox

router = APIRouter(tags=["assignments"])


def _team_users(db, team_id):
    return db.execute(select(User).where(User.team_id == team_id, User.active.is_(True),
                                         User.role.in_(["team_leader", "team_member"]))).scalars().all()


def _assignment(db: Session, aid: str) -> Assignment:
    a = db.get(Assignment, aid)
    if not a:
        raise err(404, "not_found")
    return a


class ProposeIn(BaseModel):
    team_id: str
    instructions: str = Field("", max_length=1000)
    confirm: bool = False  # superviseur : proposer et confirmer en une action


def _send(db: Session, a: Assignment, r: Report, user: User):
    now = utcnow()
    a.state, a.sent_at, a.updated_at = "sent", now, now
    if r.status == "qualified":
        services.add_event(db, r, "status_changed", "qualified", "assigned", user=user)
        r.status = "assigned"
    services.add_event(db, r, "assignment_sent", new=a.team.name, reason=a.instructions, user=user)
    for u in _team_users(db, a.team_id):
        notify.notify_user(db, u, "new_assignment", r)
    # annuaire d'affectation : informe aussi les superviseurs
    notify.notify_role(db, ["supervisor"], "assignment_sent", r)


@router.post("/reports/{rid}/assignments", status_code=201)
def propose(rid: str, body: ProposeIn, request: Request, background: BackgroundTasks,
            user: User = Depends(require("assign.propose")), db: Session = Depends(get_db),
            idempotency_key: str | None = Header(None)):
    r = get_report(db, rid, user)
    if idempotency_key:
        if db.execute(select(IdempotencyKey).where(IdempotencyKey.scope == "assign", IdempotencyKey.key == idempotency_key[:80])).first():
            raise err(409, "duplicate_submission")
    if r.status not in ("qualified", "assigned", "in_progress"):
        raise err(409, "report_not_qualified")
    team = db.get(Team, body.team_id)
    if not team or not team.active:
        raise err(404, "not_found")
    if any(a.team_id == team.id and a.state in ("proposed", "sent", "accepted") for a in r.assignments):
        raise err(409, "already_assigned")
    a = Assignment(report_id=r.id, team_id=team.id, instructions=body.instructions.strip(), created_by=user.id)
    db.add(a); db.flush(); db.refresh(a)
    services.add_event(db, r, "assignment_proposed", new=team.name, user=user)
    if body.confirm:
        if not has(user.role, "assign.confirm"):
            raise err(403, "forbidden")
        _send(db, a, r, user)
    else:
        notify.notify_role(db, ["supervisor"], "assignment_proposed", r)
    if idempotency_key:
        db.add(IdempotencyKey(scope="assign", key=idempotency_key[:80], result_id=a.id))
    audit.log(db, user, "assignment.propose", resource=r.reference, ip=client_ip(request), team=team.name, confirmed=body.confirm)
    db.commit()
    return services.ser_assignment(a)


@router.post("/assignments/{aid}/confirm")
def confirm(aid: str, request: Request, user: User = Depends(require("assign.confirm")), db: Session = Depends(get_db)):
    a = _assignment(db, aid)
    if a.state != "proposed":
        raise err(409, "invalid_assignment_state")
    r = db.get(Report, a.report_id)
    _send(db, a, r, user)
    audit.log(db, user, "assignment.confirm", resource=r.reference, ip=client_ip(request), team=a.team.name)
    db.commit()
    return services.ser_assignment(a)


class ReasonIn(BaseModel):
    reason: str = Field("", max_length=500)


@router.post("/assignments/{aid}/cancel")
def cancel(aid: str, body: ReasonIn, user: User = Depends(require("assign.confirm")), db: Session = Depends(get_db)):
    a = _assignment(db, aid)
    if a.state not in ("proposed", "sent", "accepted"):
        raise err(409, "invalid_assignment_state")
    r = db.get(Report, a.report_id)
    a.state, a.reason, a.updated_at = "cancelled", body.reason, utcnow()
    services.add_event(db, r, "assignment_cancelled", new=a.team.name, reason=body.reason, user=user)
    _fallback_status(db, r, user)
    audit.log(db, user, "assignment.cancel", resource=r.reference)
    db.commit()
    return services.ser_assignment(a)


def _fallback_status(db, r: Report, user):
    if r.status in ("assigned", "in_progress") and not services.active_assignments(r):
        services.add_event(db, r, "status_changed", r.status, "qualified", "no active assignment", user)
        r.status = "qualified"


class ReassignIn(BaseModel):
    team_id: str
    reason: str = Field(min_length=3, max_length=500)  # réaffectation motivée et historisée


@router.post("/assignments/{aid}/reassign", status_code=201)
def reassign(aid: str, body: ReassignIn, request: Request, user: User = Depends(require("assign.reassign")), db: Session = Depends(get_db)):
    old = _assignment(db, aid)
    if old.state not in ("sent", "accepted"):
        raise err(409, "invalid_assignment_state")
    team = db.get(Team, body.team_id)
    if not team or not team.active or team.id == old.team_id:
        raise err(404, "not_found")
    r = db.get(Report, old.report_id)
    old.state, old.reason, old.updated_at = "reassigned", body.reason, utcnow()
    new = Assignment(report_id=r.id, team_id=team.id, instructions=old.instructions, created_by=user.id)
    db.add(new); db.flush(); db.refresh(new)
    services.add_event(db, r, "assignment_reassigned", old.team.name, team.name, body.reason, user)
    for u in _team_users(db, old.team_id):
        notify.notify_user(db, u, "assignment_cancelled", r)
    _send(db, new, r, user)
    if r.status == "in_progress":  # la nouvelle équipe n'a pas encore pris en compte
        services.add_event(db, r, "status_changed", "in_progress", "assigned", "reassignment", user)
        r.status = "assigned"
    audit.log(db, user, "assignment.reassign", resource=r.reference, ip=client_ip(request), to=team.name)
    db.commit()
    return services.ser_assignment(new)


def _own_assignment(db, aid, user) -> Assignment:
    a = _assignment(db, aid)
    if a.team_id != user.team_id or a.state not in ("sent", "accepted"):
        audit.log(db, user, "security.access_denied", resource=f"assignment:{aid}", result="denied"); db.commit()
        raise err(404, "not_found")
    return a


class RespondIn(BaseModel):
    action: str = Field(pattern="^(accept|refuse)$")
    reason: str = Field("", max_length=500)


@router.post("/assignments/{aid}/respond")
def respond(aid: str, body: RespondIn, user: User = Depends(require("mission.update")), db: Session = Depends(get_db)):
    a = _own_assignment(db, aid, user)
    if a.state != "sent":
        raise err(409, "invalid_assignment_state")
    r = db.get(Report, a.report_id)
    now = utcnow()
    if body.action == "accept":
        a.state, a.accepted_at, a.updated_at = "accepted", now, now
        if r.status == "assigned":
            services.add_event(db, r, "status_changed", "assigned", "in_progress", user=user)
            r.status = "in_progress"
        services.add_event(db, r, "assignment_accepted", new=a.team.name, user=user)
        notify.notify_role(db, ["operator", "supervisor"], "assignment_accepted", r)
    else:
        if not body.reason.strip():
            raise err(422, "reason_required")
        a.state, a.reason, a.updated_at = "refused", body.reason.strip(), now
        services.add_event(db, r, "assignment_refused", new=a.team.name, reason=body.reason, user=user)
        _fallback_status(db, r, user)
        notify.notify_role(db, ["operator", "supervisor"], "assignment_refused", r)
    audit.log(db, user, f"assignment.{body.action}", resource=r.reference)
    db.commit()
    return services.ser_assignment(a)


class ProgressIn(BaseModel):
    progress: str


@router.post("/assignments/{aid}/progress")
def progress(aid: str, body: ProgressIn, user: User = Depends(require("mission.update")), db: Session = Depends(get_db)):
    if body.progress not in PROGRESS:
        raise err(422, "invalid_progress")
    a = _own_assignment(db, aid, user)
    if body.progress in ("en_route", "on_site", "done") and a.state != "accepted":
        raise err(409, "must_accept_first")
    r = db.get(Report, a.report_id)
    now = utcnow()
    if body.progress == "received" and not a.received_at:
        a.received_at = now
    a.progress, a.updated_at = body.progress, now
    services.add_event(db, r, "assignment_progress", a.team.name, body.progress, user=user)
    if body.progress in ("done", "unavailable"):
        notify.notify_role(db, ["supervisor"], "mission_done" if body.progress == "done" else "team_unavailable", r)
    audit.log(db, user, "assignment.progress", resource=r.reference, value=body.progress)
    db.commit()
    return services.ser_assignment(a)


@router.get("/missions")
def missions(user: User = Depends(require("mission.read")), db: Session = Depends(get_db)):
    rows = db.execute(select(Assignment).where(Assignment.team_id == user.team_id, Assignment.state.in_(("sent", "accepted")))
                      .order_by(Assignment.sent_at.desc())).scalars()
    out = []
    for a in rows:
        r = db.get(Report, a.report_id)
        out.append({"assignment": services.ser_assignment(a), "report": services.ser_report(r, user)})
    return out

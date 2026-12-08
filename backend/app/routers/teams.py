"""Équipes et organismes (§7.5) : contacts professionnels uniquement, aucune position individuelle exposée."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .. import audit
from ..db import get_db
from ..deps import require
from ..errors import err
from ..models import Team, Assignment, Zone, User
from ..rules import has

router = APIRouter(prefix="/teams", tags=["teams"])


def ser(t: Team, db: Session) -> dict:
    load = db.execute(select(func.count()).select_from(Assignment).where(Assignment.team_id == t.id,
                      Assignment.state.in_(("sent", "accepted")))).scalar()
    return {"id": t.id, "name": t.name, "organisation": t.organisation, "zone_id": t.zone_id,
            "zone": ({"name_fr": t.zone.name_fr, "name_en": t.zone.name_en} if t.zone else None), "skills": t.skills,
            "availability": t.availability, "contact": t.contact, "active": t.active, "active_missions": load}


@router.get("")
def list_teams(user: User = Depends(require("team.read", "mission.read")), db: Session = Depends(get_db)):
    q = select(Team).order_by(Team.name)
    if not has(user.role, "team.read"):
        q = q.where(Team.id == user.team_id)
    return [ser(t, db) for t in db.execute(q).scalars()]


class TeamIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    organisation: str = Field(min_length=2, max_length=120)
    zone_id: str | None = None
    skills: str = Field("", max_length=255)
    contact: str = Field("", max_length=255)
    availability: str = Field("available", pattern="^(available|busy|unavailable)$")
    active: bool = True


@router.post("", status_code=201)
def create(body: TeamIn, user: User = Depends(require("team.manage")), db: Session = Depends(get_db)):
    if body.zone_id and not db.get(Zone, body.zone_id):
        raise err(422, "invalid_zone")
    t = Team(**body.model_dump())
    db.add(t); db.flush()
    audit.log(db, user, "team.create", resource=t.name); db.commit(); db.refresh(t)
    return ser(t, db)


@router.put("/{tid}")
def update(tid: str, body: TeamIn, user: User = Depends(require("team.manage")), db: Session = Depends(get_db)):
    t = db.get(Team, tid)
    if not t:
        raise err(404, "not_found")
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    audit.log(db, user, "team.update", resource=t.name); db.commit(); db.refresh(t)
    return ser(t, db)


class AvailIn(BaseModel):
    availability: str = Field(pattern="^(available|busy|unavailable)$")


@router.patch("/{tid}/availability")
def availability(tid: str, body: AvailIn, user: User = Depends(require("team.manage", "mission.update")), db: Session = Depends(get_db)):
    """Disponibilité déclarée : modifiable par la gestion ou par le responsable de la même équipe."""
    t = db.get(Team, tid)
    if not t or (not has(user.role, "team.manage") and user.team_id != t.id):
        raise err(404, "not_found")
    t.availability = body.availability
    audit.log(db, user, "team.availability", resource=t.name, value=body.availability); db.commit()
    return ser(t, db)

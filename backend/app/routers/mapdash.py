"""Carte (§7.6, §14) et tableau de bord / exports (§7.7)."""
import csv, io
from collections import Counter, defaultdict
from datetime import datetime
from fastapi import APIRouter, Depends, Request, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from .. import audit, services
from ..db import get_db
from ..deps import require, client_ip
from ..models import Report, Assignment, User, Zone
from ..rules import has, STATUSES

router = APIRouter(tags=["map-dashboard"])


@router.get("/map/reports")
def map_reports(user: User = Depends(require("map.read")), db: Session = Depends(get_db), status: str | None = None,
                category: str | None = None, zone: str | None = None, date_from: datetime | None = None,
                date_to: datetime | None = None):
    q = select(Report).where(Report.latitude.is_not(None), Report.status != "cancelled")
    if not (has(user.role, "report.read") or has(user.role, "report.read_masked")):
        q = q.where(Report.id.in_(select(Assignment.report_id).where(Assignment.team_id == user.team_id,
                                                                      Assignment.state.in_(("sent", "accepted")))))
    if status:
        q = q.where(Report.status.in_(status.split(",")))
    if category:
        q = q.where(Report.category_id == category)
    if zone:
        q = q.where(Report.zone_id == zone)
    if date_from:
        q = q.where(Report.received_at >= date_from)
    if date_to:
        q = q.where(Report.received_at <= date_to)
    items = []
    for r in db.execute(q.order_by(Report.received_at.desc()).limit(2000)).scalars():
        d = services.ser_report(r, user)
        items.append({k: d[k] for k in ("id", "reference", "category", "status", "suggested_priority", "validated_priority",
                                         "latitude", "longitude", "precision", "vulnerable", "coords_masked", "received_at", "address")})
    return {"items": items}


def _stats(db: Session, user: User, date_from, date_to, zone, category):
    q = select(Report)
    if date_from:
        q = q.where(Report.received_at >= date_from)
    if date_to:
        q = q.where(Report.received_at <= date_to)
    if zone:
        q = q.where(Report.zone_id == zone)
    if category:
        q = q.where(Report.category_id == category)
    rows = db.execute(q).scalars().all()
    by_status = Counter(r.status for r in rows)
    by_cat = Counter(r.category.code for r in rows)
    by_zone = Counter((r.zone.code if r.zone else "none") for r in rows)
    by_day = Counter(r.received_at.strftime("%Y-%m-%d") for r in rows)
    first = [(r.first_handled_at - r.received_at).total_seconds() / 60 for r in rows if r.first_handled_at]
    closure = [(r.resolved_at - r.received_at).total_seconds() / 60 for r in rows if r.resolved_at]
    load = defaultdict(int)
    for a in db.execute(select(Assignment).where(Assignment.state.in_(("sent", "accepted")))).scalars():
        load[a.team.name] += 1
    pending = sum(by_status[s] for s in ("new", "verifying", "awaiting_info", "qualified"))
    return rows, {
        "total": len(rows), "pending": pending, "by_status": {s: by_status.get(s, 0) for s in STATUSES},
        "by_category": dict(by_cat), "by_zone": dict(by_zone), "by_day": dict(sorted(by_day.items())),
        # définitions : réception -> première sortie du statut « Nouveau » ; réception -> « Résolu » (cf. docs)
        "avg_first_handling_min": round(sum(first) / len(first), 1) if first else None,
        "avg_resolution_min": round(sum(closure) / len(closure), 1) if closure else None,
        "team_load": dict(load),
    }


@router.get("/dashboard/summary")
def summary(user: User = Depends(require("dashboard.read")), db: Session = Depends(get_db), date_from: datetime | None = None,
            date_to: datetime | None = None, zone: str | None = None, category: str | None = None):
    return _stats(db, user, date_from, date_to, zone, category)[1]


@router.get("/dashboard/export.csv")
def export_csv(request: Request, user: User = Depends(require("export")), db: Session = Depends(get_db),
               date_from: datetime | None = None, date_to: datetime | None = None, zone: str | None = None,
               category: str | None = None):
    """Minimisation : aucune description, aucun contact, aucune coordonnée (RG-07)."""
    rows, _ = _stats(db, user, date_from, date_to, zone, category)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["reference", "category", "zone", "received_at_utc", "status", "priority", "first_handling_min", "resolution_min"])
    for r in rows:
        w.writerow([r.reference, r.category.code, r.zone.code if r.zone else "", r.received_at.isoformat(), r.status,
                    r.validated_priority or r.suggested_priority,
                    round((r.first_handled_at - r.received_at).total_seconds() / 60, 1) if r.first_handled_at else "",
                    round((r.resolved_at - r.received_at).total_seconds() / 60, 1) if r.resolved_at else ""])
    audit.log(db, user, "export.csv", ip=client_ip(request), rows=len(rows)); db.commit()
    return Response(buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="openrescue-export.csv"'})


@router.get("/dashboard/export.pdf")
def export_pdf(request: Request, lang: str = Query("fr", pattern="^(fr|en)$"), user: User = Depends(require("export")),
               db: Session = Depends(get_db), date_from: datetime | None = None, date_to: datetime | None = None,
               zone: str | None = None, category: str | None = None):
    _, s = _stats(db, user, date_from, date_to, zone, category)
    T = {"fr": ("Rapport OpenRescue – données agrégées", "Total", "En attente", "Délai moyen de 1re prise en compte (min)",
                "Délai moyen de résolution (min)", "Par statut", "Par catégorie"),
         "en": ("OpenRescue report – aggregated data", "Total", "Pending", "Average first-handling time (min)",
                "Average resolution time (min)", "By status", "By category")}[lang]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    c.setFont("Helvetica-Bold", 16); c.drawString(50, y, T[0]); y -= 30
    c.setFont("Helvetica", 11)
    for label, val in ((T[1], s["total"]), (T[2], s["pending"]), (T[3], s["avg_first_handling_min"] or "-"), (T[4], s["avg_resolution_min"] or "-")):
        c.drawString(50, y, f"{label}: {val}"); y -= 18
    for title, data in ((T[5], s["by_status"]), (T[6], s["by_category"])):
        y -= 12; c.setFont("Helvetica-Bold", 12); c.drawString(50, y, title); y -= 18; c.setFont("Helvetica", 11)
        for k, v in data.items():
            c.drawString(60, y, f"{k}: {v}"); y -= 16
    c.showPage(); c.save()
    audit.log(db, user, "export.pdf", ip=client_ip(request)); db.commit()
    return Response(buf.getvalue(), media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="openrescue-report.pdf"'})

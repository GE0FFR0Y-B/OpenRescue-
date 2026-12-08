"""Initialisation : référentiels + (option) comptes et données FICTIVES de démonstration.

  python -m app.seed --demo                      # démo (développement uniquement)
  python -m app.seed --bootstrap-admin a@b.org   # production : crée le premier administrateur
"""
import argparse, secrets
from datetime import timedelta
from sqlalchemy import select
from .db import Base, engine, SessionLocal, utcnow
from .models import Zone, Category, Team, User, Report
from .security import hash_password, new_tracking_code, sha256, norm_code
from . import services, settings_store

DEMO_PASSWORD = "Demo-Pass-2026"


def seed_reference(db):
    if db.execute(select(Zone.id)).first():
        return
    zones = [Zone(code="paris_centre", name_fr="Paris centre", name_en="Central Paris", min_lat=48.835, max_lat=48.885, min_lon=2.28, max_lon=2.40),
             Zone(code="paris_nord", name_fr="Paris nord", name_en="North Paris", min_lat=48.885, max_lat=48.92, min_lon=2.28, max_lon=2.42),
             Zone(code="paris_sud", name_fr="Paris sud", name_en="South Paris", min_lat=48.81, max_lat=48.835, min_lon=2.28, max_lon=2.42)]
    cats = [("fire", "Incendie", "Fire", "P1"), ("accident", "Accident", "Accident", "P2"), ("flood", "Inondation", "Flood", "P2"),
            ("collective_danger", "Danger collectif", "Collective danger", "P1"), ("infrastructure", "Panne / infrastructure", "Outage / infrastructure", "P3"),
            ("other", "Autre", "Other", "P4")]
    db.add_all(zones)
    db.add_all(Category(code=c, label_fr=f, label_en=e, default_priority=p) for c, f, e, p in cats)
    db.commit()


def seed_demo(db):
    if db.execute(select(User.id)).first():
        print("Utilisateurs déjà présents : démo ignorée."); return
    z = {x.code: x for x in db.execute(select(Zone)).scalars()}
    c = {x.code: x for x in db.execute(select(Category)).scalars()}
    t1 = Team(name="Équipe Alpha", organisation="Sapeurs-pompiers (fictif)", zone_id=z["paris_centre"].id, skills="incendie, secours", contact="alpha@exemple.test", availability="available")
    t2 = Team(name="Équipe Bravo", organisation="Protection civile (fictif)", zone_id=z["paris_nord"].id, skills="inondation, logistique", contact="bravo@exemple.test", availability="available")
    t3 = Team(name="Équipe Charlie", organisation="Services techniques (fictif)", zone_id=z["paris_sud"].id, skills="réseaux, voirie", contact="charlie@exemple.test", availability="busy")
    db.add_all([t1, t2, t3]); db.flush()
    h = hash_password(DEMO_PASSWORD)
    for uname, name, role, team, lang in [("admin@openrescue.test", "Alice Admin", "admin", None, "fr"), ("operator@openrescue.test", "Omar Opérateur", "operator", None, "fr"),
                                          ("supervisor@openrescue.test", "Sophie Superviseur", "supervisor", None, "fr"), ("leader@openrescue.test", "Luc Responsable", "team_leader", t1, "fr"),
                                          ("member@openrescue.test", "Mia Member", "team_member", t1, "en"), ("auditor@openrescue.test", "Axel Auditeur", "auditor", None, "en")]:
        db.add(User(username=uname, display_name=name, role=role, team_id=team.id if team else None, password_hash=h, lang=lang))
    db.flush()
    op = db.execute(select(User).where(User.role == "operator")).scalar_one()
    now = utcnow()
    samples = [  # (cat, desc, addr, lat, lon, minutes_ago, status)
        ("fire", "Fumée épaisse à l'étage d'un immeuble, plusieurs habitants dehors.", "Rue de Rivoli, Paris", 48.8606, 2.3376, 25, "new"),
        ("fire", "Fumée visible au 3e étage d'un immeuble rue de Rivoli (signalement similaire).", "Rue de Rivoli, Paris", 48.8609, 2.3380, 20, "new"),
        ("accident", "Collision entre deux véhicules, circulation bloquée.", "Boulevard Magenta, Paris", 48.8760, 2.3570, 90, "verifying"),
        ("flood", "Rue inondée suite à une canalisation rompue, cave envahie.", "Rue Oberkampf, Paris", 48.8650, 2.3790, 180, "qualified"),
        ("collective_danger", "Odeur de gaz forte dans le hall d'un immeuble.", "Avenue de Clichy, Paris", 48.8940, 2.3260, 240, "awaiting_info"),
        ("infrastructure", "Feux tricolores éteints à un carrefour important.", "Place d'Italie, Paris", 48.8310, 2.3555, 400, "closed"),
        ("other", "Arbre tombé sur la chaussée.", "Rue de Vaugirard, Paris", 48.8420, 2.3050, 600, "cancelled"),
    ]
    for i, (cat, desc, addr, lat, lon, mins, status) in enumerate(samples):
        r = Report(reference=services.new_reference(db), tracking_hash=sha256(norm_code("DEMO-DEMO-DEM" + str(i))), category_id=c[cat].id,
                   description=desc, address=addr, latitude=lat, longitude=lon, precision="exact", loc_source="map", received_at=now - timedelta(minutes=mins),
                   occurred_at=now - timedelta(minutes=mins + 5), suggested_priority=c[cat].default_priority, zone_id=services.find_zone(db, lat, lon), status=status)
        if status != "new":
            r.first_handled_at = r.received_at + timedelta(minutes=4)
        if status == "closed":
            r.resolved_at = r.received_at + timedelta(minutes=120); r.closed_reason = "Feux rétablis"
        if status == "cancelled":
            r.closed_reason = "Information non confirmée"
        db.add(r); db.flush()
        services.add_event(db, r, "created", new="new", label="declarant")
        if status != "new":
            services.add_event(db, r, "status_changed", "new", status, user=op)
    settings_store.put(db, "notify_email_enabled", False)
    db.commit()
    print(f"Démo créée. Comptes : admin|operator|supervisor|leader|member|auditor@openrescue.test — mot de passe : {DEMO_PASSWORD}")


def bootstrap_admin(db, email):
    if db.execute(select(User).where(User.username == email.lower())).first():
        print("Ce compte existe déjà."); return
    pw = secrets.token_urlsafe(14) + "aA1"
    db.add(User(username=email.lower(), display_name="Administrator", role="admin", password_hash=hash_password(pw), must_change_password=True))
    db.commit()
    print(f"Administrateur créé : {email}\nMot de passe temporaire (changement obligatoire à la 1re connexion) : {pw}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true"); ap.add_argument("--bootstrap-admin", metavar="EMAIL")
    a = ap.parse_args()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_reference(db)
        if a.demo:
            seed_demo(db)
        if a.bootstrap_admin:
            bootstrap_admin(db, a.bootstrap_admin)


if __name__ == "__main__":
    main()

"""Scénarios de recette T01–T10 (cahier des charges §16.2) + règles de gestion clés."""
import io
from app.db import SessionLocal
from app.models import Report, AuditLog
from app import audit
from conftest import login, new_report, PW

A = "/api/v1"


def rid(client, h, ref):
    items = client.get(f"{A}/reports?q={ref}", headers=h).json()["items"]
    return items[0]["id"]


def test_T01_valid_report(client, cat_id):
    r = new_report(client, cat_id)
    assert r["reference"].startswith("OR-") and r["tracking_code"]
    t = client.post(f"{A}/public/track", json={"reference": r["reference"], "code": r["tracking_code"]})
    assert t.status_code == 200 and t.json()["status"] == "received"
    assert "latitude" not in t.json() and "address" not in t.json()  # pas de localisation côté déclarant


def test_T01b_idempotency(client, cat_id):
    body = {"category_id": cat_id, "description": "Fumée importante au deuxième étage.", "address": "Rue test"}
    h = {"Idempotency-Key": "abc-123"}
    assert client.post(f"{A}/public/reports", json=body, headers=h).status_code == 201
    assert client.post(f"{A}/public/reports", json=body, headers=h).status_code == 409


def test_T02_missing_fields(client, cat_id):
    r = client.post(f"{A}/public/reports", json={"category_id": cat_id, "description": "Fumée importante partout."})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "location_required"
    r = client.post(f"{A}/public/reports", json={"category_id": cat_id, "description": "court", "address": "x"})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "validation_error"
    r = client.post(f"{A}/public/reports", json={"category_id": cat_id, "description": "Fumée importante.", "address": "x", "contact": "a@b.fr"})
    assert r.json()["detail"]["code"] == "consent_required"


def test_T03_role_visibility(client, cat_id, auth):
    new_report(client, cat_id, contact="a@b.fr", consent=True)
    op, au, ad = auth("operator"), auth("auditor"), auth("admin")
    first = client.get(f"{A}/reports", headers=op).json()["items"][0]
    assert "contact" in first
    first_au = client.get(f"{A}/reports", headers=au).json()["items"][0]
    assert "contact" not in first_au and first_au["coords_masked"] is True
    assert client.get(f"{A}/reports", headers=ad).status_code == 403  # l'admin n'a pas d'accès automatique aux données
    assert client.get(f"{A}/reports").status_code == 401


def test_T04_status_transitions_and_audit(client, cat_id, auth):
    ref = new_report(client, cat_id)["reference"]
    op, sup = auth("operator"), auth("supervisor")
    i = rid(client, op, ref)
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "closed"}, headers=op).status_code == 409
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "verifying"}, headers=op).status_code == 200
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "cancelled"}, headers=op).json()["detail"]["code"] == "reason_required"
    ok = client.patch(f"{A}/reports/{i}/status", json={"status": "qualified"}, headers=op)
    assert ok.status_code == 200 and ok.json()["status"] == "qualified"
    with SessionLocal() as db:
        assert db.query(AuditLog).filter(AuditLog.action == "report.status").count() == 2
        assert audit.verify_chain(db)["ok"]


def test_T05_team_cannot_open_unassigned(client, cat_id, auth):
    ref = new_report(client, cat_id)["reference"]
    i = rid(client, auth("operator"), ref)
    ld = auth("leader")
    assert client.get(f"{A}/reports/{i}", headers=ld).status_code == 404
    with SessionLocal() as db:
        assert db.query(AuditLog).filter(AuditLog.action == "security.access_denied").count() == 1
    assert client.get(f"{A}/reports", headers=ld).json()["total"] == 0


def test_T06_map_unavailable_text_still_works(client, cat_id):
    # RG-10 : un signalement sans coordonnées (carte indisponible) est accepté avec une adresse textuelle
    r = client.post(f"{A}/public/reports", json={"category_id": cat_id, "description": "Odeur de brûlé dans la rue.", "address": "12 rue X"})
    assert r.status_code == 201
    assert client.get(f"{A}/public/geocode?q=paris").status_code == 503  # géocodeur coupé -> erreur propre


def test_T07_forbidden_file(client, cat_id):
    r = new_report(client, cat_id)
    data = {"reference": r["reference"], "code": r["tracking_code"]}
    bad = client.post(f"{A}/public/track/attachment", data=data, files={"file": ("x.exe", io.BytesIO(b"MZ\x90\x00"), "image/png")})
    assert bad.status_code == 415
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 50
    good = client.post(f"{A}/public/track/attachment", data=data, files={"file": ("p.png", io.BytesIO(png), "image/png")})
    assert good.status_code == 201


def test_T08_disable_account_revokes_session(client, auth):
    h = auth("operator")
    ad = auth("admin")
    uid = next(u["id"] for u in client.get(f"{A}/admin/users", headers=ad).json() if u["role"] == "operator")
    assert client.patch(f"{A}/admin/users/{uid}", json={"active": False, "confirm_password": "wrong"}, headers=ad).status_code == 401
    assert client.patch(f"{A}/admin/users/{uid}", json={"active": False, "confirm_password": PW}, headers=ad).status_code == 200
    assert client.get(f"{A}/auth/me", headers=h).status_code == 401
    assert client.post(f"{A}/auth/login", json={"username": "operator@openrescue.test", "password": PW}).status_code == 401


def test_T10_duplicates_no_auto_merge(client, auth):
    op = auth("operator")
    items = client.get(f"{A}/reports?q=Rivoli", headers=op).json()["items"]
    assert len(items) == 2
    dups = client.get(f"{A}/reports/{items[0]['id']}/duplicates", headers=op).json()
    assert len(dups) == 1 and dups[0]["distance_m"] < 100
    # rien n'est fusionné automatiquement
    assert all(i["status"] == "new" for i in client.get(f"{A}/reports?q=Rivoli", headers=op).json()["items"])
    assert client.post(f"{A}/reports/{items[0]['id']}/links", json={"linked_id": items[1]["id"], "kind": "merged"}, headers=op).json()["detail"]["code"] == "reason_required"
    assert client.post(f"{A}/reports/{items[0]['id']}/links", json={"linked_id": items[1]["id"], "kind": "merged", "reason": "même immeuble"}, headers=op).status_code == 201
    other = client.get(f"{A}/reports/{items[1]['id']}", headers=op).json()
    assert other["status"] == "cancelled" and "merged" in other["closed_reason"]


def test_full_workflow_assignment(client, cat_id, auth):
    ref = new_report(client, cat_id)["reference"]
    op, sup, ld = auth("operator"), auth("supervisor"), auth("leader")
    i = rid(client, op, ref)
    for s in ("verifying", "qualified"):
        client.patch(f"{A}/reports/{i}/status", json={"status": s}, headers=op)
    team = next(t for t in client.get(f"{A}/teams", headers=op).json() if t["name"].endswith("Alpha"))
    a = client.post(f"{A}/reports/{i}/assignments", json={"team_id": team["id"], "instructions": "Accès par la cour"}, headers=op).json()
    assert a["state"] == "proposed"
    assert client.get(f"{A}/missions", headers=ld).json() == []  # proposition non visible tant que non confirmée (RG-05)
    assert client.post(f"{A}/assignments/{a['id']}/confirm", headers=op).status_code == 403  # opérateur ne confirme pas
    assert client.post(f"{A}/assignments/{a['id']}/confirm", headers=sup).status_code == 200
    ms = client.get(f"{A}/missions", headers=ld).json()
    assert len(ms) == 1 and "contact" not in ms[0]["report"]
    assert client.post(f"{A}/assignments/{a['id']}/progress", json={"progress": "en_route"}, headers=ld).status_code == 409
    assert client.post(f"{A}/assignments/{a['id']}/respond", json={"action": "accept"}, headers=ld).status_code == 200
    assert client.get(f"{A}/reports/{i}", headers=op).json()["status"] == "in_progress"
    for p in ("en_route", "on_site", "done"):
        assert client.post(f"{A}/assignments/{a['id']}/progress", json={"progress": p}, headers=ld).status_code == 200
    # clôture par un superviseur uniquement, avec motif (RG-03)
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "resolved", "reason": "ok"}, headers=op).status_code == 409
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "resolved", "reason": "Feu éteint"}, headers=sup).status_code == 200
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "closed"}, headers=sup).json()["detail"]["code"] == "reason_required"
    assert client.patch(f"{A}/reports/{i}/status", json={"status": "closed", "reason": "Rapport reçu"}, headers=sup).status_code == 200
    # notifications neutres : aucune donnée sensible (RG-11)
    notifs = client.get(f"{A}/notifications", headers=ld).json()["items"]
    assert notifs and all(set(n) == {"id", "template", "report_id", "report_reference", "created_at", "read"} for n in notifs)


def test_auth_lockout_mfa_password(client):
    for _ in range(5):
        client.post(f"{A}/auth/login", json={"username": "member@openrescue.test", "password": "bad"})
    r = client.post(f"{A}/auth/login", json={"username": "member@openrescue.test", "password": PW})
    assert r.status_code == 423
    h = login(client, "operator")
    s = client.post(f"{A}/auth/mfa/setup", headers=h).json()
    import pyotp
    assert client.post(f"{A}/auth/mfa/enable", json={"otp": pyotp.TOTP(s["secret"]).now()}, headers=h).status_code == 200
    r = client.post(f"{A}/auth/login", json={"username": "operator@openrescue.test", "password": PW})
    assert r.json() == {"mfa_required": True}
    assert client.post(f"{A}/auth/login", json={"username": "operator@openrescue.test", "password": PW, "otp": "000000"}).status_code == 401
    h2 = login(client, "operator", pyotp.TOTP(s["secret"]).now())
    assert client.post(f"{A}/auth/password", json={"current_password": PW, "new_password": "short"}, headers=h2).json()["detail"]["code"] == "weak_password"


def test_exports_minimised_and_rbac(client, auth):
    sup, op = auth("supervisor"), auth("operator")
    csv = client.get(f"{A}/dashboard/export.csv", headers=sup)
    assert csv.status_code == 200 and "description" not in csv.text and "latitude" not in csv.text
    assert client.get(f"{A}/dashboard/export.csv", headers=op).status_code == 403
    assert client.get(f"{A}/dashboard/export.pdf?lang=en", headers=sup).content.startswith(b"%PDF")
    s = client.get(f"{A}/dashboard/summary", headers=sup).json()
    assert s["total"] == 7 and s["by_status"]["new"] == 2


def test_audit_chain_tamper_detection(client, auth):
    auth("operator")
    with SessionLocal() as db:
        assert audit.verify_chain(db)["ok"]
        e = db.query(AuditLog).first(); e.action = "tampered"; db.commit()
        assert not audit.verify_chain(db)["ok"]


def test_retention_anonymizes(client, cat_id, auth):
    ad = auth("admin")
    client.put(f"{A}/admin/settings", json={"retention_days": 30}, headers=ad)
    with SessionLocal() as db:
        from datetime import timedelta
        from app.db import utcnow
        r = db.query(Report).filter(Report.status == "closed").first(); r.received_at = utcnow() - timedelta(days=90); db.commit()
    assert client.post(f"{A}/admin/retention/run", json={"confirm_password": PW}, headers=ad).json()["anonymized"] == 1


def test_forgot_password_no_enumeration(client):
    a = client.post(f"{A}/auth/forgot", json={"username": "operator@openrescue.test"})
    b = client.post(f"{A}/auth/forgot", json={"username": "nobody@x.y"})
    assert a.json() == b.json()
    out = client.get(f"{A}/admin/outbox", headers=login(client, "admin")).json()
    token = out[0]["body"].split("token=")[1]
    r = client.post(f"{A}/auth/reset", json={"token": token, "new_password": "Another-Pass-9"})
    assert r.status_code == 200
    assert client.post(f"{A}/auth/reset", json={"token": token, "new_password": "Another-Pass-9"}).status_code == 400


def test_mfa_enforced_for_privileged(client, monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "require_mfa_privileged", True)
    h = login(client, "supervisor")
    r = client.get(f"{A}/reports", headers=h)
    assert r.status_code == 403 and r.json()["detail"]["code"] == "mfa_setup_required"
    assert client.post(f"{A}/auth/mfa/setup", headers=h).status_code == 200  # l'enrôlement reste possible
    assert client.get(f"{A}/reports", headers=login(client, "operator")).status_code == 200  # rôle non privilégié

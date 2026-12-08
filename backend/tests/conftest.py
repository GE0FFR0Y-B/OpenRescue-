import os, tempfile
_tmp = tempfile.mkdtemp()
os.environ.update({"OR_DATABASE_URL": f"sqlite:///{_tmp}/test.db", "OR_UPLOAD_DIR": f"{_tmp}/up", "OR_RATE_LIMIT_ENABLED": "false",
                   "OR_GEOCODER_ENABLED": "false", "OR_SECRET_KEY": "test-secret-key-test-secret-key-1234"})
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db import Base, engine, SessionLocal
from app import seed

PW = seed.DEMO_PASSWORD


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed.seed_reference(db); seed.seed_demo(db)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def login(client, who, otp=""):
    r = client.post("/api/v1/auth/login", json={"username": f"{who}@openrescue.test", "password": PW, "otp": otp})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return lambda who: login(client, who)


@pytest.fixture
def cat_id(client):
    return next(c["id"] for c in client.get("/api/v1/public/config").json()["categories"] if c["code"] == "fire")


def new_report(client, cat_id, **kw):
    body = {"category_id": cat_id, "description": "Fumée importante au deuxième étage.", "latitude": 48.86, "longitude": 2.34,
            "loc_source": "map", "address": "Rue test"}
    body.update(kw)
    r = client.post("/api/v1/public/reports", json=body)
    assert r.status_code == 201, r.text
    return r.json()

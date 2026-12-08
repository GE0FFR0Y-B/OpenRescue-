"""Paramètres administrables stockés en base (§7.8)."""
import json
from sqlalchemy.orm import Session
from .models import Setting

DEFAULTS = {
    "max_upload_mb": 5,
    "allowed_types": ["image/jpeg", "image/png", "image/webp", "application/pdf"],
    "retention_days": 365,
    "timezone": "Europe/Paris",
    "emergency_numbers": [
        {"number": "112", "label_fr": "Numéro d'urgence européen", "label_en": "European emergency number"},
        {"number": "15", "label_fr": "SAMU (urgence médicale)", "label_en": "Medical emergency (France)"},
        {"number": "17", "label_fr": "Police / Gendarmerie", "label_en": "Police (France)"},
        {"number": "18", "label_fr": "Sapeurs-pompiers", "label_en": "Fire brigade (France)"},
    ],
    "notify_email_enabled": False,
    "notify_sms_enabled": False,
    "duplicate_radius_m": 500,
    "duplicate_window_h": 3,
    "map_center": [48.8566, 2.3522],
}


def get_all(db: Session) -> dict:
    out = dict(DEFAULTS)
    for s in db.query(Setting).all():
        try:
            out[s.key] = json.loads(s.value)
        except ValueError:
            pass
    return out


def get(db: Session, key: str):
    s = db.get(Setting, key)
    return json.loads(s.value) if s else DEFAULTS[key]


def put(db: Session, key: str, value):
    if key not in DEFAULTS:
        raise KeyError(key)
    row = db.get(Setting, key)
    if row:
        row.value = json.dumps(value)
    else:
        db.add(Setting(key=key, value=json.dumps(value)))

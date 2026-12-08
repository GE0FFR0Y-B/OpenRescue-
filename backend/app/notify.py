"""Notifications : centre applicatif + courriel/SMS optionnels (§15).
RG-11 : aucun contenu sensible, simple invitation à ouvrir une session sécurisée."""
import smtplib
from datetime import timedelta
from email.message import EmailMessage
from sqlalchemy.orm import Session
from sqlalchemy import select
from .config import get_settings
from .db import utcnow, SessionLocal
from .models import Notification, Outbox, User
from . import settings_store

EMAIL_TEXT = {
    "fr": ("OpenRescue – nouvelle information", "Une mise à jour est disponible dans OpenRescue. Connectez-vous pour la consulter : {url}"),
    "en": ("OpenRescue – new update", "An update is available in OpenRescue. Sign in to view it: {url}"),
}
DECLARANT_TEXT = {
    "fr": ("OpenRescue – mise à jour de votre signalement {ref}", "Votre signalement {ref} a été mis à jour. Consultez son suivi : {url}\nOpenRescue ne remplace pas les numéros d'urgence officiels."),
    "en": ("OpenRescue – update on your report {ref}", "Your report {ref} has been updated. View its status: {url}\nOpenRescue does not replace official emergency numbers."),
}


def notify_user(db: Session, user: User, template: str, report=None, dedupe_window_min: int = 5):
    """Crée une notification interne dédupliquée ; programme un courriel si activé."""
    ref = report.reference if report else ""
    key = f"{template}:{report.id if report else ''}"
    since = utcnow() - timedelta(minutes=dedupe_window_min)
    dup = db.execute(select(Notification.id).where(Notification.user_id == user.id, Notification.dedupe_key == key,
                                                   Notification.created_at > since, Notification.read_at.is_(None))).first()
    if dup:
        return
    db.add(Notification(user_id=user.id, template=template, report_id=report.id if report else None,
                        report_reference=ref, dedupe_key=key))
    if user.notify_email and "@" in user.username and settings_store.get(db, "notify_email_enabled"):
        subj, body = EMAIL_TEXT.get(user.lang, EMAIL_TEXT["fr"])
        queue_external(db, "email", user.username, subj, body.format(url=get_settings().public_base_url + "/notifications"))


def notify_role(db: Session, roles: list[str], template: str, report=None, team_id: str | None = None):
    q = select(User).where(User.active.is_(True), User.role.in_(roles))
    if team_id:
        q = q.where(User.team_id == team_id)
    for u in db.execute(q).scalars():
        notify_user(db, u, template, report)


def notify_declarant(db: Session, report):
    """Message neutre au déclarant si un courriel vérifiable et un consentement existent."""
    if report.contact and "@" in report.contact and report.consent and settings_store.get(db, "notify_email_enabled"):
        subj, body = DECLARANT_TEXT.get(report.lang, DECLARANT_TEXT["fr"])
        url = get_settings().public_base_url + "/track"
        queue_external(db, "email", report.contact, subj.format(ref=report.reference), body.format(ref=report.reference, url=url))


def queue_external(db: Session, channel: str, recipient: str, subject: str, body: str):
    row = Outbox(channel=channel, recipient=recipient, subject=subject, body=body)
    db.add(row)
    db.flush()
    return row.id


def deliver_outbox(outbox_id: str, max_attempts: int = 3):
    """Envoi avec reprises contrôlées ; sans SMTP, le message est uniquement journalisé (statut 'logged')."""
    s = get_settings()
    db = SessionLocal()
    try:
        row = db.get(Outbox, outbox_id)
        if not row or row.status in ("sent", "logged"):
            return
        if row.channel != "email" or not s.smtp_host:
            row.status = "logged"
            db.commit()
            return
        for _ in range(max_attempts):
            row.attempts += 1
            try:
                msg = EmailMessage()
                msg["From"], msg["To"], msg["Subject"] = s.smtp_from, row.recipient, row.subject
                msg.set_content(row.body)
                with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as smtp:
                    smtp.starttls()
                    if s.smtp_user:
                        smtp.login(s.smtp_user, s.smtp_password)
                    smtp.send_message(msg)
                row.status = "sent"
                break
            except Exception:
                row.status = "failed"
        db.commit()
    finally:
        db.close()


def pending_outbox_ids(db: Session) -> list[str]:
    return [r.id for r in db.execute(select(Outbox).where(Outbox.status == "pending")).scalars()]

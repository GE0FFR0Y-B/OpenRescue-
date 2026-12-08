"""Modèle de données (cahier des charges §9). UUID en clé primaire (§9.1)."""
import uuid
from sqlalchemy import String, Text, Boolean, Integer, Float, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base, UTCDateTime, utcnow


def uid() -> str:
    return str(uuid.uuid4())


class Zone(Base):
    __tablename__ = "zones"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name_fr: Mapped[str] = mapped_column(String(120))
    name_en: Mapped[str] = mapped_column(String(120))
    # Emprise rectangulaire simple ; en production : polygone PostGIS (voir docs/architecture)
    min_lat: Mapped[float] = mapped_column(Float)
    max_lat: Mapped[float] = mapped_column(Float)
    min_lon: Mapped[float] = mapped_column(Float)
    max_lon: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    label_fr: Mapped[str] = mapped_column(String(120))
    label_en: Mapped[str] = mapped_column(String(120))
    default_priority: Mapped[str] = mapped_column(String(2), default="P3")  # aide de classement (RG-05)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Team(Base):
    __tablename__ = "teams"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(120))
    organisation: Mapped[str] = mapped_column(String(120))
    zone_id: Mapped[str | None] = mapped_column(ForeignKey("zones.id"), nullable=True)
    skills: Mapped[str] = mapped_column(String(255), default="")
    availability: Mapped[str] = mapped_column(String(20), default="available")  # available|busy|unavailable (déclaré)
    contact: Mapped[str] = mapped_column(String(255), default="")  # contact professionnel uniquement
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    zone: Mapped["Zone"] = relationship()


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    username: Mapped[str] = mapped_column(String(120), unique=True)  # identifiant de connexion (e-mail pro)
    display_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(40), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    team_id: Mapped[str | None] = mapped_column(ForeignKey("teams.id"), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    mfa_secret: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    lang: Mapped[str] = mapped_column(String(2), default="fr")
    notify_email: Mapped[bool] = mapped_column(Boolean, default=False)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)
    token_version: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)
    team: Mapped["Team"] = relationship()


class SessionRow(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)  # = jti du jeton
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)
    last_seen: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    ip: Mapped[str] = mapped_column(String(64), default="")
    user_agent: Mapped[str] = mapped_column(String(200), default="")


class PasswordReset(Base):
    __tablename__ = "password_resets"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[object] = mapped_column(UTCDateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    reference: Mapped[str] = mapped_column(String(32), unique=True, index=True)  # RG-01
    tracking_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    category_id: Mapped[str] = mapped_column(ForeignKey("categories.id"), index=True)
    description: Mapped[str] = mapped_column(Text)
    received_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow, index=True)  # RG-02
    occurred_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="new", index=True)
    suggested_priority: Mapped[str] = mapped_column(String(2), default="P3")
    validated_priority: Mapped[str | None] = mapped_column(String(2), nullable=True)
    address: Mapped[str] = mapped_column(String(300), default="")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    precision: Mapped[str] = mapped_column(String(12), default="unknown")  # exact|approximate|unknown
    accuracy_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    loc_source: Mapped[str] = mapped_column(String(12), default="address")  # gps|map|address|manual
    zone_id: Mapped[str | None] = mapped_column(ForeignKey("zones.id"), nullable=True, index=True)
    vulnerable: Mapped[bool] = mapped_column(Boolean, default=False)
    uncertain: Mapped[bool] = mapped_column(Boolean, default=True)  # information non confirmée (§12.3)
    contact: Mapped[str] = mapped_column(String(160), default="")
    consent: Mapped[bool] = mapped_column(Boolean, default=False)
    channel: Mapped[str] = mapped_column(String(12), default="web")  # web|phone|other (saisi par opérateur)
    lang: Mapped[str] = mapped_column(String(2), default="fr")
    closed_reason: Mapped[str] = mapped_column(Text, default="")
    first_handled_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    resolved_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    anonymized_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    category: Mapped["Category"] = relationship()
    zone: Mapped["Zone"] = relationship()
    events: Mapped[list["ReportEvent"]] = relationship(order_by="ReportEvent.created_at", cascade="all, delete-orphan")
    messages: Mapped[list["ReportMessage"]] = relationship(order_by="ReportMessage.created_at", cascade="all, delete-orphan")
    attachments: Mapped[list["Attachment"]] = relationship(cascade="all, delete-orphan")
    assignments: Mapped[list["Assignment"]] = relationship(order_by="Assignment.created_at", cascade="all, delete-orphan")


class ReportLink(Base):
    __tablename__ = "report_links"
    __table_args__ = (UniqueConstraint("report_id", "linked_id"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    report_id: Mapped[str] = mapped_column(ForeignKey("reports.id"), index=True)
    linked_id: Mapped[str] = mapped_column(ForeignKey("reports.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10), default="related")  # related|merged (RG-06)
    by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)


class ReportEvent(Base):
    __tablename__ = "report_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    report_id: Mapped[str] = mapped_column(ForeignKey("reports.id"), index=True)
    type: Mapped[str] = mapped_column(String(30))
    old_value: Mapped[str] = mapped_column(String(300), default="")
    new_value: Mapped[str] = mapped_column(String(300), default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    author_label: Mapped[str] = mapped_column(String(120), default="")
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)


class ReportMessage(Base):
    """Notes internes et messages au déclarant sont séparés (§7.3)."""
    __tablename__ = "report_messages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    report_id: Mapped[str] = mapped_column(ForeignKey("reports.id"), index=True)
    visibility: Mapped[str] = mapped_column(String(10))  # internal|declarant
    author_type: Mapped[str] = mapped_column(String(10))  # staff|declarant
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    author_label: Mapped[str] = mapped_column(String(120), default="")
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)


class Attachment(Base):
    __tablename__ = "attachments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    report_id: Mapped[str] = mapped_column(ForeignKey("reports.id"), index=True)
    original_name: Mapped[str] = mapped_column(String(200))
    internal_name: Mapped[str] = mapped_column(String(80))
    mime: Mapped[str] = mapped_column(String(80))
    size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    scan_status: Mapped[str] = mapped_column(String(14), default="not_scanned")  # clean|not_scanned
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)


class Assignment(Base):
    __tablename__ = "assignments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    report_id: Mapped[str] = mapped_column(ForeignKey("reports.id"), index=True)
    team_id: Mapped[str] = mapped_column(ForeignKey("teams.id"), index=True)
    # proposed|sent|accepted|refused|reassigned|cancelled
    state: Mapped[str] = mapped_column(String(12), default="proposed")
    progress: Mapped[str | None] = mapped_column(String(12), nullable=True)  # received|en_route|on_site|done|unavailable
    instructions: Mapped[str] = mapped_column(Text, default="")
    reason: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)
    sent_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    received_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    accepted_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)
    updated_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)
    team: Mapped["Team"] = relationship()


class Notification(Base):
    """Notification applicative. Le texte est rendu côté client dans la langue active (RG-11 : aucune donnée sensible)."""
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notif_user_read", "user_id", "read_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    template: Mapped[str] = mapped_column(String(40))
    report_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    report_reference: Mapped[str] = mapped_column(String(32), default="")
    channel: Mapped[str] = mapped_column(String(8), default="app")
    status: Mapped[str] = mapped_column(String(10), default="sent")
    dedupe_key: Mapped[str] = mapped_column(String(120), default="", index=True)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)
    read_at: Mapped[object | None] = mapped_column(UTCDateTime, nullable=True)


class Outbox(Base):
    """Messages externes (courriel/SMS) – journal des envois et repli sans prestataire."""
    __tablename__ = "outbox"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    channel: Mapped[str] = mapped_column(String(8))
    recipient: Mapped[str] = mapped_column(String(160))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending|sent|failed|logged
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)


class AuditLog(Base):
    """Journal d'audit chaîné (hash de l'entrée précédente) → détection de modification (ENF-08)."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow, index=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    username: Mapped[str] = mapped_column(String(120), default="")
    action: Mapped[str] = mapped_column(String(60), index=True)
    resource: Mapped[str] = mapped_column(String(80), default="")
    result: Mapped[str] = mapped_column(String(12), default="ok")
    meta: Mapped[str] = mapped_column(Text, default="{}")  # métadonnées minimisées
    ip: Mapped[str] = mapped_column(String(64), default="")
    prev_hash: Mapped[str] = mapped_column(String(64), default="")
    hash: Mapped[str] = mapped_column(String(64), default="")


class Setting(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    __table_args__ = (UniqueConstraint("scope", "key"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    scope: Mapped[str] = mapped_column(String(40))
    key: Mapped[str] = mapped_column(String(80))
    result_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[object] = mapped_column(UTCDateTime, default=utcnow)

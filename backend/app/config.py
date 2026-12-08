"""Configuration applicative (variables d'environnement / fichier .env)."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="OR_", extra="ignore")

    env: str = "dev"  # dev | production
    database_url: str = "sqlite:///./openrescue.db"
    secret_key: str = "change-me-in-production-please-use-a-long-random-value"
    token_max_hours: int = 12
    inactivity_minutes: int = 30
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    require_mfa_privileged: bool = False  # True en production (cahier des charges §7.1)
    upload_dir: str = "./uploads"
    cors_origins: str = "http://localhost:5173,http://localhost:8080"
    rate_limit_enabled: bool = True
    public_base_url: str = "http://localhost:8080"
    # Courriel (facultatif) – sans SMTP, les messages sont écrits dans la table outbox
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "openrescue@example.org"
    # Géocodage (abstraction fournisseur : Nominatim par défaut, remplaçable)
    geocoder_url: str = "https://nominatim.openstreetmap.org/search"
    geocoder_enabled: bool = True
    # Antivirus ClamAV (facultatif)
    clamav_host: str = ""
    clamav_port: int = 3310

    @property
    def is_prod(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_prod and s.secret_key.startswith("change-me"):
        raise RuntimeError("OR_SECRET_KEY must be set in production")
    return s

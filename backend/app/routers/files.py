"""Stockage des pièces jointes : privé par défaut (RG-08), validation du type réel, taille plafonnée, antivirus optionnel."""
import hashlib, uuid
from fastapi import UploadFile
from sqlalchemy.orm import Session
from ..errors import err
from ..models import Attachment, Report, User
from .. import services, settings_store


async def store_attachment(db: Session, report: Report, file: UploadFile, user: User | None) -> Attachment:
    max_mb = settings_store.get(db, "max_upload_mb")
    allowed = settings_store.get(db, "allowed_types")
    data = await file.read(max_mb * 1024 * 1024 + 1)
    if len(data) > max_mb * 1024 * 1024:
        raise err(413, "file_too_large", max_mb=max_mb)
    if not data:
        raise err(422, "empty_file")
    mime = services.sniff_mime(data)  # on ne fait pas confiance au Content-Type déclaré
    if mime is None or mime not in allowed:
        raise err(415, "file_type_not_allowed")
    scan = services.clamav_scan(data)
    internal = f"{uuid.uuid4().hex}"
    (services.upload_dir() / internal).write_bytes(data)
    att = Attachment(report_id=report.id, original_name=(file.filename or "file")[:200].replace("/", "_").replace("\\", "_"),
                     internal_name=internal, mime=mime, size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                     scan_status=scan, user_id=user.id if user else None)
    db.add(att)
    db.flush()
    return att

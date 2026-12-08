#!/usr/bin/env bash
# Sauvegarde chiffrée quotidienne (ENF-05). Usage : BACKUP_PASSPHRASE=... ./scripts/backup.sh [dossier]
# À planifier (cron) puis à COPIER HORS SITE ; tester la restauration régulièrement (restore.sh).
set -euo pipefail
OUT="${1:-./backups}"; mkdir -p "$OUT"; TS=$(date -u +%Y%m%dT%H%M%SZ)
: "${BACKUP_PASSPHRASE:?définir BACKUP_PASSPHRASE}"
docker compose exec -T db pg_dump -U openrescue -Fc openrescue | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_PASSPHRASE -out "$OUT/db-$TS.dump.enc"
docker compose exec -T backend tar -C /data -cf - uploads | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_PASSPHRASE -out "$OUT/uploads-$TS.tar.enc"
find "$OUT" -name '*.enc' -mtime +30 -delete
echo "Sauvegarde terminée : $OUT ($TS)"

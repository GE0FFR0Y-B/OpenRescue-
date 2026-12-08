#!/usr/bin/env bash
# Restauration. Usage : BACKUP_PASSPHRASE=... ./scripts/restore.sh backups/db-XXXX.dump.enc [backups/uploads-XXXX.tar.enc]
# ATTENTION : écrase la base courante. Pour un test : l'exécuter sur un environnement de préproduction.
set -euo pipefail
: "${BACKUP_PASSPHRASE:?définir BACKUP_PASSPHRASE}"
openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_PASSPHRASE -in "$1" | docker compose exec -T db pg_restore -U openrescue -d openrescue --clean --if-exists
if [ -n "${2:-}" ]; then openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_PASSPHRASE -in "$2" | docker compose exec -T backend tar -C /data -xf -; fi
echo "Restauration terminée. Vérifiez : /health et le journal d'audit (Administration > Vérifier l'intégrité)."

# Supervision (ENF-01, §17.2)
- Sonde HTTP : `GET /health` (200 `{"status":"ok"}`) à surveiller toutes les minutes (UptimeRobot, Prometheus blackbox, etc.).
- Alertes recommandées : indisponibilité > 2 min, taux d'erreurs 5xx > 2 %, latence p95 > 800 ms, disque > 80 %, échec de sauvegarde.
- Logs : sortie standard des conteneurs (`docker compose logs -f backend`) → à centraliser (Loki/ELK).

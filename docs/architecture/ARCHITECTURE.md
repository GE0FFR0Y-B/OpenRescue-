# Architecture technique

## 1. Vue d'ensemble
```mermaid
flowchart LR
  B[Navigateur<br/>React + Leaflet] -- HTTPS --> N[nginx<br/>statique + proxy + CSP]
  N -- /api/v1 --> A[FastAPI<br/>règles métier, RBAC, audit]
  A --> D[(PostgreSQL / PostGIS)]
  A --> F[(Stockage privé<br/>pièces jointes)]
  A -. option .-> C[ClamAV]
  A -. option .-> S[SMTP]
  A -. option .-> G[Géocodeur]
  B -. tuiles .-> T[Fournisseur de tuiles]
```
| Couche | Choix | Remarque |
|---|---|---|
| Frontend | React 18 + Vite, react-router, Leaflet + markercluster | JavaScript (JSX) ; i18n maison FR/EN |
| API | FastAPI + SQLAlchemy 2, OpenAPI sous `/api/v1` | `docs/api/openapi.json` exporté |
| Base | PostgreSQL 16 + PostGIS (conteneur) ; SQLite pour dev/tests | Voir « écarts » |
| Fichiers | Disque privé (volume) ; interface compatible S3 à écrire si besoin | Accès uniquement via l'API authentifiée |
| Tâches | `BackgroundTasks` + table `outbox` (reprises ×3) | Celery/RQ non nécessaires à ce volume |
| Temps réel | Rafraîchissement périodique (20–30 s) | Repli prévu par le cahier ; SSE/WebSocket = évolution |
| Déploiement | Docker Compose, conteneurs non privilégiés, FS en lecture seule | CI GitHub Actions |

## 2. Structure du dépôt
```
openrescue/
  backend/app/    config, db, models, rules (RBAC + statuts), security, audit, notify, services,
                  routers/ (auth, public, reports, assignments, teams, mapdash, notifications, admin), seed
  backend/tests/  recette automatisée T01–T10 + règles de gestion
  frontend/src/   pages/, components/, i18n/ (fr.js, en.js), api.js, auth.jsx
  infra/          sql/init.sql, monitoring/, reverse-proxy (nginx dans frontend/)
  scripts/        backup.sh, restore.sh, dev.sh
  docs/           guides, architecture, procédures, api/openapi.json
  .github/workflows/ci.yml
```

## 3. Cas d'utilisation
```mermaid
flowchart TB
  Dec((Déclarant)) --> U1[Signaler] & U2[Suivre / répondre]
  Op((Opérateur)) --> U3[Traiter la file] & U4[Qualifier / doublons] & U5[Proposer affectation] & U6[Carte]
  Sup((Superviseur)) --> U7[Confirmer / réaffecter] & U8[Résoudre / clôturer] & U9[Tableau de bord / exports]
  Eq((Équipe)) --> U10[Accepter / avancement]
  Adm((Admin)) --> U11[Comptes, référentiels, paramètres]
  Aud((Auditeur)) --> U12[Consultation masquée / audit]
```

## 4. Modèle de données (conceptuel)
```mermaid
erDiagram
  USER }o--|| TEAM : "membre de"
  USER ||--o{ SESSION : ouvre
  REPORT }o--|| CATEGORY : "est de"
  REPORT }o--o| ZONE : "situé dans"
  REPORT ||--o{ REPORT_EVENT : historise
  REPORT ||--o{ REPORT_MESSAGE : "notes / messages"
  REPORT ||--o{ ATTACHMENT : joint
  REPORT ||--o{ ASSIGNMENT : "affecté par"
  REPORT ||--o{ REPORT_LINK : "relié / fusionné"
  TEAM ||--o{ ASSIGNMENT : reçoit
  TEAM }o--o| ZONE : couvre
  USER ||--o{ NOTIFICATION : reçoit
  AUDIT_LOG }o--o| USER : "action de"
```
Localisation = colonnes de `REPORT` (adresse, latitude, longitude WGS84, précision, source, `accuracy_m`) plutôt qu'une table séparée (relation 1-1). Clés primaires **UUID**, index sur référence, statut, date, catégorie, zone. `AUDIT_LOG` est chaîné par hachage SHA-256 (`prev_hash`/`hash`).

## 5. Séquence : du signalement à la clôture
```mermaid
sequenceDiagram
  actor D as Déclarant
  participant API
  actor O as Opérateur
  actor S as Superviseur
  actor E as Resp. équipe
  D->>API: POST /public/reports (Idempotency-Key)
  API-->>D: 201 référence + code de suivi (après enregistrement)
  API-->>O: notification neutre « new_report »
  O->>API: PATCH status → verifying → qualified (audité)
  O->>API: POST /reports/{id}/assignments (proposed)
  S->>API: POST /assignments/{id}/confirm (humain) → sent, statut « assigned »
  API-->>E: notification neutre « new_assignment »
  E->>API: respond(accept) → « in_progress », puis progress: en_route / on_site / done
  S->>API: PATCH status → resolved (motif) → closed (motif)
  D->>API: POST /public/track → état simplifié
```

## 6. Déploiement
```mermaid
flowchart LR
  I((Internet)) --> RP[Reverse proxy TLS]
  subgraph Docker Compose
    RP --> FE[frontend nginx :8080]
    FE --> BE[backend :8000]
    BE --> DB[(db postgis)]
    BE --> UP[(volume uploads)]
    BE -.profil av.-> AV[clamav]
  end
```

## 7. Écarts et choix par rapport au cahier des charges
| Sujet | Choix | Raison / évolution |
|---|---|---|
| TypeScript « recommandé » | JavaScript (JSX) | Simplicité de livraison ; migration progressive possible |
| PostGIS | Extension activée dans le conteneur ; distances (Haversine) et zones (emprises rectangulaires) calculées en Python/SQL standard | Fonctionne aussi sous SQLite. Production : colonnes `geometry`, polygones de zones, index GIST |
| Migrations | `create_all` au démarrage | Introduire Alembic avant la 1re évolution de schéma en production |
| Celery/Redis | Non utilisés | `BackgroundTasks` + `outbox` suffisent au pilote ; point d'extension : `notify.deliver_outbox` |
| SMS | **Non implémenté** (dépend d'un prestataire/budget/règles locales, §15) | Brancher un prestataire dans `notify.deliver_outbox` (canal `sms` déjà prévu dans `outbox`) |
| WebSocket/SSE | Polling | Prévu comme repli par le cahier |
| Stockage objet S3 | Disque privé | Remplacer `routers/files.py` + `routers/reports.download` |
| Plusieurs rôles par utilisateur | Un rôle par compte | Simplifie le moindre privilège ; extension possible |
| Rate limiting | En mémoire (par instance) | Multi-instances : Redis |
| Brouillon local hors ligne | Non | Risque de confidentialité sur l'appareil (§13.1) |

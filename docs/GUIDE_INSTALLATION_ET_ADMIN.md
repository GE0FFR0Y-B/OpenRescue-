# Guide d'installation, d'exploitation et d'administration

## 1. Prérequis
| Usage | Outils |
|---|---|
| Développement / démo | Python 3.11+, Node.js 20+ (SQLite, aucune base à installer) |
| Production | Docker + Docker Compose v2, un nom de domaine, un reverse proxy TLS (Caddy, Traefik, nginx…) devant le conteneur `frontend` |

## 2. Installation locale (démo)
Voir le §1 du [guide d'utilisateur](GUIDE_UTILISATEUR.md). Tests : `make test` (ou `cd backend && python -m pytest -q` puis `cd frontend && npm test`).

## 3. Mise en production avec Docker
```bash
cp .env.example .env
#   DB_PASSWORD  : mot de passe PostgreSQL robuste
#   SECRET_KEY   : python -c "import secrets;print(secrets.token_urlsafe(48))"   (le démarrage est refusé si elle reste « change-me »)
#   PUBLIC_BASE_URL : URL publique en HTTPS (utilisée dans les e-mails et CORS)
docker compose up -d --build
# Créer le PREMIER administrateur (pas de compte de démo en production) :
docker compose exec backend python -m app.seed --bootstrap-admin admin@votre-organisme.org
#   → affiche un mot de passe temporaire ; connexion, changement obligatoire, puis activation de la MFA.
```
- L'interface est servie sur `:8080` (conteneur non privilégié). **Placez un reverse proxy TLS devant** : HTTPS est obligatoire (§11.2 du cahier des charges).
- `OR_ENV=production` désactive `/docs`, `/openapi.json` et l'endpoint `/admin/outbox` (liens de réinitialisation visibles seulement en développement).
- `REQUIRE_MFA_PRIVILEGED=true` (défaut du compose) impose la MFA aux superviseurs et administrateurs **côté serveur**.
- **Ne lancez jamais `--demo` en production.**

### Premiers réglages (Administration)
1. **Paramètres → Numéros d'urgence affichés** : adaptez au territoire du pilote (exemple fourni : France/UE) — **à faire valider par les services compétents**.
2. **Paramètres → Fuseau horaire**, durée de conservation, taille et types de fichiers.
3. **Catégories** et **Zones** de votre pilote (libellés FR **et** EN).
4. **Comptes** : créez opérateurs, superviseurs, équipes (page *Équipes*) puis responsables/membres rattachés à une équipe.
5. **E-mails** (facultatif) : renseignez `SMTP_*` dans `.env`, `docker compose up -d`, puis cochez *Activer l'envoi d'e-mails*. Sans SMTP, les messages sont seulement journalisés (table `outbox`).

## 4. Configuration (variables `OR_*`)
| Variable | Défaut | Rôle |
|---|---|---|
| `OR_ENV` | `dev` | `production` durcit (docs API désactivées, secret obligatoire) |
| `OR_DATABASE_URL` | SQLite local | `postgresql+psycopg2://user:pass@host:5432/openrescue` |
| `OR_SECRET_KEY` | — | Signature des jetons (obligatoire en production) |
| `OR_INACTIVITY_MINUTES` | 30 | Expiration après inactivité |
| `OR_TOKEN_MAX_HOURS` | 12 | Durée de vie maximale d'une session |
| `OR_MAX_FAILED_LOGINS` / `OR_LOCKOUT_MINUTES` | 5 / 15 | Verrouillage temporaire |
| `OR_REQUIRE_MFA_PRIVILEGED` | `false` (dev) | MFA obligatoire superviseur/admin |
| `OR_UPLOAD_DIR` | `./uploads` | Stockage privé des pièces jointes |
| `OR_GEOCODER_URL` / `OR_GEOCODER_ENABLED` | Nominatim / `true` | Fournisseur de géocodage (remplaçable, désactivable) |
| `OR_CLAMAV_HOST` / `OR_CLAMAV_PORT` | vide / 3310 | Antivirus ClamAV (profil `av`) |
| `OR_SMTP_*`, `OR_PUBLIC_BASE_URL`, `OR_CORS_ORIGINS`, `OR_RATE_LIMIT_ENABLED` | | voir `backend/app/config.py` |

Frontend (au *build*) : `VITE_TILE_URL` et `VITE_TILE_ATTRIBUTION` pour changer de fournisseur de tuiles (pensez à adapter `img-src` dans `frontend/nginx.conf`).
> **Fonds de carte** : les tuiles publiques d'OpenStreetMap ont une politique d'usage limitant le trafic. Pour un pilote réel, utilisez un fournisseur contractuel ou un serveur de tuiles dédié.

## 5. Sauvegarde et restauration
```bash
export BACKUP_PASSPHRASE='phrase-secrète-longue'
./scripts/backup.sh ./backups        # base (pg_dump) + pièces jointes, chiffrées AES-256 ; purge > 30 jours
./scripts/restore.sh backups/db-AAAAMMJJTHHMMSSZ.dump.enc backups/uploads-AAAAMMJJTHHMMSSZ.tar.enc
```
- Planifiez `backup.sh` (cron quotidien minimum, plus fréquent selon la criticité) et **copiez hors site**.
- **Testez la restauration** en préproduction à intervalle régulier (critère T09). Après restauration : `/health`, puis *Administration → Journal d'audit → Vérifier l'intégrité*.
- Objectifs **RPO/RTO** : à fixer avec le partenaire opérationnel (cf. [décisions à valider](DECISIONS_A_VALIDER.md)).

## 6. Mise à jour
```bash
git pull && docker compose build && docker compose up -d
```
Le schéma est créé automatiquement au premier démarrage (`create_all`). **Pour les évolutions de schéma en production, introduisez Alembic** (dépendance déjà compatible SQLAlchemy 2) — voir les limites connues.

## 7. Supervision
`GET /health` (sonde), `docker compose logs -f backend`, page publique `/status`. Alertes recommandées : voir `infra/monitoring/README.md`.

## 8. Conservation et anonymisation (RG-12)
*Administration → Paramètres → Lancer l'anonymisation* : pour les dossiers **Clôturés/Annulés** plus anciens que la durée configurée → contact, code de suivi, adresse et description effacés, coordonnées arrondies, messages vidés, fichiers supprimés ; les statistiques restent. À planifier selon la politique validée par le responsable juridique/données.

## 9. Ajouter une langue ou modifier un texte
Les textes sont dans `frontend/src/i18n/fr.js` et `en.js` (mêmes clés). Pour modifier un texte : éditez les deux fichiers. Pour une 3e langue : copiez `en.js` en `xx.js`, traduisez, déclarez-la dans `i18n/index.jsx` (`DICTS`) et ajoutez un bouton dans `Layout.jsx` ; la colonne `lang` des utilisateurs/signalements accepte `fr|en` (adapter les motifs de validation côté API). `npm test` vérifie que toutes les clés utilisées existent dans toutes les langues. Les libellés de **catégories** et **zones** sont saisis en FR/EN dans l'administration.

## 10. Dépannage
| Symptôme | Piste |
|---|---|
| L'API refuse de démarrer (« OR_SECRET_KEY must be set ») | Définir `SECRET_KEY` dans `.env` |
| « Votre rôle exige la MFA » | Activer la MFA dans *Mon profil* ; en cas de perte du téléphone, un administrateur utilise *Réinitialiser MFA* |
| Compte verrouillé | Attendre 15 min ou *Déverrouiller* (admin) |
| Carte grise | Tuiles bloquées/hors ligne : la liste prend le relais ; vérifier `img-src` du CSP et `VITE_TILE_URL` |
| « Recherche d'adresse indisponible » | Géocodeur injoignable : saisie manuelle ; vérifier `OR_GEOCODER_URL`/accès sortant |
| Pièce jointe refusée | Type réel non autorisé (vérifié sur le contenu, pas sur l'extension) ou taille > limite |

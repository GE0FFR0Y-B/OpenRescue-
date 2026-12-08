# OpenRescue

Plateforme web open source de **coordination de signalements d'urgence** : signalement citoyen, traitement par des opérateurs, affectation à des équipes, carte opérationnelle, tableau de bord, audit. **Interface bilingue français / anglais** (commutable à tout moment).

> ⚠️ Outil d'appui, **pas un service d'appel d'urgence**. Il ne remplace pas les numéros officiels et ne garantit aucune intervention. Aucun usage réel sans validation institutionnelle, juridique et de sécurité — voir `docs/DECISIONS_A_VALIDER.md` et `docs/SECURITE_ET_DONNEES.md`.

*English: open-source web platform to coordinate emergency reports — public reporting, operator triage, team assignment, operational map, dashboard, audit. **Fully bilingual FR/EN UI** with a live language switch. Not an emergency call service.*

## Démarrage rapide (démo, sans Docker)
```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m app.seed --demo            # comptes et données FICTIFS
uvicorn app.main:app --reload --port 8000
# 2e terminal
cd frontend && npm install && npm run dev      # → http://localhost:5173
```
Comptes : `operator|supervisor|leader|member|admin|auditor@openrescue.test` — mot de passe `Demo-Pass-2026`.

## Production
`cp .env.example .env` → éditer → `docker compose up -d --build` → `docker compose exec backend python -m app.seed --bootstrap-admin vous@organisme.org`. Détails : `docs/GUIDE_INSTALLATION_ET_ADMIN.md`.

## Documentation
| Document | Contenu |
|---|---|
| `docs/GUIDE_UTILISATEUR.md` (FR) · `docs/USER_GUIDE_EN.md` | **Guide d'utilisation détaillé** par rôle, parcours de démo, droits |
| `docs/GUIDE_INSTALLATION_ET_ADMIN.md` | Installation, configuration, sauvegarde, mise à jour, dépannage, ajout de langue |
| `docs/architecture/ARCHITECTURE.md` | Architecture, diagrammes (cas d'usage, ER, séquence, déploiement), écarts |
| `docs/SECURITE_ET_DONNEES.md` | Mesures de sécurité, minimisation, prérequis avant usage réel |
| `docs/MATRICE_EXIGENCES.md` | Traçabilité exigence → réalisation → preuve, avec état honnête |
| `docs/RECETTE.md`, `docs/RAPPORT_TESTS.md` | Scénarios T01–T10, résultats, PV à compléter |
| `docs/procedures/EXPLOITATION.md` | Sauvegarde, incident, mode dégradé, maintenance |
| `docs/DECISIONS_A_VALIDER.md` | Annexe B et personnalisations |
| `docs/api/openapi.json` | Contrat d'API (aussi `/docs` en dev) |

## Tests
`make test` — 17 tests backend (recette T01–T10 + règles de gestion) et contrôle de parité des 451 clés de traduction FR/EN.

## Licence
À définir par le porteur du projet (le cahier des charges prévoit une licence open source ; ajouter un fichier `LICENSE`, ex. AGPL-3.0 ou Apache-2.0).

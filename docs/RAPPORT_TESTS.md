# Rapport de tests

Exécuté le 2026-11-20 (UTC) — Python 3.12.3, Node v22.23.5.

## Backend (pytest)
```
tests/test_acceptance.py::test_T01_valid_report PASSED                   [  5%]
tests/test_acceptance.py::test_T01b_idempotency PASSED                   [ 11%]
tests/test_acceptance.py::test_T02_missing_fields PASSED                 [ 17%]
tests/test_acceptance.py::test_T03_role_visibility PASSED                [ 23%]
tests/test_acceptance.py::test_T04_status_transitions_and_audit PASSED   [ 29%]
tests/test_acceptance.py::test_T05_team_cannot_open_unassigned PASSED    [ 35%]
tests/test_acceptance.py::test_T06_map_unavailable_text_still_works PASSED [ 41%]
tests/test_acceptance.py::test_T07_forbidden_file PASSED                 [ 47%]
tests/test_acceptance.py::test_T08_disable_account_revokes_session PASSED [ 52%]
tests/test_acceptance.py::test_T10_duplicates_no_auto_merge PASSED       [ 58%]
tests/test_acceptance.py::test_full_workflow_assignment PASSED           [ 64%]
tests/test_acceptance.py::test_auth_lockout_mfa_password PASSED          [ 70%]
tests/test_acceptance.py::test_exports_minimised_and_rbac PASSED         [ 76%]
tests/test_acceptance.py::test_audit_chain_tamper_detection PASSED       [ 82%]
tests/test_acceptance.py::test_retention_anonymizes PASSED               [ 88%]
tests/test_acceptance.py::test_forgot_password_no_enumeration PASSED     [ 94%]
tests/test_acceptance.py::test_mfa_enforced_for_privileged PASSED        [100%]
======================== 17 passed, 1 warning in 13.91s ========================
```

## Frontend
- `npm test` : 451 clés FR / 451 clés EN, 25 fichiers analysés.
- `npm run build` : réussi.
- Parcours navigateur (Chromium, Playwright) : changement FR↔EN, signalement public, suivi, connexion opérateur, fiche dossier, carte, connexion responsable d'équipe sur écran 390 px sans débordement horizontal.

## Non vérifié dans cet environnement
- Docker / docker compose (images non construites ici), PostgreSQL/PostGIS réel (tests sous SQLite).
- ClamAV, SMTP réel, géocodeur et tuiles externes (pas d'accès réseau sortant).
- Charge, performance, audit d'accessibilité (WCAG) et test d'intrusion.
- Restauration de sauvegarde (T09).

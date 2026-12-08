# Recette — scénarios T01 à T10 (cahier des charges §16.2)

Les scénarios sont **automatisés** dans `backend/tests/test_acceptance.py` (`cd backend && python -m pytest -v`). Le résultat de la dernière exécution est dans `RAPPORT_TESTS.md`.

| N° | Scénario | Test automatisé | Résultat attendu |
|---|---|---|---|
| T01 | Signalement valide | `test_T01_valid_report`, `test_T01b_idempotency` | Référence + code ; pas de localisation côté déclarant ; pas de doublon sur double envoi |
| T02 | Champ obligatoire manquant | `test_T02_missing_fields` | Erreur explicite, rien d'enregistré |
| T03 | Visibilité selon les droits | `test_T03_role_visibility` | Auditeur masqué, admin sans accès aux dossiers, anonyme refusé |
| T04 | Changement de statut | `test_T04_status_transitions_and_audit` | Transition contrôlée, motif exigé, audit chaîné |
| T05 | Dossier non affecté ouvert par une équipe | `test_T05_team_cannot_open_unassigned` | Refus + événement `security.access_denied` |
| T06 | Carte indisponible | `test_T06_map_unavailable_text_still_works` | Saisie textuelle OK ; géocodeur en erreur propre (+ bascule liste côté interface) |
| T07 | Fichier interdit | `test_T07_forbidden_file` | Rejeté (415), fichier valide accepté |
| T08 | Compte désactivé | `test_T08_disable_account_revokes_session` | Session révoquée, connexion refusée, re-confirmation du mot de passe admin |
| T09 | Restauration de sauvegarde | **manuel** (`scripts/restore.sh`, procédure §A) | Données restaurées selon RPO/RTO — *à exécuter en préproduction* |
| T10 | Doublons | `test_T10_duplicates_no_auto_merge` | Doublon signalé, aucune fusion automatique, fusion motivée conservant les références |

Tests complémentaires : workflow complet affectation→clôture, verrouillage/MFA/politique de mot de passe, MFA imposée au serveur, exports minimisés, altération du journal d'audit, anonymisation, réinitialisation de mot de passe.

## Procès-verbal de recette (à compléter)
| Critère de réception (§16.3) | Statut | Visa |
|---|---|---|
| Scénarios critiques réussis ou dérogation écrite | | |
| Aucune vulnérabilité critique/élevée connue | | |
| Rôles, procédures, textes d'information, durées validés | | |
| Procédures d'exploitation, sauvegarde, incident documentées | | |
| Utilisateurs pilotes formés, retours bloquants traités | | |

| Partie prenante | Nom / fonction | Date | Signature |
|---|---|---|---|
| Maître d'ouvrage | | | |
| Responsable métier | | | |
| Responsable technique | | | |
| Référent sécurité / données | | | |

# Matrice de traçabilité des exigences

Légende : ✔ implémenté et vérifié (test automatisé ou parcours navigateur) · ◐ implémenté en partie / non vérifié dans l'environnement de livraison · ✖ non implémenté (justification) · 📋 dépend d'une décision ou d'une mesure à réaliser avec les partenaires.

| Exigence | État | Où / preuve |
|---|:-:|---|
| **7.1** Connexion + politique de mot de passe | ✔ | `routers/auth.py`, `security.validate_password` ; `test_auth_lockout_mfa_password` |
| 7.1 Réinitialisation par canal vérifié | ✔ | lien 30 min à usage unique via e-mail/outbox ; `test_forgot_password_no_enumeration` (SMTP réel non testé ◐) |
| 7.1 Activation / désactivation / verrouillage | ✔ | T08 ; verrouillage 5 échecs/15 min |
| 7.1 MFA obligatoire privilégiés (TOTP) | ✔ | `deps.require` (serveur) ; `test_mfa_enforced_for_privileged` |
| 7.1 Sessions : expiration, révocation à distance | ✔ | table `sessions`, `token_version` ; T08 |
| 7.1 Rôles et permissions | ✔ | `rules.py` ; T03, T05 |
| **7.2** Formulaire court, mobile, consignes officielles, consentement | ✔ | `NewReport.jsx`, bandeau d'urgence ; T01, T02 |
| 7.2 Pièces jointes : formats, taille, antivirus | ◐ | type réel (signature), taille : T07 ✔ ; ClamAV optionnel codé mais **non testé** contre un vrai `clamd` |
| **7.3** Liste paginée, recherche, filtres | ✔ | `GET /reports` ; parcours navigateur |
| 7.3 Doublons sans fusion auto ; liaison après vérification ; notes séparées ; historique | ✔ | T10 ; `report_messages` ; `report_events` |
| **7.4** 9 statuts + transitions contrôlées | ✔ | `rules.TRANSITIONS` ; T04 ; `test_full_workflow_assignment` |
| **7.5** Équipes, affectation confirmée par un humain, horodatage, états, réaffectation motivée | ✔ | `routers/assignments.py` ; `test_full_workflow_assignment` |
| 7.5 Pas d'exposition des positions individuelles | ✔ | aucune donnée de position collectée pour les intervenants |
| **7.6** Carte, légende accessible, fiche au clic, zoom, recherche d'adresse, point manuel, précision, regroupement, alternative liste | ✔ | `MapView.jsx`, `MapPage.jsx` ; recherche d'adresse dépend d'un service externe ◐ (non joignable depuis l'environnement de test) |
| 7.6 Coordonnées jamais publiques / arrondies hors vue opérationnelle | ✔ | `services.ser_report` ; T03 |
| **7.7** Tableau de bord, délais, charge, exports CSV/PDF minimisés | ✔ | `mapdash.py` ; `test_exports_minimised_and_rbac` |
| **7.8** Comptes, équipes, catégories, zones, paramètres, audit, limites fichiers, conservation | ✔ | `routers/admin.py` |
| 7.8 Modèles de notification et seuils d'alerte internes **paramétrables** | ✖ | gabarits fixes dans le code (bilingues) ; paramétrage = évolution |
| 7.8 Activation/désactivation des intégrations | ◐ | e-mail activable en interface ; géocodeur/antivirus par variables d'environnement |
| **RG-01** référence unique non réutilisable | ✔ | `services.new_reference` |
| RG-02 UTC serveur, affichage dans le fuseau configuré | ✔ | `UTCDateTime`, `Intl` + paramètre `timezone` |
| RG-03 clôture réservée + motif | ✔ | T04, workflow |
| RG-04 modifications sensibles auditées | ✔ | `audit.log` ; T04 |
| RG-05 priorité suggérée ≠ intervention | ✔ | affectation toujours confirmée humainement |
| RG-06 fusion validée, références conservées | ✔ | T10 |
| RG-07 minimisation | ✔ | exports, notifications, vues par rôle |
| RG-08 pièces privées | ✔ | téléchargement authentifié et audité |
| RG-09 équipes : missions attribuées seulement | ✔ | T05 |
| RG-10 carte indisponible ≠ blocage | ✔ | T06 ; bascule liste |
| RG-11 notifications neutres | ✔ | `test_full_workflow_assignment` (aucune donnée sensible) |
| RG-12 conservation / effacement | ◐📋 | anonymisation outillée (`test_retention_anonymizes`) ; **durées à valider** par le juridique |
| **§10.3 / ENF-07** WCAG 2.2 AA | ◐ | pratiques appliquées (clavier, focus, contrastes, libellés, texte+icône, alternative liste) ; **audit automatisé + manuel à réaliser** |
| ENF-01/02/04 disponibilité, p95, montée en charge | 📋 | à mesurer en environnement cible (aucun test de charge réalisé) |
| ENF-03/10 multi-écrans / navigateurs | ◐ | CSS responsive ; vérifié sur Chromium uniquement |
| ENF-05/06 sauvegardes, RPO/RTO | ◐📋 | scripts fournis, **restauration non testée ici** ; objectifs à fixer |
| ENF-08 journal protégé contre les modifications | ✔ | chaîne SHA-256 ; `test_audit_chain_tamper_detection` (une altération en base est détectée, pas empêchée : prévoir un compte DB en insertion seule en production) |
| ENF-09 dégradation si carte indisponible | ✔ | T06 |
| §12 Hash des mots de passe, CSRF/XSS/SQLi, limitation de débit, TLS, secrets | ✔/◐ | bcrypt ; jetons en en-tête `Authorization` (pas de cookie → pas de CSRF) ; ORM paramétré ; CSP ; débit en mémoire ; TLS = reverse proxy à fournir |
| §13.1 Page d'état, pas de faux « envoyé » | ✔ | `/status`, confirmation après 201 |
| §15 Notifications interne ✔ / e-mail ◐ / SMS ✖ | ◐ | voir ARCHITECTURE §7 |
| §21 Livrables | ◐ | code, Docker, CI, OpenAPI, guides, procédures, matrice, modèles ✔ ; **maquettes graphiques, audit de sécurité externe, PV signé, formation** = hors périmètre de ce livrable |
| **Ajout** Bilingue FR/EN commutable | ✔ | `frontend/src/i18n`, `npm test` (451 clés identiques) |

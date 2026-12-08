# Sécurité, confidentialité et conformité

## Mesures en place
| Domaine | Mesure |
|---|---|
| Authentification | bcrypt (coût 12) ; politique 10 car. ; verrouillage 5 échecs/15 min ; réponse identique pour compte inexistant ; MFA TOTP (obligatoire superviseur/admin si `OR_REQUIRE_MFA_PRIVILEGED`) |
| Sessions | JWT signé + **ligne de session côté serveur** : expiration après inactivité (30 min), révocation à distance, invalidation au changement de mot de passe/rôle/désactivation (`token_version`) |
| Autorisation | RBAC par permissions (`rules.py`), moindre privilège, périmètre « missions attribuées » pour les équipes ; 404 identique pour « inexistant » et « interdit » + événement `security.access_denied` |
| Entrées | Pydantic (schéma, bornes, motifs), ORM paramétré (pas de SQL concaténé), React échappe le HTML (aucun `dangerouslySetInnerHTML`) |
| Fichiers | type réel vérifié par signature, liste blanche, taille plafonnée, nom interne aléatoire (aucun chemin utilisateur), stockage privé, `nosniff`, `Content-Disposition`, ClamAV optionnel |
| Débit / abus | limitation par IP : connexion, création de signalement, suivi, géocodage, mot de passe oublié ; `Idempotency-Key` contre les doubles envois |
| En-têtes | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` (API) ; CSP stricte dans nginx |
| SSRF | le géocodeur est appelé avec une URL **fixée par configuration**, jamais fournie par l'utilisateur |
| Code de suivi | 12 caractères (~60 bits) généré par `secrets`, stocké **haché** (SHA-256) ; non récupérable ; erreur unique « référence ou code incorrect » |
| Audit | connexions, échecs, consultations auditeur, téléchargements, exports, tous les changements sensibles ; **chaîne de hachage** vérifiable en interface |
| Secrets | variables d'environnement ; démarrage refusé en production avec la clé par défaut ; `.env` ignoré par Git |
| Conteneurs | utilisateur non root, FS en lecture seule, `no-new-privileges`, image nginx non privilégiée |

## Minimisation (RG-07)
Le formulaire public ne demande **aucune donnée médicale** ni identité obligatoire. Contact facultatif + consentement. Notifications et e-mails : texte neutre sans adresse ni identité. Exports : agrégés (pas de description/contact/coordonnées). Auditeur : contact et pièces masqués, coordonnées arrondies.

## À faire avant tout usage réel (hors code)
1. Désigner le **responsable de traitement**, la **finalité**, la **base légale** ; adapter la page *Confidentialité* (texte de démonstration).
2. Fixer les **durées de conservation** (puis planifier l'anonymisation).
3. Réaliser une **AIPD / analyse d'impact** si le pays de déploiement l'exige.
4. **Test d'intrusion / audit de sécurité** et revue des dépendances (`pip-audit`, `npm audit` dans la CI).
5. TLS, durcissement système, sauvegardes chiffrées **hors site**, supervision.
6. Compte de base de données de l'application **sans droit de modification** sur `audit_log` (la chaîne détecte l'altération, elle ne l'empêche pas).
7. Valider les **numéros d'urgence** affichés et les procédures de repli avec les services de secours.

## Limites connues
Limitation de débit en mémoire ; jeton stocké en `sessionStorage` (compromis simple, atténué par CSP stricte et absence de HTML injecté) ; pas de SMS ; pas de chiffrement applicatif des champs (chiffrement disque/sauvegardes recommandé) ; aucune validation par des tiers à ce jour.

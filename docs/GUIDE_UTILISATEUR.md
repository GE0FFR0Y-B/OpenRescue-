# OpenRescue — Guide d'utilisation détaillé

> **À lire en premier.** OpenRescue est un outil d'appui à la coordination. Il **ne remplace pas** les numéros d'urgence officiels (112, 15, 17, 18 selon le pays) et **ne promet aucune intervention ni délai**. En cas de danger immédiat : appelez d'abord les secours.

*(English version: [USER_GUIDE_EN.md](USER_GUIDE_EN.md))*

## Sommaire
1. [Démarrage rapide](#1-démarrage-rapide)
2. [Changer de langue (français / anglais)](#2-changer-de-langue)
3. [Déclarant (citoyen)](#3-déclarant-citoyen)
4. [Opérateur de coordination](#4-opérateur-de-coordination)
5. [Superviseur](#5-superviseur)
6. [Responsable et membre d'équipe](#6-responsable-et-membre-déquipe)
7. [Administrateur](#7-administrateur)
8. [Auditeur / observateur](#8-auditeur--observateur)
9. [Compte, mot de passe, MFA, sessions](#9-compte-mot-de-passe-mfa-sessions)
10. [Notifications](#10-notifications)
11. [Accessibilité et mode dégradé](#11-accessibilité-et-mode-dégradé)
12. [Questions fréquentes](#12-questions-fréquentes)
13. [Tableau des droits par rôle](#13-tableau-des-droits-par-rôle)

---

## 1. Démarrage rapide

### Lancer l'application en démonstration (sans Docker)
Prérequis : Python 3.11+ et Node.js 20+.

```bash
# 1) Backend (terminal 1)
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m app.seed --demo                              # crée la base SQLite + comptes FICTIFS
uvicorn app.main:app --reload --port 8000

# 2) Frontend (terminal 2)
cd frontend
npm install
npm run dev                                            # http://localhost:5173
```
Ou, sous Linux/macOS : `./scripts/dev.sh` (fait les deux).

Ouvrez **http://localhost:5173**. La documentation interactive de l'API est sur http://localhost:8000/docs.

### Comptes de démonstration
Mot de passe commun : **`Demo-Pass-2026`**

| Identifiant | Rôle |
|---|---|
| `operator@openrescue.test` | Opérateur |
| `supervisor@openrescue.test` | Superviseur |
| `leader@openrescue.test` | Responsable d'équipe (Équipe Alpha) |
| `member@openrescue.test` | Membre d'équipe (Équipe Alpha, interface en anglais) |
| `admin@openrescue.test` | Administrateur |
| `auditor@openrescue.test` | Auditeur (interface en anglais) |

> Ces comptes et les 7 signalements de démonstration sont **fictifs**. Ne les utilisez jamais en production (voir le guide d'installation).

### Parcours de démonstration en 5 minutes
1. En navigateur privé, ouvrez `/report`, créez un signalement → notez la **référence** et le **code de suivi**.
2. Connectez-vous en **opérateur** : le dossier apparaît dans la file. Passez-le **En vérification** puis **Qualifié**.
3. Connectez-vous en **superviseur** : proposez l'**Équipe Alpha** et cliquez **Proposer et confirmer l'envoi**.
4. Connectez-vous en **responsable** : onglet *Mes missions* → **Accepter** → *En route* → *Sur site* → *Terminé*.
5. Superviseur : passez le dossier **Résolu** puis **Clôturé** (motif obligatoire).
6. Retournez sur `/track` avec la référence et le code : l'état simplifié a suivi chaque étape.

---

## 2. Changer de langue
- Le sélecteur **FR | EN** est dans l'en-tête, sur **toutes** les pages (y compris avant connexion). Le changement est **immédiat**, sans rechargement ni perte de saisie.
- Votre choix est mémorisé sur l'appareil ; une fois connecté, il est aussi enregistré dans votre profil (et retrouvé sur un autre appareil).
- À la première visite, la langue du navigateur est utilisée (français si le navigateur est en français, sinon anglais).
- Tout est traduit : menus, formulaires, messages d'erreur, statuts, notifications, exports PDF, et les libellés des catégories/zones (champs « Libellé FR / Label EN » en administration).
- Les dates sont affichées au format de la langue choisie, dans le fuseau horaire configuré par l'administrateur.

---

## 3. Déclarant (citoyen)

Aucun compte n'est nécessaire.

### 3.1 Faire un signalement (`Signaler`)
1. **Lisez le bandeau d'urgence** en haut de chaque page : appelez les secours si quelqu'un est en danger.
2. **Catégorie** *(obligatoire)* : incendie, accident, inondation, danger collectif, etc.
3. **Description** *(obligatoire, 10 caractères minimum)* : restez factuel — ce que vous voyez, où, quand. N'indiquez pas de noms ni de données médicales inutiles.
4. **Lieu** *(au moins une indication)* — trois façons, combinables :
   - saisir une **adresse ou un repère** (ex. « devant la pharmacie, rue X ») ;
   - **« Utiliser ma position »** : votre navigateur vous demande une autorisation explicite ; la position n'est jamais suivie en continu ;
   - **cliquer sur la carte** (le marqueur est déplaçable) ou **rechercher une adresse**.
   La **précision** est affichée : *exacte*, *approximative* ou *inconnue*.
5. **Date et heure** estimées (par défaut : maintenant).
6. **Photo ou document** *(facultatif)* : JPEG, PNG, WebP ou PDF, taille limitée (5 Mo par défaut). Le fichier est privé et analysé.
7. **Contact** *(facultatif)* : une adresse e-mail pour recevoir des demandes de précision. Si vous en indiquez une, vous devez **cocher le consentement**.
8. **Envoyer le signalement**.

### 3.2 Confirmation
L'écran de confirmation n'apparaît **qu'une fois le signalement enregistré par le serveur**. Il affiche :
- la **référence** (ex. `OR-20261120-HP52Z`) ;
- le **code de suivi** (ex. `YH3H-YSQQ-CEVB`) — **notez-le : il n'est affiché qu'une fois** et n'est pas récupérable.

Si une erreur s'affiche, le signalement n'a pas été enregistré : corrigez, ou appelez les secours en cas de danger. Un double clic accidentel ne crée pas de doublon.

### 3.3 Suivre son dossier (`Suivre un dossier`)
Saisissez la référence et le code. Vous voyez :
- un **état simplifié** : *Reçu → En cours de vérification → En cours de traitement → Information demandée → Traité → Clôturé* (ou *Non confirmé / annulé*) ;
- les **messages** que les opérateurs vous ont adressés et la possibilité de **répondre** ou d'ajouter une précision.

Vous ne voyez jamais l'adresse précise enregistrée, ni les notes internes, ni les équipes mobilisées. L'état est donné à titre informatif, sans garantie de délai.

### 3.4 Si la carte ne charge pas
Pas de panique : la saisie d'une adresse ou d'un repère suffit. Le formulaire fonctionne sans carte.

---

## 4. Opérateur de coordination

Page d'accueil : **File de traitement**.

### 4.1 La file
- Tableau paginé : référence, catégorie, **priorité**, statut, date de réception, zone. Un badge **⚠ vulnérable** signale un dossier à coordonnées masquées hors vue opérationnelle.
- **Filtres** : recherche libre (référence, mot-clé, adresse), statut, catégorie, priorité, zone, tri (*priorité puis ancienneté* par défaut).
- **Actualisation automatique** toutes les 20 s (décochable).
- **Priorités** : `P1` (la plus haute) à `P4`.
  - `P2 ≈` = priorité **suggérée** par la catégorie : une simple **aide de classement**.
  - `P2 ✔` = priorité **validée** par un opérateur.
  - Aucune priorité ne déclenche une intervention : seule une décision humaine le fait.

### 4.2 Saisir un signalement reçu par un autre canal
Bouton **« Saisir un signalement reçu »** (appel, message, etc.) : même formulaire, canal « Téléphone ». À la fin, l'écran donne la référence **et le code de suivi** à communiquer à l'appelant s'il le souhaite.

### 4.3 La fiche dossier
- **Informations** : catégorie, description, lieu (avec précision), zone, contact éventuel, canal.
- **Qualification** : cochez *Personne vulnérable* (masque les coordonnées précises aux vues non opérationnelles), *Information non confirmée*, et **validez la priorité** (P1–P4).
- **Changer le statut** (voir §4.4). Un **motif** est obligatoire pour *Annulé*, *Résolu*, *Clôturé* et pour toute **réouverture**.
- **Doublons potentiels** : dossiers proches (500 m / 3 h par défaut). **Rien n'est fusionné automatiquement.**
  - **Relier** : simple lien entre deux dossiers.
  - **Fusionner** *(motif obligatoire)* : l'autre dossier passe *Annulé* avec la mention « fusionné dans … ». Les deux références et l'historique sont conservés.
- **Messages et notes** : deux canaux strictement séparés.
  - 🔒 **Note interne** : visible du personnel habilité uniquement.
  - ✉ **Message au déclarant** : visible par le déclarant sur sa page de suivi. N'y mettez aucune donnée sensible.
- **Pièces jointes** : téléchargement authentifié et journalisé ; ajout possible.
- **Historique** : chronologie horodatée de chaque changement, avec l'auteur.

### 4.4 Cycle de vie d'un dossier

| Statut | Qui peut le positionner |
|---|---|
| Nouveau | automatique à la réception |
| En vérification, Qualifié, En attente d'information | Opérateur, Superviseur |
| Annulé / non confirmé (motif) | Opérateur, Superviseur |
| Orienté / affecté | **automatique** quand le superviseur confirme l'envoi à une équipe |
| En cours de traitement | **automatique** quand l'équipe accepte |
| Résolu (motif), Clôturé (motif) | **Superviseur uniquement** |
| Réouverture (Résolu/Clôturé/Annulé → En vérification, motif) | **Superviseur uniquement** |

Seules les transitions autorisées sont proposées dans la liste déroulante.

### 4.5 Proposer une affectation
Quand le dossier est **Qualifié** : choisissez une équipe, ajoutez des consignes, **Proposer**. L'équipe **ne voit rien** tant qu'un superviseur n'a pas **confirmé l'envoi** (confirmation humaine obligatoire).

---

## 5. Superviseur

Le superviseur a tous les droits de l'opérateur, plus :

- **Confirmer l'envoi** d'une affectation (ou **Proposer et confirmer** en une action), **annuler** ou **réaffecter** (motif obligatoire, historisé) une affectation ;
- **Résoudre, clôturer et rouvrir** un dossier (motif obligatoire) ;
- **Gérer les équipes** (page *Équipes*) ;
- **Tableau de bord** et **exports**.

### Tableau de bord
- Indicateurs : nombre de signalements, **en attente de traitement**, **délai moyen de 1re prise en compte** (réception → premier changement de statut), **délai moyen de résolution** (réception → « Résolu »).
- Répartitions par **statut, catégorie, zone, jour** et **charge par équipe**. Filtres : période, catégorie.
- **Exports CSV / PDF** (PDF dans la langue active) : données **minimisées** — ni description, ni contact, ni coordonnées. Chaque export est journalisé.

### Carte opérationnelle
- Marqueurs **regroupés** quand ils sont nombreux ; chaque marqueur porte sa **priorité (P1–P4)** et une **couleur ET une forme/texte** par groupe d'état (nouveau, attente d'information, affecté/en cours, résolu/clos).
- Clic sur un marqueur → fiche synthétique à droite, avec lien vers le dossier.
- Filtres statut et catégorie.
- Bouton **Liste** : alternative textuelle complète (utile au clavier, avec un lecteur d'écran, ou si les tuiles de la carte ne chargent pas — bascule automatique).

---

## 6. Responsable et membre d'équipe

Page d'accueil : **Mes missions**. Vous ne voyez **que** les missions envoyées à **votre** équipe (consignes, lieu, description) — ni les contacts des déclarants, ni les notes internes, ni les autres dossiers. Une tentative d'ouvrir un dossier non affecté est refusée **et journalisée**.

**Responsable d'équipe** (peut agir) :
1. **Accepter** ou **Refuser** (motif obligatoire ; le dossier retourne à « Qualifié » et les opérateurs sont informés).
2. Mettre à jour l'avancement : **Reçu → En route → Sur site → Terminé**, ou **Indisponible**. « En route / Sur site / Terminé » exigent d'avoir accepté.
3. Déclarer la **disponibilité de l'équipe** (en haut de la page *Mes missions*).

**Membre d'équipe** : consultation seule.

Aucune position individuelle n'est suivie ni affichée.

---

## 7. Administrateur

Entrée : **Administration**. L'administrateur gère la plateforme **sans accès automatique** aux dossiers sensibles (il ne voit pas la file de signalements).

| Onglet | Fonctions |
|---|---|
| **Comptes** | Créer un compte (rôle, équipe, langue, mot de passe temporaire à changer à la 1re connexion) ; changer le rôle ; activer/désactiver ; déverrouiller ; **révoquer les sessions** ; **réinitialiser la MFA**. |
| **Catégories** | Créer/modifier les catégories (libellés FR et EN, priorité suggérée par défaut, actif/inactif). |
| **Zones** | Zones de compétence (emprise rectangulaire ; polygones PostGIS recommandés en production). |
| **Paramètres** | Taille max. des pièces jointes, types autorisés, **durée de conservation**, fuseau horaire, rayon et fenêtre de détection de doublons, activation des e-mails, **numéros d'urgence affichés** (JSON, à adapter au territoire), lancement de l'**anonymisation**. |
| **Journal d'audit** | Consultation filtrée et **vérification d'intégrité** de la chaîne de hachage. |

**Toute modification de privilège** (création de compte, changement de rôle, désactivation, révocation, anonymisation) demande de **re-saisir votre mot de passe** et est auditée. Vous ne pouvez pas modifier votre propre rôle.

---

## 8. Auditeur / observateur
Lecture seule, **vue masquée** : pas de contact, coordonnées arrondies (≈100 m, ≈1 km pour les personnes vulnérables), pas de pièces jointes, adresse masquée pour les vulnérables. **Chaque consultation de dossier est journalisée.** Accès au tableau de bord (agrégats), à la carte masquée et au journal d'audit.

---

## 9. Compte, mot de passe, MFA, sessions
Menu : cliquez sur votre nom.

- **Mot de passe** : 10 caractères minimum avec majuscule, minuscule et chiffre. Le changer déconnecte toutes vos sessions. *Mot de passe oublié ?* sur la page de connexion envoie un lien valable 30 minutes (la réponse est identique que le compte existe ou non).
- **Verrouillage** : 5 échecs → compte verrouillé 15 minutes (un administrateur peut déverrouiller).
- **MFA (authentification multifacteur)** : *Activer la MFA* → ajoutez la clé affichée dans une application TOTP (Google Authenticator, Aegis, FreeOTP, 1Password…) → saisissez le code à 6 chiffres. Ensuite, chaque connexion demande ce code. **Obligatoire** pour les superviseurs et administrateurs en production (accès bloqué jusqu'à l'activation).
- **Sessions** : liste de vos sessions actives, révocation à distance. Une session expire après **30 minutes d'inactivité**.

## 10. Notifications
La cloche 🔔 indique le nombre de notifications non lues (actualisé toutes les 30 s). Page **Notifications** : liste, *Marquer comme lu*, *Tout marquer comme lu*. Elles sont **neutres** (ex. « Nouvelle mission pour OR-… ») : le détail n'est visible qu'après ouverture sécurisée du dossier. Les notifications identiques sont dédupliquées. Option **e-mail neutre** (si l'administrateur l'a activé) dans la page Notifications.

## 11. Accessibilité et mode dégradé
- Conçu pour **WCAG 2.2 AA** : navigation clavier complète, lien « Aller au contenu », focus visible, contrastes élevés, formulaires étiquetés, erreurs annoncées, **jamais la couleur seule** (icône + texte sur les statuts et priorités), respect de *réduire les animations*, police à lisibilité renforcée.
- La **carte a toujours une alternative liste**.
- **Carte indisponible** : message clair, bascule en liste, formulaire de signalement utilisable avec une adresse textuelle.
- **Réseau indisponible** : un message explicite s'affiche et rappelle d'appeler les secours ; aucun signalement n'est affiché comme « envoyé » s'il n'est pas confirmé par le serveur.
- Page **État du service** (`/status`) en pied de page.

## 12. Questions fréquentes
**J'ai perdu mon code de suivi.** Il n'est pas récupérable (il n'est stocké que sous forme d'empreinte). Refaites un signalement en mentionnant l'ancienne référence dans la description si utile.
**Pourquoi mon statut ne change pas ?** Il évolue quand un opérateur agit ; l'état affiché est volontairement simplifié et sans promesse de délai.
**La recherche d'adresse ne répond pas.** Le service de géocodage est externe et peut être indisponible : saisissez l'adresse à la main ou cliquez sur la carte.
**« Votre session a expiré ».** 30 minutes d'inactivité ou session révoquée : reconnectez-vous.
**« Votre rôle exige la MFA ».** Allez dans *Mon profil* → *Activer la MFA*.

## 13. Tableau des droits par rôle

| Fonction | Déclarant | Opérateur | Superviseur | Resp. équipe | Membre | Admin | Auditeur |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Créer / suivre un signalement | ✔ | ✔ (saisie) | ✔ | | | | |
| Voir tous les dossiers | | ✔ | ✔ | | | | masqué |
| Missions de son équipe | | | | ✔ | ✔ | | |
| Qualifier, valider priorité, notes | | ✔ | ✔ | | | | |
| Proposer une affectation | | ✔ | ✔ | | | | |
| Confirmer / réaffecter | | | ✔ | | | | |
| Accepter / avancement mission | | | | ✔ | | | |
| Résoudre / clôturer / rouvrir | | | ✔ | | | | |
| Carte | | ✔ | ✔ | ses missions | ses missions | | masquée |
| Tableau de bord, exports | | | ✔ | | | agrégats | agrégats |
| Gérer équipes | | | ✔ | dispo. | | ✔ | |
| Comptes, référentiels, paramètres | | | | | | ✔ | |
| Journal d'audit | | | | | | ✔ | ✔ |

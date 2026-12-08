# Décisions à valider avant mise en production (Annexe B) et choix de réalisation

Le cahier des charges rappelle qu'**aucun usage réel** ne doit avoir lieu sans validation institutionnelle, juridique et de sécurité. Valeurs actuelles = **paramètres de démonstration**, tous modifiables.

| # | Question (Annexe B) | Valeur de démonstration | Où la changer |
|---|---|---|---|
| 1 | Organismes partenaires, responsable du service | Équipes fictives | *Équipes* |
| 2 | Territoire et catégories du pilote | Paris (zones fictives) ; 6 catégories | *Zones*, *Catégories* |
| 3 | Canaux officiels affichés par zone | 112/15/17/18 (France/UE) | *Paramètres → Numéros d'urgence* |
| 4 | Qui qualifie / valide la priorité / affecte / clôture | Opérateur qualifie et valide ; **superviseur** confirme l'affectation, résout, clôture, rouvre | `backend/app/rules.py` |
| 5 | Données strictement nécessaires | catégorie, description, lieu, date ; contact facultatif | `ReportIn` (`routers/public.py`) |
| 6 | Base juridique, conservation | 365 jours puis anonymisation manuelle | *Paramètres* |
| 7 | Fournisseur cartographique, budget | OpenStreetMap + Nominatim (usage léger uniquement) | `VITE_TILE_URL`, `OR_GEOCODER_URL` |
| 8 | Canaux de notification, coûts | interne ; e-mail optionnel ; **pas de SMS** | `notify.py` |
| 9 | RPO/RTO, support, disponibilité | non fixés (cible 99,5 %) | contrat de service |
| 10 | Procédures alternatives | modèle en `procedures/EXPLOITATION.md` §D | à compléter |

## Personnalisations ajoutées (en plus du cahier)
- **Interface bilingue FR/EN** commutable à chaud (demandée), y compris PDF, notifications, erreurs, référentiels.
- **Code de suivi + messagerie déclarant ↔ opérateur** (réalise « Suivi déclarant », §10.2, sans compte).
- **Journal d'audit chaîné** (détection d'altération) et vérification en interface.
- **Clés d'idempotence** (double envoi), **drapeau « personne vulnérable »** (masquage), **« information non confirmée »** (§12.3), **priorité suggérée vs validée** distinguées visuellement (RG-05).
- **Anonymisation outillée**, page **État du service**, re-confirmation par mot de passe des actions de privilège.

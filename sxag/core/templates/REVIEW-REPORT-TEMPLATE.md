# Rapport de revue de code — <ticket / lot>

> Modèle à remplir par le reviewer. Supprimer les mentions entre chevrons. Ne jamais y
> inscrire de secret, de jeton, de mot de passe, de valeur de variable d'environnement ni de
> contenu de coffre : désigner l'emplacement, jamais la valeur.
>
> Vocabulaire : un constat est **vérifié** (preuve produite), **déclaré** (affirmé par un
> document) ou **non vérifié**. Le verdict est **technique** ; il ne vaut ni acceptation, ni
> clôture, ni priorisation.

## 1. Identification

| Champ | Valeur |
|---|---|
| Date | <AAAA-MM-JJ> |
| Ticket / lot | <référence> |
| Objectif du ticket | <une phrase> |
| Reviewer | <rôle ou agent> |
| Auteur du diff | <rôle ou agent> |
| Auto-revue ? | <oui / non — si oui, ne compte pas comme revue indépendante> |
| Dépôt | SentinelX (`/home/anonymous/sentinelX`) |
| Branche | <branche> |
| Commit de départ | `<sha court>` |
| Commit examiné | `<sha court>` (identique si aucun commit créé) |

## 2. Périmètre

| Élément | Valeur |
|---|---|
| Fichiers autorisés (whitelist du ticket) | <liste> |
| Fichiers réellement modifiés | <liste> |
| Hors périmètre | <liste ou « aucun »> |
| Critères d'acceptation du ticket | <liste ou référence> |
| Hors périmètre de la revue | <ce qui n'a pas été examiné, et pourquoi> |

```text
git status --porcelain=v1 :
<sortie>

Modifications préexistantes (non attribuées à ce ticket) :
<liste ou « aucune »>
```

## 3. Méthode

| Étape | Fait | Preuve |
|---|---|---|
| Préconditions Git consignées | <oui/non> | <sha, branche> |
| Périmètre comparé à la whitelist | <oui/non> | <`git diff --name-only`> |
| Fichiers lus intégralement (pas seulement le diff) | <oui/non> | <liste> |
| Appelants / imports / tests vérifiés | <oui/non> | <références> |
| Invariants §4 contrôlés | <oui/non> | <tableau §5> |
| Pre-Report Gate appliqué | <oui/non> | <nb de constats écartés> |

## 4. Constats

Une ligne par constat retenu. Un constat CRITIQUE ou HAUTE sans preuve et sans scénario de
défaillance n'a pas sa place ici.

| # | Gravité | Fichier:ligne | Constat | Preuve | Scénario de défaillance | Statut |
|---|---|---|---|---|---|---|
| 1 | <CRITIQUE/HAUTE/MOYENNE/BASSE> | `<chemin:ligne>` | <fait observé> | <extrait exact ou commande + sortie> | <entrée → état → conséquence> | <vérifié / déclaré / non vérifié> |

## 5. Invariants `docs/MASTER-REFERENCE.md` §4

| # | Règle | Résultat | Preuve / qualification |
|---|---|---|---|
| 1 | Zéro `print()` hors CLI/scripts/test | <conforme / violation / sans objet> | |
| 2 | Zéro `import sqlite3` hors `core/database.py` | | |
| 3 | Zéro calcul `risk_score` hors `core/risk_scorer.py` | | |
| 4 | Confirmation `(y/n)` avant action réseau | | |
| 5 | `List[Finding]` en retour des scanners | | |
| 6 | Typage complet (paramètres + retour) | | |
| 7 | README pédagogique du module (français) | | |
| 8 | `Finding` comme contrat central | | |

## 6. Constats écartés et faux positifs

Journal des pistes examinées puis abandonnées, avec la raison. Cette section documente
l'absence de bruit autant que les constats eux-mêmes.

| Piste | Raison de l'abandon |
|---|---|
| <ex. « validation manquante » sur `f()`> | <l'appelant valide, voir `appelant.py:88`> |
| <ex. « nombre magique » `404`> | <code HTTP connu, sans ambiguïté> |

## 7. Synthèse

| Gravité | Nombre | Statut |
|---|---|---|
| CRITIQUE | <n> | <conforme / réserves> |
| HAUTE | <n> | |
| MOYENNE | <n> | |
| BASSE | <n> | |

| Élément | Valeur |
|---|---|
| Invariants §4 | <8/8 conformes, ou liste des violations> |
| **Verdict technique** | **<CONFORME / CONFORME AVEC RÉSERVES / NON CONFORME>** |
| Portée du verdict | Verdict technique sur un diff — ni acceptation, ni clôture, ni priorisation |

## 8. Limites de cette revue

Un rapport sans limites explicites est incomplet.

- <ex. revue statique seulement : aucune exécution du code examiné>
- <ex. aucun test exécuté : hors périmètre de la revue>
- <ex. `mypy` / `ruff` / `pylint` absents du venv, installation interdite → contrôle par lecture>
- <ex. auto-revue : le reviewer est l'auteur du diff, aucune indépendance>
- <ex. fichiers hors whitelist non examinés>

## 9. Suite proposée

| Élément | Valeur |
|---|---|
| Bloquants restants | <liste ou « aucun »> |
| Revue indépendante requise | <oui / non + motif> |
| Action proposée | <à décider par le propriétaire> |

Aucune correction n'a été appliquée : les constats ci-dessus sont soumis à la décision du
propriétaire. Ce document ne vaut pas acceptation de la livraison.

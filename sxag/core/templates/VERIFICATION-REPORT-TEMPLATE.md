# Rapport de vérification — <ticket / lot>

> Modèle à remplir. Supprimer les mentions entre chevrons. Ne jamais y inscrire de
> secret, de jeton, de chemin de credential ni de valeur de variable d'environnement.
> Vocabulaire imposé : **PASS** / **FAIL** uniquement pour un contrôle réellement
> exécuté ; **NOT PERFORMED** pour un contrôle prévu mais non exécuté ; **NOT
> APPLICABLE** sans objet.

## 1. Identification

| Champ | Valeur |
|---|---|
| Date | <AAAA-MM-JJ> |
| Ticket / lot | <référence> |
| Auteur de la vérification | <rôle ou agent> |
| Dépôt | SentinelX (`/home/anonymous/sentinelX`) |
| Branche | <branche> |
| Commit de départ | `<sha court>` |
| Commit vérifié | `<sha court>` (identique si aucun commit créé) |
| Périmètre | <fichiers, modules, commandes> |
| Hors périmètre | <ce qui n'est pas couvert> |

## 2. Préconditions

```
git status --porcelain=v1 :
<sortie>

Fichiers déjà modifiés avant le travail (non attribués à cette livraison) :
<liste ou « aucun »>
```

## 3. Résultats par phase

| Phase | Contrôle | Statut | Preuve |
|---|---|---|---|
| 0 | Préconditions Git | <PASS/FAIL/NOT PERFORMED> | <sortie, sha> |
| 1 | Syntaxe (AST) | | <`AST OK` ou liste des erreurs> |
| 1 | Invariants §4 (print, sqlite3, risk_score) | | <n occurrences, qualifiées> |
| 2 | Typage (`mypy`) | | <sortie, ou « outil absent »> |
| 3 | Lint (`ruff` / `pylint`) | | <sortie, ou « outil absent »> |
| 4 | Tests (`pytest`, HOME isolé, umask 022) | | <X réussis, Y échoués, Z ignorés, exit N> |
| 5 | Secrets / privilèges | | <« aucun motif dans le diff » ou constats> |
| 6 | Revue de diff | | <X fichiers, +A/−B, revue faite> |
| 7 | Acceptation cible | | <NOT APPLICABLE / NOT PERFORMED + raison> |

## 4. Commandes exécutées

Lister les commandes **exactes**, dans l'ordre, avec leur code de sortie. Une commande
non listée ici ne peut pas être invoquée comme preuve.

```bash
# <commande>
# exit : <code>
```

## 5. Constats

| # | Gravité | Fichier:ligne | Constat | Preuve | Statut |
|---|---|---|---|---|---|
| 1 | <bloquant / majeur / mineur / information> | `<chemin:ligne>` | <description factuelle> | <extrait ou commande> | <vérifié / déclaré / non vérifié> |

## 6. Conformité à la gouvernance

| Point | Statut | Commentaire |
|---|---|---|
| Aucune installation effectuée | <oui/non> | |
| Aucune écriture dans le dépôt hors périmètre | <oui/non> | |
| Aucune commande Git mutante | <oui/non> | |
| Aucun secret lu, affiché ou journalisé | <oui/non> | |
| Aucune action réseau / privilégiée | <oui/non> | |
| Aucune décision prise (acceptation, clôture) | <oui/non> | |
| Test échoué non neutralisé | <oui/non/sans objet> | |

## 7. Impact documentaire

| Document | À mettre à jour ? | Nature |
|---|---|---|
| `docs/IMPLEMENTATION-TRACKING.md` | <oui/non> | <statut du ticket> |
| README du module | <oui/non> | |
| Spécification du lot | <oui/non> | |
| `docs/MASTER-REFERENCE.md` | <oui/non> | <décision requise du propriétaire> |

## 8. Limites de cette vérification

Ce qui n'a **pas** été contrôlé, et pourquoi. Un rapport sans limite explicite est
considéré comme incomplet.

Chaque limite porte l'une des étiquettes de preuve définies une seule fois dans
`skills/tdd-workflow/SKILL.md` (« Étiquettes de preuve ») : `[LAB]` exécution réelle dans un
environnement contrôlé, isolé et identifié ; `[MOCK]` preuve produite par simulation ;
`[NOT RUN]` vérification prévue mais non exécutée ; `[DEFERRED]` vérification reportée,
avec sa raison et sa référence. La colonne *Statut* du §3 reste le statut du contrôle
(`PASS` / `FAIL` / `NOT PERFORMED`) : l'étiquette qualifie la preuve, elle ne remplace ni la
commande ni le résultat.

Ne jamais combiner deux étiquettes contradictoires : `[LAB] [NOT RUN]`, `[LAB] [DEFERRED]`,
`[MOCK] [NOT RUN]` et `[MOCK] [DEFERRED]` sont interdites ; `[NOT RUN] [DEFERRED]` est
redondant (écrire `[DEFERRED]`). Seule `[LAB] [MOCK]` est admise, lorsqu'une simulation a
effectivement tourné dans l'environnement de laboratoire identifié.

- <ex. typage non exécuté : `mypy` absent du venv, installation interdite → `[NOT RUN]`>
- <ex. suite complète non exécutée : périmètre limité aux fichiers concernés → `[NOT RUN]`>
- <ex. test destiné au LAB non lancé → `[NOT RUN]`, avec « environnement LAB cible prévue »
  en texte ; jamais `[LAB] [NOT RUN]`>
- <ex. aucun test sur cible réseau réelle : hors autorisation → `[DEFERRED]`, référence du lot>

## 9. Statut et suite

| Élément | Valeur |
|---|---|
| Statut global | <PRÊT POUR REVUE / NON PRÊT> |
| Bloquants restants | <liste ou « aucun »> |
| Revue indépendante requise | <oui / non + motif> |
| Action proposée | <à décider par le propriétaire> |

Aucune correction n'a été appliquée au-delà de ce qui était explicitement autorisé :
les constats ci-dessus sont soumis à décision.

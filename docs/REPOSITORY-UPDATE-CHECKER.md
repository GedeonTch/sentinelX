# Repository Update Checker — `netlab update`

**Ticket :** `SENTINELX-REPOSITORY-UPDATE-CHECKER-01`  
**Portée :** dépôt Git local courant et branche distante suivie par sa branche locale.  
**Hors portée :** installation pipx, wheel, dépendances, tags/releases, signatures, checksums.

Ce document décrit les commandes `netlab update check`, `netlab update fetch` et
`netlab update apply`. Le code se trouve dans `core/repository_updater.py` et
l'intégration CLI dans `cli.py`.

---

## 1. Commandes

```bash
netlab update check [--remote <nom> --branch <nom>]
netlab update fetch [--remote <nom> --branch <nom>]
netlab update apply [--remote <nom> --branch <nom>]
```

Sans option, la commande utilise l'upstream configuré de la branche locale
courante (`branch.<nom>.remote` et `branch.<nom>.merge`). Si aucun upstream
n'est configuré, `--remote` et `--branch` doivent être fournis **ensemble**.
Aucune branche (`main`, `a4-arena`, `a4.arena`) n'est imposée et aucune bascule
de branche n'est exécutée automatiquement.

### `netlab update check`

Vérification strictement non destructive :

- identifie le dépôt, la branche locale, le remote et la branche distante ;
- lit le SHA local (`git rev-parse HEAD`) ;
- lit le SHA distant avec `git ls-remote` ;
- compare les références et affiche : dépôt, branche locale, remote, branche
  distante, référence de suivi, SHA local, SHA distant, statut et action
  recommandée.

**Interdit pendant `check` :** `git fetch`, `git pull`, toute écriture de refs
ou de fichiers.

Statuts possibles :

| Statut | Signification |
|---|---|
| `UP TO DATE` | SHA local et distant identiques |
| `UPDATE AVAILABLE` | La référence distante diffère. Si l'objet distant n'est pas local, la relation n'est pas vérifiée : `fetch` est nécessaire pour l'examiner avant toute application |
| `LOCAL AHEAD` | La branche locale contient des commits absents du distant |
| `DIVERGED` | Les historiques divergent (vérifiable après récupération de l'objet distant) |
| `NO UPSTREAM` | Aucune branche distante suivie et aucune sélection explicite |
| `NETWORK ERROR` | Remote inaccessible, délai dépassé ou erreur Git/réseau |
| `UNKNOWN` | Relation impossible à déterminer, HEAD détachée ou branche distante introuvable |

Une différence de SHA ne déclare jamais une mise à jour directement applicable.

### `netlab update fetch`

Récupération explicite uniquement :

- récupère les objets de la branche distante sélectionnée ;
- actualise `refs/remotes/<remote>/<branche>` ;
- ne modifie pas le HEAD local ;
- ne modifie pas les fichiers du workspace ;
- ne fait ni merge ni rebase ;
- affiche le SHA récupéré et le statut résultant (`UP TO DATE`,
  `UPDATE AVAILABLE`, `LOCAL AHEAD`, `DIVERGED`).

### `netlab update apply`

Application explicite et **strictement fast-forward** de la référence
remote-tracking déjà récupérée. `apply` ne fait aucun appel réseau et n'exécute
jamais `fetch`.

Préconditions vérifiées avant toute modification :

1. dépôt Git valide ;
2. branche locale identifiée et non détachée ;
3. upstream identifié sans ambiguïté (ou paire `--remote`/`--branch`) ;
4. référence distante récupérée (`netlab update fetch` déjà exécuté) ;
5. branche distante effectivement en avance sur la branche locale ;
6. HEAD local ancêtre de la référence distante ;
7. aucun changement staged ou unstaged sur les fichiers suivis ;
8. aucune opération Git en cours : merge, rebase, cherry-pick ou revert ;
9. aucun fichier non suivi susceptible d'être écrasé ou supprimé.

Si une précondition échoue, la commande s'arrête avant modification et explique
la raison. Les fichiers concernés sont listés quand ils sont identifiables.

**Opérations interdites à `apply` :** `git stash`, `git reset`, `git clean`,
`git checkout` forcé, `git rebase`, `git merge` non fast-forward. Les
modifications locales et les fichiers non suivis ne sont jamais écrasés pour
rendre l'application possible.

## 2. Sorties et codes de sortie

Exemple `netlab update check` :

```text
UPDATE AVAILABLE

Repository    : /chemin/vers/depot
Local branch  : a4-arena
Remote        : origin
Remote branch : a4-arena
Tracking ref  : refs/remotes/origin/a4-arena
Local commit  : <sha local>
Remote commit : <sha distant>
Status        : UPDATE AVAILABLE
Action        : Exécutez `netlab update fetch` pour récupérer la référence distante et vérifier la relation entre les historiques.

Les références diffèrent. La relation entre les historiques n'est pas encore vérifiée : une mise à jour n'est pas déclarée directement applicable. Exécutez `netlab update fetch` pour examiner les changements avant toute application.
```

Exemple de refus en cas de divergence :

```text
DIVERGED — Automatic update refused. Les historiques locaux et distants ont divergé ; aucune opération destructive n'est proposée.
```

Codes de sortie :

- `check` : `0` pour `UP TO DATE`, `UPDATE AVAILABLE`, `LOCAL AHEAD`,
  `DIVERGED` ; `1` pour `NO UPSTREAM`, `NETWORK ERROR`, `UNKNOWN`, dépôt
  invalide ou options invalides.
- `fetch` : `0` si le fetch réussit (même si le statut résultant est
  `LOCAL AHEAD` ou `DIVERGED`) ; `1` sinon.
- `apply` : `0` si la mise à jour fast-forward est appliquée ou si le dépôt est
  déjà à jour ; `1` en cas de refus ou d'échec.

## 3. Gestion des erreurs réseau et des secrets

- Toutes les commandes Git utilisent `subprocess.run` avec une liste
  d'arguments séparés, sans `shell=True`.
- `git ls-remote` a un délai maximal de 15 s ; `git fetch` de 120 s ;
  `GIT_TERMINAL_PROMPT=0` empêche un blocage sur une invite d'identifiants.
- L'authentification Git déjà configurée est utilisée. SentinelX ne stocke ni
  token, ni mot de passe, ni identifiant.
- La sortie brute de Git n'est jamais affichée : un message d'erreur contenant
  une URL avec identifiants ne peut pas fuiter dans la sortie.
- Aucun appel réseau n'est fait au démarrage de SentinelX, en arrière-plan ou
  périodiquement. Seuls `check` et `fetch` déclenchés explicitement contactent
  le remote.

## 4. Distinction avec la mise à jour du package

Le Repository Update Checker concerne **exclusivement** les références Git. Il
ne installe aucun wheel, ne modifie pas une installation pipx, n'exécute pas
`pip install` et ne télécharge ni ne remplace aucune dépendance. Mettre à jour
le dépôt Git et mettre à jour le package installé sont deux opérations
distinctes.

## 5. Limites et réserves

- Les politiques de tags/releases officiels, de publication de versions, de
  signature obligatoire et de checksums de packages ne sont pas définies. Le
  checker ne les invente pas et ne gère ni releases ni vérification de packages.
- `apply` applique la référence remote-tracking déjà récupérée par `fetch`. Si
  le remote avance entre `fetch` et `apply`, relancez `check`/`fetch` pour
  vérifier l'état le plus récent.
- Les hooks Git locaux (par exemple `post-merge`) restent exécutés par Git lors
  du fast-forward ; SentinelX ne les contrôle pas.
- La détection de divergence nécessite la présence locale de l'objet distant
  (après `fetch`). Avant `fetch`, une différence de SHA reste
  `UPDATE AVAILABLE` avec la mention que la relation n'est pas vérifiée.

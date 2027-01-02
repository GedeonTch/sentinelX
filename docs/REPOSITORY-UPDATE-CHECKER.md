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
- Aucun appel réseau n'est fait au démarrage de SentinelX ni à chaque
  ouverture du terminal. Seuls `check` et `fetch` déclenchés explicitement, et
  le timer hebdomadaire optionnel activé par `netlab update schedule enable`
  (qui exécute uniquement `update check`), contactent le remote.

## 4. Distinction avec la mise à jour du package

Le Repository Update Checker concerne **exclusivement** les références Git. Il
ne installe aucun wheel, ne modifie pas une installation pipx, n'exécute pas
`pip install` et ne télécharge ni ne remplace aucune dépendance. Mettre à jour
le dépôt Git et mettre à jour le package installé sont deux opérations
distinctes.

## 5. Vérification hebdomadaire en lecture seule (`netlab update schedule`)

SentinelX peut vérifier automatiquement, une fois par semaine, si la branche
distante suivie contient de nouveaux commits. Ce mécanisme est optionnel et
utilise un timer `systemd --user` ; il ne modifie jamais le dépôt.

### Commandes

```bash
netlab update schedule enable [--repository <chemin> --remote <nom> --branch <nom>]
netlab update schedule disable
netlab update schedule status
```

- `enable` installe les unités utilisateur `sentinelx-update-check.service` et
  `sentinelx-update-check.timer` dans `~/.config/systemd/user/`, exécute
  `systemctl --user daemon-reload`, puis `systemctl --user enable --now
  sentinelx-update-check.timer`. Le dépôt contrôlé est le dépôt courant (ou
  `--repository`), avec l'upstream de la branche courante (ou `--remote` et
  `--branch` ensemble). Une unité existante au contenu différent n'est jamais
  écrasée : `enable` refuse.
- `disable` arrête et retire le timer et les unités (`systemctl --user disable
  --now sentinelx-update-check.timer`, `daemon-reload`). La configuration et
  l'historique sous `~/.netlab/update_check/` sont conservés.
- `status` affiche l'état du timer, la fréquence, le prochain lancement, la
  date et le statut de la dernière tentative, la date du dernier contrôle
  réussi, le dernier échec, le dépôt et la branche contrôlés et la commande
  exacte exécutée par le service.

### Fréquence et rattrapage conditionnel

- Le timer contient deux lignes `OnCalendar` hebdomadaires :
  `OnCalendar=Mon *-*-* 09:00:00` (exécution principale) et
  `OnCalendar=Mon *-*-* 22:00:00` (secours conditionnel), dans le fuseau local
  du système (CAT/Africa/Bujumbura sur le poste cible). Aucune programmation
  quotidienne ou horaire n'est créée.
- Le service `sentinelx-update-check.service` reste le seul service exécuté
  (`update check --scheduled`, lecture seule). Le déclenchement de 22:00
  n'effectue **aucun appel Git/réseau** si la semaine locale courante possède
  déjà une complétion valide : le contrôle planifié relit l'état persistant
  `~/.netlab/update_check/weekly_state.json` avant toute vérification.
- Une complétion valide est un résultat `UP TO DATE`, `UPDATE AVAILABLE`,
  `LOCAL AHEAD` ou `DIVERGED` enregistré pour la semaine ISO locale
  (`YYYY-Www`), qu'il provienne de l'exécution du lundi 09:00, du rattrapage
  conditionnel de 22:00 ou d'un rattrapage réseau réussi. Une tentative
  commencée mais interrompue avant l'enregistrement d'un résultat valide n'est
  pas un succès : le secours de 22:00 reste autorisé.
- Si le lundi 09:00 réussit, le déclenchement de 22:00 est ignoré (état
  `skip_reason=WEEK_ALREADY_COMPLETED`, `skipped_at` renseigné) sans modifier
  `last_check.json`. Si l'exécution de 09:00 est absente ou échoue
  (technique/réseau), le secours de 22:00 s'exécute normalement et enregistre
  son propre résultat ; un échec du secours est enregistré sans faux succès.
- `Persistent=true` : si l'ordinateur ou le gestionnaire utilisateur est
  arrêté à une échéance, une seule vérification de rattrapage a lieu au
  prochain démarrage du gestionnaire utilisateur. L'état hebdomadaire étant
  persistant sur disque, un redémarrage entre 09:00 et 22:00 conserve la
  complétion (le secours reste ignoré s'il y a déjà eu succès) ou l'absence de
  complétion (le rattrapage reste autorisé).
- Un verrou `flock` (`~/.netlab/update_check/retry.lock`, partagé avec le
  sondage réseau) sérialise toute vérification planifiée et tout rattrapage :
  une invocation concurrente est ignorée sans appel réseau et sans écriture
  d'état, ce qui empêche deux vérifications simultanées ou deux succès
  hebdomadaires inutiles.
- Aucun `linger` n'est activé et aucun service système global n'est installé ;
  le rattrapage se produit à la prochaine session utilisateur.

### Commande exécutée par le service

Le service `oneshot` exécute uniquement la vérification en lecture seule :

```text
ExecStart=/home/<utilisateur>/.local/bin/sentinelx-netlab update check --scheduled
WorkingDirectory=<dépôt contrôlé>
```

- `--scheduled` est une option interne : elle enregistre le résultat sous
  `~/.netlab/update_check/last_check.json` après le `check`. Un `netlab update
  check` manuel n'écrit pas d'état et ne déclenche aucune vérification.
- Le service n'exécute jamais `fetch`, `apply`, `pull`, `merge`, `rebase`,
  `reset`, `clean`, `pip install` ou une mise à jour pipx. Il utilise
  `GIT_TERMINAL_PROMPT=0`, neutralise `GIT_ASKPASS`/`SSH_ASKPASS` et fixe
  `TimeoutStartSec=90` ; `git ls-remote` garde son délai de 15 s.
- L'authentification Git déjà configurée (helper, agent SSH) reste utilisable ;
  aucun mot de passe n'est demandé et aucun identifiant n'est enregistré.
- Si l'ordinateur n'a pas de réseau, le résultat est `NETWORK ERROR` et
  SentinelX continue de fonctionner normalement. Un rattrapage réseau unique
  est alors planifié (voir « Rattrapage réseau unique » ci-dessous).

### État et historique

- `~/.netlab/update_check/schedule.json` (mode 0600) : dépôt, remote/branche
  éventuels, calendrier, date d'activation.
- `~/.netlab/update_check/last_check.json` (mode 0600) : `last_attempt`
  (dernière tentative, horodatée en UTC), `last_success` (dernier contrôle
  réussi) et `last_failure` (dernier échec). Un échec réseau remplace
  `last_attempt` et `last_failure`, mais `last_success` reste le dernier
  résultat connu ; il n'est jamais présenté comme une vérification fraîche.
- `~/.netlab/update_check/weekly_state.json` (mode 0600, répertoire 0700) :
  état persistant de la semaine locale courante — `occurrence_id` (`YYYY-Www`),
  `week_start`, `completed`, `completed_at`, `completed_result`,
  `completed_by` (`scheduled` ou `retry`), compteur `attempts`, dernier essai
  (`last_attempt_at`, `last_attempt_result`, `last_attempt_success`,
  `last_attempt_source`) et trace d'un déclenchement ignoré (`skipped_at`,
  `skip_reason`). Une nouvelle semaine locale réinitialise cet état sans
  réutiliser un succès de la semaine précédente.
- Les détails techniques du service sont dans le journal utilisateur
  (`journalctl --user -u sentinelx-update-check.service`).
- Aucun token, mot de passe ou credential Git n'est enregistré.

### Rattrapage réseau unique (`SENTINELX-UPDATE-CHECK-NETWORK-RECOVERY-01`)

Lorsque la vérification hebdomadaire enregistre `NETWORK ERROR` pour une cause
réelle de réseau (serveur Git injoignable, DNS, délai dépassé), SentinelX
planifie **un seul** rattrapage pour cette échéance :

- l'état est enregistré dans `~/.netlab/update_check/retry_state.json` (0600,
  répertoire 0700) avec l'échéance ISO (`YYYY-Www`), la date et le résultat du
  contrôle initial, l'état du rattrapage, la date de détection réseau, la date
  de la tentative et son résultat ;
- états possibles : `CHECKED_SUCCESS`, `RETRY_PENDING`, `RETRY_RUNNING`,
  `RETRY_COMPLETED`, `RETRY_FAILED`, `RETRY_EXHAUSTED` ;
- un résultat `UP TO DATE`, `UPDATE AVAILABLE`, `LOCAL AHEAD` ou `DIVERGED`
  clôture l'échéance (`CHECKED_SUCCESS`) : aucun rattrapage n'est planifié ;
- si plusieurs échéances hebdomadaires échouent sans réseau, elles sont
  regroupées dans un seul `RETRY_PENDING` (`grouped_occurrences`) et une seule
  vérification de rattrapage sera exécutée ;
- une erreur d'authentification (`failure_kind=auth` : authentification
  refusée, permission refusée, clé SSH refusée, 401/403, dépôt introuvable)
  n'est pas une erreur réseau : aucun rattrapage n'est planifié
  (`RETRY_EXHAUSTED`, `AUTH_ERROR_NO_NETWORK_RETRY`).

Tant qu'un `RETRY_PENDING` existe, un timer utilisateur de sondage
`sentinelx-update-check-retry.timer` est installé et activé ; il exécute toutes
les 5 minutes le service `sentinelx-update-check-retry.service`
(`ExecStart=... update check --scheduled --retry-probe`). Ce timer est retiré
dès que le rattrapage est terminé, échoué ou que le schedule est désactivé :
la surveillance n'est active que pendant un rattrapage en attente.

Le sondage est léger et ne lance **pas** `git ls-remote` : il résout localement
l'URL du remote configuré, puis vérifie uniquement la disponibilité du serveur
Git sur le bon protocole et le bon port (`https` 443, `http` 80, `ssh` 22 ou
port explicite `ssh://hote:port`, `git` 9418 ; dépôt local ou `file://` :
présence du chemin). Tant que le serveur est injoignable, l'état n'est pas
réécrit et aucun appel Git réseau n'est fait.

Quand le serveur redevient accessible :

1. un verrou `flock` (`~/.netlab/update_check/retry.lock`, 0600) empêche toute
exécution concurrente ;
2. la tentative unique est marquée consommée AVANT l'exécution
   (`RETRY_RUNNING`, `retry_consumed=true`, `attempts=1`) ;
3. une seule vérification Git en lecture seule (`git ls-remote`, sans `fetch`
   ni `apply`) est exécutée ;
4. le résultat final est enregistré dans `retry_state.json` et
   `last_check.json`, puis le timer de sondage est retiré.

Un rattrapage consommé ne peut jamais être rejoué pour la même échéance :
- remote encore injoignable après détection → `RETRY_FAILED`,
  `retry_consumed=true`, aucun nouvel essai automatique ;
- rattrapage déjà consommé → `RETRY_EXHAUSTED`, aucune nouvelle tentative ;
- `netlab update schedule disable` annule le rattrapage en attente
  (`RETRY_EXHAUSTED`, `SCHEDULE_DISABLED`), retire le timer de sondage et
  interdit tout nouveau contrôle ou rattrapage ;
- après un redémarrage, l'état sur disque et le timer de sondage activé
  permettent de reprendre le sondage tant que l'état est `RETRY_PENDING`.

Le contrôle manuel `netlab update check` reste inchangé et n'écrit aucun état
de rattrapage.

Idempotence et interruption :

- l'échéance est identifiée par la semaine ISO du fuseau horaire local du
  système (celui du timer `OnCalendar=Mon *-*-* 09:00:00` et
  `OnCalendar=Mon *-*-* 22:00:00`). Une échéance déjà en `CHECKED_SUCCESS` ou
  `RETRY_COMPLETED` n'est jamais rétrogradée par une nouvelle invocation
  planifiée dans la même semaine : la date, le résultat et les informations du
  contrôle réussi sont conservés, et le déclenchement planifié ultérieur est
  ignoré avant tout appel Git/réseau (`WEEK_ALREADY_COMPLETED`). Un rattrapage
  réseau réussi avant 22:00 clôt la semaine et fait donc ignorer le secours de
  22:00. Une nouvelle semaine ouvre un cycle indépendant ;
- un état `RETRY_RUNNING` est normalisé lorsque le verrou `retry.lock` est
  disponible (tentative orpheline après une interruption) : passage atomique à
  `RETRY_EXHAUSTED` avec `resolution=RETRY_INTERRUPTED`, `interrupted_at`,
  `interruption_reason` et `last_error`. Si le verrou est encore détenu, l'état
  `RETRY_RUNNING` est conservé tel quel. Une tentative consommée n'est jamais
  rejouée automatiquement.

### Interaction entre le secours de 22:00 et le rattrapage réseau

- Le secours conditionnel de 22:00 ne remplace pas le rattrapage réseau
  unique : si le lundi 09:00 échoue pour une cause réseau, l'état
  `RETRY_PENDING` et le sondage toutes les 5 minutes sont conservés.
- Si le rattrapage réseau réussit avant 22:00, la semaine est complétée
  (`completed_by=retry`) et le secours de 22:00 est ignoré.
- Si le rattrapage réseau échoue ou n'a pas encore abouti à 22:00, le secours
  de 22:00 reste autorisé et exécute une vérification en lecture seule sous le
  même verrou. Un secours réussi clôt l'échéance (`CHECKED_SUCCESS`) ; un
  secours échoué ne crée pas de second rattrapage réseau automatique au-delà du
  comportement unique existant.
- Si le lundi 09:00 a échoué pour une cause non réseau (authentification,
  erreur locale), aucun rattrapage réseau n'est planifié, mais le secours de
  22:00 reste autorisé car aucune complétion valide n'existe pour la semaine.

### Limitation si `systemd --user` est indisponible

Avant toute installation, `enable` vérifie que `systemctl --user` répond. S'il
est indisponible, `enable` échoue avec un message explicite. Aucun remplacement
automatique par `cron` ou un service système global n'est installé ; le
propriétaire doit choisir une autre solution.

## 6. Limites et réserves

- La vérification hebdomadaire crée un timer `systemd --user` optionnel ; elle
  n'est active que si `netlab update schedule enable` a été exécuté. Elle
  nécessite le package SentinelX installé (console `sentinelx-netlab`). Une
  unité installée avec l'ancien calendrier unique de 09:00 ayant un contenu
  différent, `enable` refuse de l'écraser ; après mise à jour du package,
  exécuter `netlab update schedule disable` puis `netlab update schedule
  enable` pour installer le timer à deux échéances (09:00 principale + 22:00
  secours conditionnel).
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

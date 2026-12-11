# SXAG — Lot 2 : preuves d'exécution (2026-12-11)

Toutes les commandes sont exécutées dans `/home/anonymous/sentinelX`, branche
`a4-arena`, HEAD `7247806046692b281eee58b774d68d6b38f89d0b`.

## 1. Empreintes des livrables

```text
196c2c356a094656429d77be9bf1862a3c1c16b213801d57890500d7d0407473  sxag/normalize/__init__.py
ec2cfe64c5c6a8473a816f82e66faac8a770b7d5654f3cbf842d3d3bb56436c9  sxag/normalize/view.py
b6a3a645b2c91873ae6dbe6b6fcc9b1aa71fe4bc533f3c2a5568b8b3c8d7c4be  tests/test_sxag_normalize_view.py
```

## 2. Vue produite

```text
VIEW_HASH (version 0.1.0) 057a9234ca40bdd68f8454944aa1a9ff591258a072e0a0d3b61192986a9951f3
VIEW_ENTRIES 15
MEMBERS ['core_release_id', 'id', 'kind', 'source', 'source_digest']
RELEASE_ID core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26
VIEW_HASH (version None)  2515074244d20580eb128aed58d222901a7069296fd77bc361a4b986eef1f9b8
MEMBERS (version None)    ['id', 'kind', 'source', 'source_digest']
```

## 3. Tests

```text
python3 -m pytest tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py -q
.....................................                                    [100%]
37 passed in 1.97s
EXIT=0
```

Lot 1 : 17 tests, inchangés (17/17 PASS). Lot 2 : 20 tests dans
`tests/test_sxag_normalize_view.py` après le correctif AC5 (17 avant).

## 4. AC2 — aucun fichier créé par le traitement

Liste de tous les fichiers du dépôt (hors `.git` et `venv`) avant et après une
exécution de `normalize_release` avec `PYTHONDONTWRITEBYTECODE=1` :

```text
FILE_DELTA=0
```

Le cache de bytecode Python (`__pycache__`) est un artefact de l'interpréteur,
pas du traitement. Il est exclu de la comparaison, et le chargement de l'outil
du Lot 1 désactive son écriture (`sys.dont_write_bytecode`). Le test
`test_view_opens_no_file_for_writing` refuse toute ouverture en écriture
pendant la construction de la vue.

## 5. AC3 — `sha256sum` manuel

`test_manual_sha256sum_equals_source_digest` exécute, pour chacune des 15
sources :

```text
git -C <repo> cat-file blob <commit>:sxag/core/<source> | sha256sum
```

et compare la valeur au `source_digest` de la vue et au `sha256` du manifeste :
15/15 égaux.

## 6. AC4 — mutation d'une source

`test_mutated_source_is_blocked` altère les octets d'un blob (`sxag/core/LICENSE`)
au niveau de la lecture Git. `BlockedError` est levée. Trois autres refus sont
testés : digest agrégé divergent, source absente, manifeste à 14 entrées.

## 7. Intégrité du Core Store

```text
git diff --name-only 7247806 -- sxag/core   -> 0 ligne
git status --porcelain -- sxag/core         -> 0 ligne
```

Les 15 blobs sont lus par `git cat-file blob`. Le working tree n'est jamais lu
par la couche.

## 8. État Git après livraison

```text
HEAD 7247806046692b281eee58b774d68d6b38f89d0b (inchangé)
branche a4-arena
?? sxag/normalize/
?? sxag/evidence/lot-2/
?? tests/test_sxag_normalize_view.py
aucun fichier indexé, aucun commit, aucun tag, aucun push
```

Les 4 fichiers `M` préexistants et les autres fichiers non suivis restent
inchangés.

## 9. Correctif AC5 du 2026-12-11 (après verdict Copilot FAIL)

Défaut : `version=""` et `version="   "` étaient acceptés comme « version non
établie » et produisaient une omission de `core_release_id`, au lieu de
`BLOCKED` (C8 §2.4.5, `IC-P18`).

Correctif, `sxag/normalize/view.py` :

```text
resolve_version(version) :
  None      -> None (omission AC5, quatre membres)
  str       -> validate_version(version) du Lot 1, puis version renvoyée telle quelle
  autre     -> BlockedError
```

Aucune conversion de `""` ou de blanc en `None`. Le schéma des cinq membres
n'est pas modifié ; `core_release_id` reste omise pour `None` seulement.

```text
version=None    -> 15 entrées, 4 membres, hash 2515074244d20580eb128aed58d222901a7069296fd77bc361a4b986eef1f9b8
version="0.1.0" -> 15 entrées, 5 membres, hash 057a9234ca40bdd68f8454944aa1a9ff591258a072e0a0d3b61192986a9951f3
version=""      -> BLOCKED: version vide ou composee uniquement d'espaces
version="   "   -> BLOCKED: version vide ou composee uniquement d'espaces
version="\t"    -> BLOCKED: version vide ou composee uniquement d'espaces
version="\n"    -> BLOCKED: version vide ou composee uniquement d'espaces
version=" \t \n " -> BLOCKED: version vide ou composee uniquement d'espaces
version="1:0"   -> BLOCKED: version contenant ':'
version="0.1.0é" -> BLOCKED: version hors ASCII imprimable
version=0       -> BLOCKED: version non textuelle
version=b"0.1.0" -> BLOCKED: version non textuelle
version=["0.1.0"] -> BLOCKED: version non textuelle
```

AC1–AC4 sont inchangés : même `view_hash` pour `0.1.0`, 15 entrées, mêmes
`source_digest`, `FILE_DELTA=0`, `BlockedError` sur mutation.

Non-régression et intégrité après correctif :

```text
pytest Lot 1 + Lot 2                        -> 37 passed, EXIT=0
FILE_DELTA (2 exécutions)                   -> 0
git diff --stat 7247806 -- sxag/core        -> 0 ligne
git status --porcelain -- sxag/core         -> 0 ligne
manifest_digest                             -> 155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26 (15 entrées)
HEAD                                        -> 7247806046692b281eee58b774d68d6b38f89d0b
```

Contradiction contractuelle : aucune. `IC-I3`/AC5 couvrent la métadonnée non
établie (`None`) ; §2.4.5/`IC-P18` couvrent la validité d'une chaîne fournie.
Les deux règles portent sur des entrées distinctes et ne se contredisent pas.

Limite hors périmètre, préexistante : `tests/test_sentinel_baseline.py` porte
une `SyntaxError` (fichier `M` avant ce lot). Elle bloque la collecte de
`pytest tests` complet et n'est pas causée par le Lot 2.

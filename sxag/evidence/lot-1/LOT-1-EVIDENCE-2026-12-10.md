# SXAG — Lot 1 : preuves B1 a B4 (2026-12-10)

**Statut : `LOT 1 — EVIDENCE RUN`.** Toutes les valeurs sont mesurees sur le depot `/home/anonymous/sentinelX`. Aucune valeur n'est recopiee d'un document anterieur.

## 1. Reference

| Element | Valeur |
|---|---|
| Commit de reference `C` | `7247806046692b281eee58b774d68d6b38f89d0b` |
| Version | `0.1.0` (decision proprietaire du 2026-12-10) |
| `core_release_id` | `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| Manifeste final | `sxag/manifest/core-manifest.v1.json`, 2476 octets |
| Descripteur | `sxag/manifest/releases/core-0.1.0-155b30c1...6d26.json` (nom portable, SHA-256 `98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792`) |
| Outil | `sxag/tools/core_manifest.py` |
| Tests | `tests/test_sxag_core_manifest.py`, 17 tests |

Le manifeste final est la copie octet-identique du manifeste candidat : `cmp` sans sortie, SHA-256 identique. Le digest ne change donc pas, et la reference D5-G reste verifiable.

## 2. B1 — `core_release_id` deterministe

Deux executions separees, deux references de commit ecrites differemment (`7247806046…` puis `7247806`) :

```text
$ python3 sxag/tools/core_manifest.py release-id --commit 7247806046692b281eee58b774d68d6b38f89d0b --version 0.1.0
core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26

$ python3 sxag/tools/core_manifest.py release-id --commit 7247806 --version 0.1.0
core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26
```

Identiques. Le troisieme segment est le `manifest_digest` recalcule. Le premier est le litteral `core`, le deuxieme la version publiee. Aucune valeur n'est codee en dur dans le calcul.

Resultat : **`PASS`**.

## 3. B2 — inventaire des 15 composants

`python3 sxag/tools/core_manifest.py inventory --commit 7247806046692b281eee58b774d68d6b38f89d0b --out sxag/evidence/lot-1/core-inventory.v1.json`

Sortie : `inventaire ecrit: sxag/evidence/lot-1/core-inventory.v1.json (15 entrees)`.

Chaque ligne porte `source`, `bytes` et `sha256`, calcules sur le blob du commit. Les tailles correspondent a celles deja mesurees au Lot 0 : 9313, 17211, 11585, 9245, 5073, 1071, 5104, 8532, 8199, 11733, 13159, 10711, 10256, 4668, 4975 octets.

Verification `verify` :

```text
commit          7247806046692b281eee58b774d68d6b38f89d0b
entrees         15
modes           100644
blobs distincts 15
manifest_digest 155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26
RESULT          PASS
```

Resultat : **`PASS`** (15 entrees, digest concordant, 0 ecart).

## 4. B3 — `git diff` nul sur les sources ECC

```text
$ git diff --name-only 7247806046692b281eee58b774d68d6b38f89d0b -- sxag/core | wc -l
0
```

Aucun fichier ajoute, modifie ou supprime sous `sxag/core/` depuis le commit de reference. Resultat : **`PASS`**.

## 5. B4 — ecriture refusee depuis un consommateur simule

`ConsumerView.write_component(source, data)` appelle `safe_write`, qui refuse tout chemin sous `sxag/core/`.

```text
tests/test_sxag_core_manifest.py::test_consumer_cannot_write_any_component PASSED
tests/test_sxag_core_manifest.py::test_consumer_can_read_but_not_write PASSED
tests/test_sxag_core_manifest.py::test_safe_write_refuses_escapes_and_core_prefix PASSED
```

La lecture reste possible : `README.md` et `LICENSE` se lisent par `git cat-file`, empreintes identiques au manifeste. Apres la tentative d'ecriture, l'empreinte de `README.md` est inchangee : `016dfe93923401c6a2c4ab99201b60b3a1ccd91609177840c708a2e05d03fe63`.

Une deuxieme barriere existe hors de l'outil : `sxag/core/` est suivi et identique au commit. Un octet modifie apparaitrait dans `git status` et changerait le digest.

Resultat : **`PASS`**.

## 6. Suite de tests

```text
$ python3 -m pytest tests/test_sxag_core_manifest.py -q
.................                                                        [100%]
17 passed in 0.75s
```

Couverture des tests : canonicalite et digest, inventaire 15, verification des 15 blobs, B1 deux executions en memoire et dans deux processus, rejet des versions invalides, B3 diff nul, B4 trois refus, entrees invalides (14 entrees, membre supplementaire, BOM, fin de ligne, source absente), nom de fichier portable du descripteur, coherence des 13 membres du descripteur, rejet des noms non portables.

## 7. Integrite de `sxag/core/` apres les travaux

| Controle | Resultat |
|---|---|
| Ecarts working tree vs manifeste | 0 sur 15 |
| Ecarts blob du commit vs manifeste | 0 sur 15 |
| `git diff` depuis `C` | 0 fichier |
| `git status` sous `sxag/core/` | propre |

## 7bis. Correctif de nommage du descripteur (2026-12-10)

**Motif :** le nom `core:0.1.0:155b30c1...6d26.json` contient `:`, caractere interdit dans un nom de fichier sous Windows. Le fichier est donc renomme.

| Element | Avant | Apres |
|---|---|---|
| Nom du fichier | `core:0.1.0:155b...6d26.json` | `core-0.1.0-155b...6d26.json` |
| `core_release_id` (valeur interne) | `core:0.1.0:155b...6d26` | inchange, `:` conserve |
| Contenu du fichier | — | inchange octet pour octet |
| SHA-256 du fichier | `98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792` | identique |

Regle appliquee par l'outil : `descriptor_filename()` remplace les `:` par `-` et refuse tout nom non portable (caracteres `<>:"/\|?*`, caracteres de controle, espace ou point final, peripherique reserve Windows, longueur superieure a 255, motif hors `[A-Za-z0-9][A-Za-z0-9._-]*.json`).

References mises a jour : `LOT-1-REPORT-2026-12-10.md`, le present fichier, `sxag/manifest/PUBLICATION-CONDITIONS.md`. L'outil ne code aucun chemin en dur : il derive le nom du `core_release_id`.

## 8. Limites

1. Ce run ne prouve pas la reproductibilite par un tiers : la revue Copilot du Lot 1 n'a pas eu lieu.
2. Il ne publie rien : etat `NOT PUBLISHED`, aucun tag, aucun push.
3. `sxag/core/` est verrouille par logique d'outil et par suivi Git, pas par le noyau. Un acteur avec un acces direct au fichier peut le modifier ; la detection passe alors par le digest et le diff.
4. Le script lit Git via `subprocess` et suppose `git` present. Sans `git`, le resultat est `BLOCKED`, jamais une lecture de secours.
5. La portabilite du nom de fichier est verifiee par regle et par test local. Aucun run sur Windows n'a eu lieu : `NOT TESTED` sur ce systeme.

# SXAG — Contre-vérification ciblée du correctif AC5

Date : 2026-12-11
Périmètre : correctif AC5 de Normalization uniquement
Verdict technique : **PASS WITH RESERVATIONS**
Statut du Lot 2 : **PENDING OWNER ACCEPTANCE**

Cette contre-vérification n’accepte pas le lot à la place du propriétaire. Elle ne modifie aucun code, test, contrat, Core Store ou autre artefact existant.

## 1. Référence et empreintes

Référence C8 A1 : `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md`

```text
a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639  ECC-IMPLEMENTATION-CONTRACT-C8.md
```

Le SHA-256 correspond à celui demandé.

| Fichier | SHA-256 observé |
|---|---|
| `sxag/normalize/__init__.py` | `196c2c356a094656429d77be9bf1862a3c1c16b213801d57890500d7d0407473` |
| `sxag/normalize/view.py` | `ec2cfe64c5c6a8473a816f82e66faac8a770b7d5654f3cbf842d3d3bb56436c9` |
| `tests/test_sxag_normalize_view.py` | `b6a3a645b2c91873ae6dbe6b6fcc9b1aa71fe4bc533f3c2a5568b8b3c8d7c4be` |
| `sxag/tools/core_manifest.py` | `b71dee26ab5bbe9a7bb0d0df3a50dd1bc877dcdcd0a2914ba514f27ebcfec2d0` |

Les empreintes Normalization et test diffèrent de celles de la première revue, ce qui confirme que les nouveaux fichiers candidats ont bien été examinés.

## 2. Rejeu des cas AC5

Commit utilisé par les tests : `7247806046692b281eee58b774d68d6b38f89d0b`.

Rejeu direct via `normalize_release`, avec le digest de manifeste attendu :

| Entrée `version` | Résultat observé | Membres par entrée |
|---|---|---:|
| `None` | retour normal; `core_release_id` omis | 4 |
| `""` | `BlockedError` | — |
| `"   "` | `BlockedError` | — |
| `"0.1.0"` | retour normal; ID `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` | 5 |
| `"1:0"` | `BlockedError` | — |
| type non textuel (`1`) | `BlockedError` | — |

Whitespace additionnels testés : tabulation, saut de ligne, mélange espaces/tabulation/saut de ligne, espace insécable U+00A0, espace cadratin U+2003 et tabulation verticale U+000B. Tous donnent `BlockedError`. La validation déléguée au Lot 1 refuse les valeurs vides/blanches et les chaînes hors ASCII imprimable; aucun blanc n’est converti silencieusement en `None`.

Commandes de rejeu reproduisibles :

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider \
  tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py -q

PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from sxag.normalize import normalize_release, BlockedError

repo = Path.cwd()
commit = "7247806046692b281eee58b774d68d6b38f89d0b"
digest = "155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26"
for value in (None, "", "   ", "0.1.0", "1:0", 1, "\t", "\n",
              " \t\n ", "\u00a0", "\u2003", "\x0b"):
    try:
        result = normalize_release(repo, commit, version=value,
                                   expected_manifest_digest=digest)
    except BlockedError:
        print(repr(value), "BLOCKED")
    else:
        print(repr(value), len(result["view"][0]), "members")
PY
```

Résultats : les six cas requis ont le résultat attendu; les six formes de whitespace supplémentaires sont toutes bloquées.

## 3. Lecture contractuelle : vue à cinq ou quatre membres

Les clauses donnent des indications qui ne s’alignent pas complètement :

- **C8 §4.1** nomme la sortie de Normalization comme une vue en mémoire `{id, kind, source, source_digest, core_release_id}`. La liste présente cinq membres et ne formule pas explicitement une forme à quatre membres.
- **C8 §2.4.5 / IC-P18** impose des conditions de validité à une version utilisée pour construire `core_release_id`; une chaîne vide, blanche, non imprimable ou avec `:` doit produire `BLOCKED`. Le correctif respecte cette règle.
- **C8 §7.1, AC5** demande « version omise si non établie », sans identifier le membre de la vue qui porte cette omission ni préciser l’encodage.
- **C8 §4.2, IC-I3** indique qu’une version non observée s’écrit `NOT VERIFIED` et qu’une métadonnée non établie est omise.

Réponses aux points demandés :

1. Pour `version=None`, le membre absent est **`core_release_id`**.
2. L’omission est soutenue par la formulation AC5 et par la règle générale d’omission de métadonnée d’IC-I3, mais AC5 ne l’autorise pas expressément comme exception au schéma de cinq membres de §4.1.
3. Un `core_release_id` calculé ne peut pas rester présent avec une valeur conforme quand la version est inconnue : sa formule exige `core:<version>:<sha256 du manifeste>`. Inventer une version ou former un ID incomplet violerait le contrat. Les clauses citées ne spécifient pas de sentinelle `core_release_id: NOT VERIFIED`.
4. L’omission de version ne peut donc pas, avec l’interface et la formule actuelles, satisfaire simultanément le sens strict de « cinq membres par entrée » de §4.1 et l’exigence d’omettre la métadonnée non établie d’AC5/IC-I3. C’est une ambiguïté contractuelle réelle, non résolue par ce correctif.
5. L’API distingue une valeur absente (`None`) d’une valeur fournie mais invalide (`""`, blancs, `1:0`, type non chaîne), et ne transforme pas les secondes en première. Elle ne charge pas ni ne valide le descripteur de release lui-même : l’absence du descripteur doit rester un état amont « version non établie »; un descripteur présent mais invalide ne doit pas être ramené à `None`. Cette distinction d’origine n’est pas transportée par l’API actuelle.

**Réserve :** clarification du contrat/interface nécessaire pour dire explicitement si la forme à quatre membres est une exception AC5, ou comment représenter `NOT VERIFIED` tout en gardant les cinq membres. Cette revue ne modifie pas C8 et n’impose aucune solution.

## 4. Non-régression et intégrité

Résultat de la commande ciblée :

```text
.....................................
37 passed in 5.04s
```

- Lot 1 : 17 tests passants.
- Lot 2 : 20 tests passants.
- Combiné : 37 tests passants.
- AC1–AC4 : couverts par la suite; déterminisme, absence d’écriture, concordance des 15 SHA-256 et mutation de source bloquée passent.
- AC5 : nouveaux tests pour `None`, chaîne vide, espaces, whitespace additionnels, `:` et types non textuels passent.

La suite utilise `PYTHONDONTWRITEBYTECODE=1` et désactive le cache pytest. La preuve d’AC2 reste au niveau applicatif : pas de fichiers de données/rendu/cache produits; les éventuels `__pycache__` sont des artefacts d’interpréteur, pas une persistance Normalization. Le test de garde d’écriture et le test de delta de fichiers passent.

Intégrité sur le commit `7247806046692b281eee58b774d68d6b38f89d0b` :

```text
git diff <commit> -- sxag/core                         -> vide
git status --porcelain -- sxag/core                    -> vide
git diff <commit> -- sxag/tools/core_manifest.py       -> vide
git status --porcelain -- sxag/tools/core_manifest.py  -> non suivi préexistant (outil Lot 1)
```

`core_manifest.py` est un livrable non suivi dans l’arbre de travail, pas une modification au commit; son SHA-256 actuel est celui indiqué en §1 et reste identique à la référence examinée au Lot 1.

## 5. `test_sentinel_baseline.py` — SyntaxError préexistant dans l’arbre

Le fichier était déjà marqué modifié (`M`) dans le statut Git initial de cette contre-vérification. Compilation en mémoire, sans créer de bytecode :

```text
working tree: SyntaxError line=47 offset=44
HEAD: syntax valid
```

Le diff préexistant contient notamment `mock_get         _db_path` à la place de l’appel valide du HEAD (`mock_get_db_path`). Le problème existait donc dans l’arbre de travail avant cette contre-vérification; il n’est pas introduit par le correctif AC5. En revanche, il ne se trouve pas dans le fichier de `HEAD`. Le test baseline n’est pas inclus dans les 37 tests SXAG et n’a pas été modifié.

## 6. État Git et conclusion

HEAD demeure `7247806046692b281eee58b774d68d6b38f89d0b`. Le worktree contenait déjà diverses modifications hors périmètre et les candidats SXAG non suivis. Aucun commit, tag ou push n’a été créé. Aucun fichier existant n’a été modifié par cette revue; seul le présent rapport est ajouté, conformément à l’autorisation.

**Conclusion : PASS WITH RESERVATIONS.** Le défaut AC5 ciblé est corrigé : `None` seul permet l’omission; chaînes vides/blanches, whitespace étendu, `1:0` et types non textuels produisent `BLOCKED`; une version valide produit le `core_release_id` attendu. La réserve restante est l’ambiguïté entre la forme nominale à cinq membres de §4.1 et l’omission AC5/IC-I3. Windows reste `NOT TESTED`. Le Lot 2 demeure **PENDING OWNER ACCEPTANCE**.

Modèle : mode Auto; modèle concret non exposé.

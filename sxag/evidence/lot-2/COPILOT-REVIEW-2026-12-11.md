# SXAG — Revue independante du Lot 2

Date : 2026-12-11
Implémenteur : Freebuff
Reviewer : Copilot
Périmètre : Normalization — livrables non commités de l’arbre de travail
Verdict technique : **FAIL**
Statut du lot : **PENDING OWNER ACCEPTANCE**

Ce verdict vérifie les contrôles du Lot 2 et ne constitue ni une acceptation propriétaire, ni une autorisation d’implémentation ultérieure.

## 1. Référence C8 vérifiée

Contrat vérifié : `agent-exchange/ecc-core-editor-adapters/ECC-IMPLEMENTATION-CONTRACT-C8.md`
SHA-256 : `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639`

Le SHA attendu correspond exactement. L’ancienne empreinte C8 initiale et l’empreinte M-1 n’ont pas été utilisées.

## 2. Fichiers examinés et empreintes

| Fichier | SHA-256 |
|---|---|
| `sxag/normalize/__init__.py` | `eb76407aa12067363c25eef5f30a730ffa4305754afae4c71829746b9ed82de1` |
| `sxag/normalize/view.py` | `e9b47fe5f1840a5a6d01dcee8044d73cd3fddbd0612440f4eb504187bd617bd1` |
| `tests/test_sxag_normalize_view.py` | `33e780433d45fc6f69af9912387bec3d4e21db2750f4897b8a4662dc44c0d90b` |
| `sxag/evidence/lot-2/LOT-2-NORMALIZATION-CONTRACT.md` | `1516a5319ea3aaca198661e83ac77300aa0eeae892bcc7a001923564c3f784bc` |
| `sxag/evidence/lot-2/LOT-2-EVIDENCE-2026-12-11.md` | `e81df5e79659d70da04aac4f318eb947200d158857913e0dd70bd00d7d0e09ca` |
| `sxag/evidence/lot-2/LOT-2-REPORT-2026-12-11.md` | `6c7e053c453d861f198a3f5ffc22e1390b7bc0a5145effcc6472d67b62548044` |

Les trois empreintes communiquées pour le code et les tests correspondent exactement aux fichiers examinés.

## 3. Conformité C8

### §4.1

PASS pour la séparation des responsabilités : la bibliothèque lit un snapshot Git, construit une vue, recalcule les empreintes et ne crée ni Registry, ni Renderer, ni Harness, ni autorisation.

RÉSERVE AC5 : `§4.1` décrit nominalement une vue à cinq membres, tandis que l’implémentation omet `core_release_id` pour toute version non établie. Cette omission est explicitement le comportement du Lot 2 pour une version non observée, sous réserve des règles distinctes de validité de `version` décrites en `§2.4.5`.

### §4.2 I-1, I-2 et IC-I3

I-1 est implémenté : commit résolu, manifeste validé, digest agrégé vérifié, tree contrôlé, sources égales et divergence transformée en `BlockedError`.

I-2 est implémenté : valeur de retour limitée à `view` et `view_hash`, aucune écriture de rendu/Registry.

IC-I3 est suivi pour une version réellement non fournie (`None`) : métadonnée non établie omise. Il est toutefois contredit pour les chaînes vides et composées d’espaces par `§2.4.5`/`IC-P18`, voir AC5.

### §4.3 INV-3 et INV-10

INV-3 est conforme au niveau applicatif : aucune persistance normative, ni copie, ni cache applicatif. Les `__pycache__` observés sont des artefacts possibles de l’interpréteur, pas une base normative.

INV-10 reste : Windows `NOT TESTED`; aucun test Windows n’a été exécuté.

### §5.1, §5.2 et §6

PASS. D6 est consigné dans `LOT-2-NORMALIZATION-CONTRACT.md`; D7 n’est pas déclenché; les livrables respectent le périmètre du Lot 2. Aucun changement n’a été apporté aux composants enregistrés des lots suivants.

### §7.1

Les contrôles AC1, AC2, AC3 et AC4 passent. AC5 ne passe pas pour les deux chaînes invalides selon C8 §2.4.5.

### §8.1 SEC-02, SEC-04 et SEC-05

PASS.

- SEC-02 : identifiant lié au `source_digest` recalculé systématiquement.
- SEC-04 : vue éphémère, texte/source non transformé, digest comparé.
- SEC-05 : aucune permission nouvelle ou fallback; seule la bibliothèque standard et le Lot 1 sont utilisés.

## 4. Interface et données

- Provenance : les 15 blobs sont lus depuis les objets Git du commit `7247806046692b281eee58b774d68d6b38f89d0b` par `git cat-file blob`; le working tree n’est pas utilisé.
- Les cinq membres sont présents pour une version établie : `id`, `kind`, `source`, `source_digest`, `core_release_id`.
- Pour une version non établie, le premier test produit quatre membres en omettant `core_release_id`.
- `source_digest` est recalculé sur les octets lus et comparé au manifeste.
- La canonicalisation JCS est reprise depuis `sxag/tools/core_manifest.py` par chargement du module; aucun calcul JCS n’est dupliqué dans Lot 2.
- Les règles de manifeste ne sont pas réimplémentées; Lot 2 délègue validation, IDs, digest agrégé et construction de release.
- `core_release_id` établie est cohérente : `core:0.1.0:155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26`.

## 5. AC5 — contradiction prioritaire

Rejeu effectué :

```text
None  -> 15 lignes, 4 membres, view_hash 2515074244d20580eb128aed58d222901a7069296fd77bc361a4b986eef1f9b8
""    -> 15 lignes, 4 membres, view_hash 2515074244d20580eb128aed58d222901a7069296fd77bc361a4b986eef1f9b8
"   " -> 15 lignes, 4 membres, view_hash 2515074244d20580eb128aed58d222901a7069296fd77bc361a4b986eef1f9b8
0.1.0 -> 15 lignes, 5 membres, view_hash 057a9234ca40bdd68f8454944aa1a9ff591258a072e0a0d3b61192986a9951f3
```

Constats contractuels :

1. `C8 §2.4.5`/`IC-P18` exige que une `version` soit non vide, non composée uniquement d’espaces, en ASCII imprimable et sans `:`; chaîne vide ou espaces seuls produisent `BLOCKED`.
2. `C8 §7.1 Lot 2 — AC5` exige « version omise si non établie ». Le contrat du Lot 2 applique cela à `None`, chaîne vide et blanc.
3. `C8 §4.1` décrit nominalement cinq membres.
4. `C8 §4.2 IC-I3` dit qu’une métadonnée non établie est omise.

Conclusion : pour `None`, une vue à quatre membres est compatible avec IC-I3 et le critère Lot 2, mais pour `""` et `"   "`, l’implémentation contredit directement §2.4.5/IC-P18. Elle ne produit pas le `BLOCKED` obligatoire pour une version invalide. L’annonce « quatre membres conforme à C8 » est donc **pas entièrement démontrée**.

`core_release_id` est obligatoire lorsqu’une version est établie et que l’on construit une release; il ne doit pas être inventé lorsque la version n’est pas observée. Il ne peut pas être établi à partir d’une chaîne vide ou composée d’espaces.

## 6. AC1–AC5

| Contrôle | Résultat | Preuve |
|---|---|---|
| AC1 déterminisme | PASS | deux appels et deux processus donnent `057a9234ca40bdd68f8454944aa1a9ff591258a072e0a0d3b61192986a9951f3` |
| AC2 absence de persistance | PASS applicatif | aucun fichier applicatif; test de snapshot, ouvertures en écriture et méthodes `write_*` refusées |
| AC3 15 empreintes | PASS | 15/15 recalculs manuels concordent |
| AC4 mutation → BLOCKED | PASS | test monkeypatch sur le blob `sxag/core/LICENSE` |
| AC5 version | FAIL | `""` et `"   "` sont acceptés au lieu d’un `BLOCKED` C8 |

Les tests de mutation, manifeste divergent, source absente, manifeste à 14 entrées et membre supplémentaire passent également.

## 7. Absence de persistance — AC2

La mesure utilisée par Lot 2 reste limitée aux fichiers du dépôt hors `.git`, `venv`, `.venv`, `node_modules`, `__pycache__` et `.pytest_cache`; elle détecte les fichiers applicatifs nouveaux. Le test compagnon monkeypatch `builtins.open`, `Path.write_text`, `Path.write_bytes` et `nv.cm.safe_write`, refusant toute écriture.

Les caches `__pycache__` sont présents sur l’arbre, comme artefacts possibles de l’interpréteur. Ils sont hors périmètre d’INV-3 au sens « persistance/données applicatives ». Le chargement dynamique du Lot 1 désactive `sys.dont_write_bytecode` pendant `exec_module`; le test de revue a été lancé avec `PYTHONDONTWRITEBYTECODE=1` et `-p no:cacheprovider`, donc sa preuve ne revendique aucune création applicative ni interpréteur.

## 8. 34 tests

Commande :

```text
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -p no:cacheprovider tests/test_sxag_core_manifest.py tests/test_sxag_normalize_view.py -q
34 passed in 4.54s
```

- Lot 1 : 17 tests passants.
- Lot 2 : 17 tests passants.
- Combiné : 34 tests passants.

Les 17 tests du Lot 2 ne corrigent pas le défaut AC5 : ils codent précisément l’interprétation litigieuse pour les chaînes vides et les espaces.

## 9. Intégrité du Core Store

Commit/référence : `7247806046692b281eee58b774d68d6b38f89d0b`

Contrôles :

```text
git diff 7247806046692b281eee58b774d68d6b38f89d0b -- sxag/core -> aucune ligne
git status --porcelain -- sxag/core -> aucune ligne
```

Les 15 blobs ont été recalculés individuellement et correspondent aux 15 hashes du manifeste. `sxag/tools/core_manifest.py` a l’empreinte connue `b71dee26ab...` (déjà vérifiée comme Lot 1) et son contenu n’a pas été modifié par cette revue.

Empreintes Lot 1 recalculées :

| Fichier | SHA-256 |
|---|---|
| `sxag/tools/core_manifest.py` | `b71dee26ab5bbe9a7bb0d0df3a50dd1bc877dcdcd0a2914ba514f27ebcfec2d0` |
| `sxag/manifest/core-manifest.v1.json` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| `sxag/manifest/core-manifest.v1.candidate.json` | `155b30c1ea70454bdfbee046308119f021b30e365f808d2896bec60fd2696d26` |
| `sxag/manifest/d5-g-release-evidence.v1.json` | `3db162e1ab4224bb6d24de7d950bd74041ce8242bf71a550e08e5d0c5f569b13` |
| Descripteur de release | `98c9e0b6501ed99eb594bc66f749a4a8335afd29d630d4fce03441f18a92c792` |
| `sxag/evidence/lot-1/core-inventory.v1.json` | `2f82625a10450bc4802ed5180373009cb84833a1182aba63bcc95c4c3171079e` |
| `tests/test_sxag_core_manifest.py` | `e64e5f608c46bb9953b2b300e50cf6a7898ac185e33d4e420e61394d4a3758e6` |

Des fichiers Lot 1 préexistants sont modifiés ou non suivis dans l’arbre de travail (`CANDIDATE.md`, `PUBLICATION-CONDITIONS.md`, manifestes, descripteur); cette revue ne les a pas modifiés. Ils ne sont pas confondus avec les composants de référence du commit C.

## 10. État Git

Avant la revue : HEAD `7247806046692b281eee58b774d68d6b38f89d0b`, branche `a4-arena`, plusieurs modifications préexistantes hors périmètre et les livrables Lot 2 non suivis.

Après la revue, hormis l’ajout autorisé du présent rapport :

- HEAD inchangé : `7247806046692b281eee58b774d68d6b38f89d0b`.
- Aucun commit, tag, push, reset, checkout, stash ou clean.
- Aucun fichier sous `sxag/core/` n’est modifié.
- Les livrables Lot 2 restent hors suivi Git.
- Les modifications préexistantes hors périmètre restent présentes.

## 11. Défauts et réserves

1. **FAIL AC5 :** chaîne vide et chaîne composée d’espaces sont acceptées avec quatre membres au lieu du `BLOCKED` imposé par C8 §2.4.5/IC-P18.
2. **Ambiguïté interne C8 :** IC-I3/AC5 autorisent l’omission d’une métadonnée non établie, tandis que IC-P18 interdit une version vide comme entrée de construction.
3. **Four-membres vs cinq-membres :** `§4.1` expose cinq membres; l’omission est admissible en Lot 2 pour une version non observée, mais les cases vides ne sont pas des versions non observées selon `IC-P18`.
4. **Windows : NOT TESTED**.
5. **Mesure AC2 :** les `__pycache__` ont été exclus du delta comme artefacts interpréteur; cette exclusion ne démontre pas leur absence après une exécution Python sans `PYTHONDONTWRITEBYTECODE`.
6. **Fonctionnel/mocks :** cette revue est documentaire/locale; elle ne fournit aucune preuve Windows, réseau, publication ou isolation système.

Aucune correction de code, test, C8, Registry, Renderer, Adapter, Harness ou Gate n’a été effectuée.

## 12. Modèle utilisé

Mode Auto; le modèle concret sous-jacent n’est pas exposé par l’environnement.

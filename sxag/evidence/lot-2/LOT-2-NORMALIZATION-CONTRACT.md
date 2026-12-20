# SXAG — Lot 2 : contrat de normalisation (D6)

**Date : 2026-12-11. Référence : C8 A1 `a7f9e07f2943f61497de7c4b7bcf9a6e617993fb096e8ac1459c8c32e0e36639`.**

Ce document consigne la décision technique D6 exigée par C8 §5.1 et §5.2
(« D6 consignée dans le contrat du Lot 2 »). Il ne modifie pas C8.

## 1. D6 — forme de la Normalization Layer

| Élément | Décision |
|---|---|
| Forme | Bibliothèque interne Python, `sxag/normalize/` (option 1 du plan) |
| Composant de contrat | Aucun nouveau : la couche reste le composant n° 2 de C8 §4.1 |
| Dépendance | `sxag/tools/core_manifest.py` du Lot 1, chargé par chemin, non dupliqué |
| Dépendances externes | Aucune (bibliothèque standard seulement, Python 3.11+) |
| Persistance | Aucune : ni fichier, ni cache, ni copie normative (INV-3, I-2) |
| Réversibilité | Suppression du dossier `sxag/normalize/` ; aucun autre fichier n'en dépend |

D7 (format des descripteurs) n'est pas déclenchée : le Lot 2 ne crée ni ne lit
de nouveau descripteur et n'ajoute aucun format persistant.

## 2. Interface I-1 — Store → Normalization

```python
build_view(repo, commit, manifest, *, version=None, expected_manifest_digest=None)
    -> {"view": [...], "view_hash": "<sha256 hex>"}
```

- Préconditions vérifiées : commit résoluble, manifeste conforme (15 entrées),
  digest agrégé égal à `expected_manifest_digest` s'il est fourni, tree de
  `sxag/core` complet (15 lignes, mode `100644`, blobs distincts), sources du
  tree égales aux sources du manifeste.
- Toute divergence lève `BlockedError` : aucun résultat partiel, aucun choix
  implicite (I-1, IC-I2).

## 3. Interface I-2 — Normalization → Registry / Renderer

- La vue est une liste en mémoire, triée par `id`, de dictionnaires à cinq
  membres : `id`, `kind`, `source`, `source_digest`, `core_release_id`.
- La seule forme non établie est `None` : `core_release_id` est alors omise et
  la vue garde quatre membres. Cette omission est celle prévue par `IC-I3` et le
  critère AC5 ; ce n'est pas un `BLOCKED`.
- Toute chaîne fournie passe `validate_version` du Lot 1 (C8 §2.4.5, `IC-P18`) :
  chaîne vide, chaîne composée uniquement d'espaces, `:`, caractère hors ASCII
  imprimable, ou type non textuel produisent `BLOCKED`. `""` et `"   "` ne sont
  jamais convertis en `None` (correctif AC5 du 2026-12-11).
- Aucun fichier n'est créé. Le consommateur reçoit la valeur de retour seulement.

## 4. Hash de vue

`view_hash` = SHA-256 des octets RFC 8785 (JCS) de la liste de vue, sans fin de
ligne. La canonicalisation est celle du Lot 1 (`jcs_bytes`), réutilisée par
import. Les clés sont triées par JCS ; l'ordre de la liste est l'ordre `id` du
manifeste, déjà imposé et validé par le Lot 1. Aucune canonicalisation n'est
réimplémentée.

Valeur observée le 2026-12-11, version `0.1.0` :

```text
view_hash = 057a9234ca40bdd68f8454944aa1a9ff591258a072e0a0d3b61192986a9951f3
```

## 5. Enveloppe

L'enveloppe est réduite à `view` et `view_hash`. Aucun champ de version, de
date, de compte, de chemin de fichier ou de statut n'est ajouté : ces valeurs
seraient des métadonnées inventées ou une duplication du manifeste (I-2, IC-I3).

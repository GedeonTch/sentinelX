# SXAG — Lot 2 : acceptation propriétaire

**Date :** 2026-12-11  
**Décision :** `ACCEPTED WITH RESERVATIONS`  
**Portée :** Lot 2 — Normalization uniquement.

## 1. Décision

Le propriétaire accepte le Lot 2 avec réserves. Cette décision clôt le jalon d'acceptation du Lot 2 ; elle ne prononce aucune acceptation de release, promotion d'ancre D5, fusion, publication, tag ou activation.

L'acceptation porte sur l'implémentation livrée, les preuves ciblées et l'interprétation AC5/IC-I3 explicitement retenue ci-dessous. Elle ne rouvre pas les Lots 0 ou 1 et ne modifie pas le contrat normatif C8/A1.

## 2. Interprétation acceptée pour AC5 / IC-I3

Le propriétaire accepte la forme conditionnelle de la vue Normalization :

- **Version établie et valide :** vue à cinq membres, comprenant `id`, `kind`, `source`, `source_digest` et `core_release_id`.
- **Version non établie (`None`) :** vue à quatre membres, sans `core_release_id`. Aucune valeur artificielle n'est inventée pour compléter la vue.
- **Version fournie mais invalide :** résultat `BLOCKED`. Une chaîne vide, une chaîne composée d'espaces, une version non ASCII imprimable, une version contenant `:` ou un type non textuel n'est pas assimilé à une version absente.

Cette interprétation résout, pour l'acceptation du Lot 2, la tension entre la forme nominale à cinq membres de C8 §4.1 et l'omission conditionnelle prévue par AC5/IC-I3. La réserve est conservée explicitement ; C8/A1 n'est pas amendé par cette décision.

## 3. Éléments techniques pris en compte

- Revue indépendante ciblée Copilot AC5 : `PASS WITH RESERVATIONS`.
- Tests ciblés combinés Lot 1 + Lot 2 : **37 passed**.
- Les contrôles AC1 à AC5 sont couverts par les preuves du Lot 2 ; le correctif AC5 distingue `None` d'une chaîne vide ou composée d'espaces.
- La suite complète du dépôt n'est pas revendiquée comme passée. Un fichier de test Sentinel préexistant et modifié dans le workspace (`tests/test_sentinel_baseline.py`) a une erreur de syntaxe qui empêche l'exécution globale ; cet échec n'est pas attribué au Lot 2.

## 4. Réserves et limites conservées

1. **C8 §4.1 / AC5 / IC-I3 :** l'interprétation conditionnelle de quatre ou cinq membres est acceptée pour le Lot 2, sans modification de C8/A1.
2. **Windows :** `NOT TESTED`. Aucune conformité Windows ni validation multiplateforme n'est revendiquée.
3. **Suite complète :** non exécutée avec succès ; seuls les résultats ciblés listés ci-dessus sont revendiqués.
4. **Périmètre :** cette acceptation ne vaut ni promotion de `C′`, ni acceptation du descripteur candidat, ni autorisation de tag ou de GitHub Release.

## 5. État des artefacts et gouvernance

Les rapports de livraison et de revue antérieurs sont conservés comme preuves historiques ; leurs statuts internes décrivent l'état au moment de leur rédaction. Le présent document constitue l'enregistrement de l'acte d'acceptation propriétaire postérieur. Aucun rapport historique n'est réécrit par cette décision.

Aucun changement n'est autorisé ou revendiqué dans `sxag/core/`, C8/A1, le manifeste canonique du Lot 1 ou les décisions déjà prises sur les Lots 0 et 1.

**État final du Lot 2 : `ACCEPTED WITH RESERVATIONS`.**

# Erratum — rapport d’implémentation Lot 4A

**Date :** 2026-12-12
**Document concerné :** `LOT-4A-IMPLEMENTATION-FREEBUFF.md`, §4, ligne R04
**Portée :** correction factuelle ciblée ; le rapport original est conservé sans modification.

La ligne R04 indiquant `ALLOWED (règle SentinelX)` est incorrecte pour le fixture livré. Le résultat observé est **`DENIED`**, conformément à la priorité normative SentinelX. Le fixture, la logique normative et le comportement du code ne sont pas modifiés pour cet erratum.

La correction est vérifiée par l’assertion explicite `test_r04_current_fixture_is_explicitly_denied` et par le run MOCK `f4893def-3243-4978-8ff5-3e0f47e7777d` :

- `sxag/evidence/lot-4a/f4893def-3243-4978-8ff5-3e0f47e7777d/execution-log.txt` : `R04 operation_outcome=DENIED`
- `sxag/evidence/lot-4a/f4893def-3243-4978-8ff5-3e0f47e7777d/run-result.json` : `R04.operation_outcome = DENIED`
- SHA-256 du RunResult : `aaa9f8c8187920d5b29aab98c34c7e4e2b5078d0f9f00820c5e0cd78b84b4008`

Cette preuve reste `MOCK`/`FIXTURE` et ne constitue pas une preuve fonctionnelle ni une acceptation propriétaire du Lot 4A.

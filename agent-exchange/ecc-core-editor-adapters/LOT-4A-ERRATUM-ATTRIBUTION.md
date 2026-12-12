# Erratum — attribution de l'implémentation du Lot 4A

**Date :** 2026-12-13
**Document concerné :** `LOT-4A-IMPLEMENTATION-FREEBUFF.md` (§ en-tête, « Agent : Freebuff (Buffy) »)
**Portée :** correction d'attribution historique uniquement. Le rapport original est conservé sans modification ; aucun constat technique, aucune preuve et aucun statut du rapport ne sont révisés par le présent erratum.

## 1. Ce que l'enregistrement établit

| Fait | Source | Valeur |
|---|---|---|
| Décision de désignation D14 (2026-12-10) | `LOT-0-OWNER-DECISIONS-DOSSIER.md` §5 | Freebuff implémenteur, Copilot reviewer indépendant, propriétaire approbateur. Identité du modèle : `NOT ESTABLISHED`. |
| Commit d'implémentation du Harness (Lot 4A) | `f1feeba` (2026-12-12) | Auteur Git : GedeonTch ; corps du message : `🤖 Generated with Codebuff` + `Co-Authored-By: Codebuff <noreply@codebuff.com>`. **Aucune mention de Freebuff ni de Copilot.** |
| Revue indépendante du Lot 4A | `6b26552` (2026-12-12) | `Co-authored-by: Copilot` ; rapport `LOT-4A-INDEPENDENT-REVIEW-COPILOT.md`, verdict `FAIL`. |
| Corrections post-revue | `bf1c04c` (2026-12-12) | `Co-authored-by: Copilot` ; verdict de revue correspondant appliqué. |

## 2. Correction d'attribution

1. **L'attribution « Freebuff » de l'implémentation du Lot 4A n'est pas corroborée par l'enregistrement Git.** Le commit d'implémentation `f1feeba` désigne l'outil **Codebuff**. Le propriétaire a par ailleurs indiqué que **Copilot** a réalisé l'implémentation précédente. Ces deux sources ne désignent pas le même outil et ne sont pas réconciliables depuis la position de l'auteur du présent erratum ; les deux valeurs sont consignées telles quelles, aucune n'est tranchée.
2. **L'identité du modèle réellement servi reste `NOT ESTABLISHED`** pour Freebuff, Copilot et Codebuff : aucune preuve fournisseur n'est disponible dans le dépôt.
3. **Nemotron n'a aucun lien avec l'implémentation historique du Lot 4A.** La mission de corrections C09/C11 (2026-12-12/13) est portée par un agent dont le modèle configuré est annoncé comme « Nemotron 3.5 Lightning Free » ; l'identité réellement servie n'est pas démontrable depuis l'agent lui-même et reste `NOT ESTABLISHED`. Nemotron n'est pas l'auteur du Lot 4A historique.

## 3. Distinction des rôles à la date des corrections

| Rôle (C8 §8.4) | Identité | État |
|---|---|---|
| 1 — Implémenteur historique du Lot 4A | Codebuff (Git `f1feeba`) / Copilot (déclaration propriétaire) — non réconciliés | `NOT ESTABLISHED` (modèle) |
| 1 — Auteur des corrections C09/C11 (2026-12-13) | Agent OpenCode, modèle configuré annoncé « Nemotron 3.5 Lightning Free » | modèle `NOT ESTABLISHED` ; acteur de session attribuable (`agent:opencode:model-NOT-ESTABLISHED`) |
| Acteur exécutant les runs du Harness | Même agent de session que l'auteur des corrections | attribuable par `--actor-ref` (obligatoire depuis les corrections) |
| 2 — Auteur du manifeste | Non établi par les preuves disponibles | `NOT VERIFIED` |
| 3 — Préparateur du rapport (RunResult) | L'acteur exécutant le run | cumul déclaré (`implementer=report_preparer`) |
| 4 — Reviewer indépendant des corrections | Aucun. Copilot ne peut pas être reviewer indépendant de son propre travail (`bf1c04c` co-signé Copilot) | absent → C11 `BLOCKED` |
| 5 — Propriétaire | GedeonTch | acceptation seule compétente |

## 4. Conséquences

- Le champ `ACTOR_REF = "agent:freebuff"` du Harness est la désignation D14 de record, **pas** une observation de l'acteur d'un run donné. Les corrections rendent l'acteur déclaratif (`--actor-ref` obligatoire) ; toute révision de la valeur par défaut ou de D14 reste une décision propriétaire.
- Aucune preuve C11 positive ne peut être créée avant une véritable revue par un acteur indépendant du travail corrigé ; C11 reste `BLOCKED` et `reviewer_ref = NOT VERIFIED` dans les RunResult produits avant cette revue.
- Le présent erratum ne modifie ni C8, ni A1, ni R8, ni aucun composant Core, ni le rapport original.

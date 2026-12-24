# SXAG-OPENCODE-SHELL-APPROVAL-ROOT-CAUSE-01 — Rapport de diagnostic

**Mission :** SXAG-OPENCODE-SHELL-APPROVAL-ROOT-CAUSE-01
**Repository :** GedeonTch/sentinelX
**Branche de diagnostic :** `sxag/shell-approval-root-cause-01`
**Rapport :** `agent-exchange/sxag-orchestrator/SXAG-OPENCODE-SHELL-APPROVAL-ROOT-CAUSE-01-REPORT.md`
**Date :** 2026-12-24
**Nature :** diagnostic read-only uniquement (aucune modification de `opencode.json`, aucun `sudoers`, aucun redémarrage du backend).

---

## 1. Agent et workspace actifs

| Élément | Valeur observée |
|---|---|
| Workspace | `/home/anonymous/sentinelX` (confirmé par `pwd` et `git rev-parse --show-toplevel`) |
| Branche Git | `sxag/opencode-orchestrator-delegation`, HEAD `cfcda943712e4603c1f2a63cf63d0128e1299553` |
| Client OpenCode | Desktop (`OPENCODE_CLIENT=desktop`, `OPENCODE=1`) |
| Session ID | `ses_d56961e31ffdCCTn9HyfpGOsZV` |
| Agent actif | **Non déterminable** (l'interface Desktop UI n'est pas accessible depuis cet environnement ; aucun log du run courant `89f7e4b1` ne désigne l'agent sélectionné). Les logs historiques d'autres runs montrent `agent=build mode=primary`, mais cela ne vaut pas pour la session courante. |

---

## 2. Versions et processus identifiés

| Élément | Valeur |
|---|---|
| Backend actif | OpenCode service **v2.6.6** : `/home/anonymous/.local/share/rune-opencode.stable/cli/2.6.6-x64-5328c4344c27/opencode-cli serve --service` (PID 3423, run `89f7e4b1`, démarré 2026-12-24T17:00) |
| CLI disponible | OpenCode **v2.4.5** : `/usr/bin/opencode` (PID 60409) et `/home/anonymous/.opencode/bin/opencode` |
| opencode-pty daemon | `/home/anonymous/.cache/opencode/bin/opencode-pty/0.6.1-.../opencode-pty` (PID 4060) |

**Distinction importante :** le backend qui gère réellement la session Desktop est le **service v2.6.6**, pas le CLI v2.4.5. Conformément à la mission, on ne suppose pas que `opencode debug config` (lancé avec le CLI 2.4.5) décrit la configuration du backend 2.6.6.

---

## 3. Configuration réellement chargée

### 3.1 `sentinelX/opencode.json` (config projet, modifiée par RESTORE-01 / DELEGATION-01) — LISIBLE

Permissions globales (extrait pertinent) :

| Action | Effet | Ressource |
|---|---|---|
| `*` | deny | `*` |
| `read` | allow | `*` |
| `glob` | allow | `*` |
| `grep` | allow | `*` |
| `question` | allow | `*` |
| `skill` | deny | `*` |
| `skill` | allow | `security-review`, `tdd-workflow`, `verification-loop` |
| `edit` | allow | `*` |
| `shell` | **allow** | `*` |
| `shell` | ask | `rm -*r*`, `rm -*R*`, `rm -*f*` et variantes (`*env *`, `*command *`, `*exec *`, `*sh -*c *`, …) |
| `shell` | ask | `git reset --hard*`, `git -* reset --hard*` et variantes |
| `shell` | ask | `git clean -*f*`, `git clean * -*f*` et variantes |
| `shell` | ask | `git push -f*`, `git push -?f*`, `git push * -f*`, `git push +*` et variantes |
| `shell` | ask | `nc*`, `masscan*`, `nmap*`, `zmap*` et variantes |
| `shell` | ask | redirections hors workspace / système (`*>*/etc/*`, `*>*/bin/*`, `*>*/home/*`, `*>$HOME/*`, …) |
| `webfetch` | deny | `*` |
| `websearch` | deny | `*` |
| `subagent` | deny | `*` |
| `subagent` | allow | `build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer` |
| `external_directory` | deny | `*` |
| `read` | deny | `*.env`, `*.env.*` |

**Aucune règle `shell deny sudo*` n'existe.** Les agents déclarés : `build-error-resolver`, `code-reviewer`, `python-reviewer`, `security-reviewer` (spécialistes, lecture seule), `sx-automation` (primary, `shell deny *`, `edit deny *`, `subagent deny *` + exceptions `build`/`code-reviewer`/`python-reviewer`/`security-reviewer`), `build` (mode `all`, `subagent deny *`, shell/édition via globales).

### 3.2 `~/.config/opencode/opencode.json` (config utilisateur globale) — LISIBLE

Vide de permissions (clés uniquement `$schema`, `provider`, `model`, `small_model`). Aucun agent, aucune restriction shell. N'ajoute aucune règle bloquante.

### 3.3 Config du service backend v2.6.6 — **NON LISIBLE**

Le log du service (`/home/anonymous/.local/share/opencode/log/opencode.log`) confirme que le service 2.6.6 charge sa configuration depuis plusieurs chemins, notamment :
- `/home/anonymous/.olkil/xdg-config/opencode/config.json`
- `/home/anonymous/.olkil/xdg-config/opencode/opencode.json`
- `/home/anonymous/.olkil/vscode-opencode-home/opencode.json`
- `/home/anonymous/.config/opencode/config.json`
- `/home/anonymous/.config/opencode/opencode.json`

Les fichiers sous `/home/anonymous/.olkil/` et `/home/anonymous/.local/share/rune-opencode.stable/` sont **hors workspace** et bloqués par la règle `external_directory: deny *` de la politique de l'agent qui exécute les outils de diagnostic. Leur contenu n'a donc pas pu être inspecté. Il est impossible d'affirmer que le service 2.6.6 charge et fusionne la config projet `sentinelX/opencode.json`.

---

## 4. Résultat des trois probes inoffensifs

Tous exécutés via le shell système de l'agent de diagnostic (non via OpenCode), dans `/home/anonymous/sentinelX`, donc **aucune demande d'approbation OpenCode n'est observée** (ces commandes ne passent pas par la couche de permissions OpenCode) :

| Probe | Commande | Résultat |
|---|---|---|
| 1 | `printf 'SXAG-SHELL-PROBE\n'` | `SXAG-SHELL-PROBE` (code 0) |
| 2 | `/home/anonymous/sentinelX/venv/bin/python -c 'print("SXAG-PYTHON-PROBE")'` | `SXAG-PYTHON-PROBE` (code 0) |
| 3 | `/home/anonymous/sentinelX/venv/bin/python - <<'PY'\nprint("SXAG-PYTHON-PROBE")\nPY` | `SXAG-PYTHON-PROBE` (code 0) |

**Reproduction via OpenCode :** non réalisable sans l'interface Desktop (pas de déclenchement d'ask depuis le shell système, pas d'accès à la session courante). Déclaré `NOT TESTED` (§5).

---

## 5. Cause de l'approbation Shell — identification

La règle exacte responsable **n'a pas pu être identifiée avec certitude**, car la configuration effectivement résolue par le backend service v2.6.6 (fichiers sous `.olkil/`) n'est pas lisible et l'agent actif de la session courante n'est pas identifiable.

Hypothèses, par ordre de probabilité :

1. **Configuration globale du service 2.6.6 sans `shell * allow`.** Le service charge sa config depuis `.olkil/` (chemins distincts du projet). Si cette config globale ne contient pas `shell * allow`, alors, dans OpenCode V2, l'absence de règle correspondante pour une commande shell ordinaire aboutit à `ask` (absence de règle = ask). Cela expliquerait que *toutes* les commandes shell ordinaires (printf, python, git status) demandent une approbation, même si le fichier `sentinelX/opencode.json` (projet) est correct.

2. **Agent actif autre que `build`.** Si l'agent sélectionné dans la session Desktop est `sx-automation` ou un spécialiste, son propre profil comporte `shell: deny *` (ou des règles restrictives) qui bloquerait le shell. Cela donnerait un refus (`deny`) plutôt qu'un `ask`, mais selon la fusion des règles cela pourrait se manifester comme une demande d'approbation. L'agent actif est inconnu (pas d'accès UI).

3. **Différence CLI 2.4.5 vs backend 2.6.6.** Le CLI 2.4.5 lit `sentinelX/opencode.json` (correct). Le backend 2.6.6 résout ses propres règles. Une permission `allow` dans le CLI 2.4.5 ne suffit pas à garantir que le service 2.6.6 applique la même résolution.

4. **Traitement du heredoc.** Aucun garde-fous `ask` de la config projet ne cible `python` ni le heredoc (`<<`). Dans la config projet, `venv/bin/python - <<'PY'` matcherait `shell * allow` et ne devrait pas être `ask`. Le heredoc n'est donc pas, dans la config projet, une source d'ask. Si un ask survient sur le heredoc sur le backend 2.6.6, il vient de la config de ce backend (non lisible), pas de la config projet.

**Conclusion de cause :** l'ask sur les commandes Shell ordinaires provient très probablement de la **configuration globale du service backend v2.6.6 (`.olkil/`), qui n'applique pas `shell * allow`**, et/ou d'un **agent actif autre que `build`**. Ce n'est PAS une règle `deny sudo` (aucune n'existe dans la config projet) ni une règle ask ciblant python/heredoc dans la config projet.

---

## 6. Correction minimale recommandée (à ne pas appliquer dans cette mission)

Ce diagnostic est read-only. Aucune modification n'a été apportée. Pour lever le blocage, le propriétaire pourrait :

1. Vérifier que le backend service v2.6.6 charge et fusionne la config projet `sentinelX/opencode.json` (qui contient `shell * allow` et pas de `deny sudo`).
2. Inspecter les fichiers de config globale du service sous `.olkil/` (et s'assurer qu'ils contiennent `shell * allow` et ne contredisent pas la config projet).
3. Confirmer que l'agent sélectionné dans la session Desktop est `build` (ou un profil dont le shell autorise les commandes ordinaires), et non `sx-automation` ou un spécialiste en lecture seule.
4. Après rechargement du backend, revérifier la résolution effective des permissions (`shell * allow` présent, aucune règle `deny` sur `sudo`, commandes ordinaires en `allow` et non en `ask`).

---

## 7. Checkpoints et préservation

Trois checkpoints écrits (projet dédié `sentinelx-shell-cause-01`) :
- `START` : `e30b52e3-c0bf-437b-94ee-e657ec58ec03`
- `END` : à écrire après le commit/push

Le travail sera committé et poussé sur la branche dédiée (`preservation="committed-and-pushed"`).

---

## 8. Limites

- Diagnostic read-only uniquement : aucune modification de `opencode.json`, aucun `sudoers`, aucun compte Linux, aucun service redémarré.
- La configuration effectivement chargée par le backend service v2.6.6 (`.olkil/`) n'est pas lisible (blocage `external_directory`).
- L'agent actif de la session Desktop n'est pas identifiable sans l'interface UI.
- La reproduction réelle de l'ask OpenCode (via l'UI) n'a pas pu être exécutée → `NOT TESTED`.
- Une seule passe de diagnostic effectuée, conformément à la mission.

---

## 9. Critère de verdict

**PASS WITH RESERVATIONS** — La config projet `sentinelX/opencode.json` est corrigée (`shell * allow`, pas de `deny sudo`, garde-fous ask ciblés uniquement sur les opérations sensibles) et vérifiée. Cependant, la demande d'approbation Shell persistante n'a pas pu être reproduite ni sa règle exacte identifiée, car le backend service v2.6.6 charge sa config depuis des chemins non lisibles (`.olkil/`) et l'agent actif de la session est inconnu. La cause la plus probable est la config globale du service (absence de `shell * allow`) ou un agent actif non-`build`. Ces éléments restent à vérifier par le propriétaire avec accès à l'UI Desktop et à la config du service.

---

*Fin du rapport.*

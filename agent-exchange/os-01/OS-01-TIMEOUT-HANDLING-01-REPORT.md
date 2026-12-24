# OS-01-TIMEOUT-HANDLING-01 — Rapport de livraison

- **Date :** 2026-12-24
- **Dépôt :** `GedeonTch/sentinelX`
- **Worktree :** `.worktrees/os-01-timeout-handling-01`
- **Branche :** `os-01/timeout-handling-01`
- **Base :** `origin/a4-arena` à `b7add939ec5583292e8a87c4f56a82bb651ba794`
- **Périmètre :** chemin timeout de l'identification OS Nmap dans `recon/device_fingerprint.py` et tests de non-régression associés.
- **Verdict :** **`PASS`** — correctif ciblé implémenté et vérifié par tests synthétiques ; timeout de 60 s inchangé ; aucun fichier hors périmètre modifié.

> Ce verdict porte uniquement sur le correctif demandé. Aucune mesure réseau réelle de 60 s n'a été exécutée dans cette mission et la décision **DEC-12** sur une éventuelle modification du timeout reste ouverte.

---

## 1. Objectif et exigences

1. Préserver les sorties partielles `stdout`/`stderr` disponibles dans le chemin `subprocess.TimeoutExpired`.
2. Conserver un décodage sûr et la rédaction des données diagnostiques sensibles.
3. Ne jamais parser ni promouvoir comme empreinte un XML OS tronqué ou invalide.
4. Ne pas modifier le timeout de 60 secondes.
5. Préserver l'hôte découvert et le pipeline existant (`Finding`, `evidence`, comptage des échecs OS).
6. Livrer des tests ciblés de non-régression, un rapport, les checkpoints SXAG, puis committer et pousser la branche seule sans fusion.

---

## 2. Modifications livrées

### 2.1 `recon/device_fingerprint.py`

- **Diagnostics de timeout bornés et rédigés** (`_MAX_DIAGNOSTIC_STDERR = 200`, `_safe_decode_output`, `_timeout_output_metadata`, `_timeout_diagnostics`, `_run_nmap`) :
  - `stdout` partiel : seule une métadonnée bornée est publiée — nombre d'octets et `sha256` — sans exposer ni parser le XML tronqué ;
  - `stderr` partiel : décodage via `_decode_output()` avec repli sûr en cas d'échec secondaire, rédaction via `redact_diagnostic()`, normalisation des retours ligne et troncature à 200 caractères ;
  - les diagnostics sont échappés pour l'affichage Rich (`escape()`) et inclus dans `DiscoveryFailed` sans jamais masquer l'exception d'origine (`raise ... from exc`).
- **Sorties d'erreur existantes durcies** : le message de sortie non nulle rédige et échappe `stderr` ; une sortie vide est signalée distinctement par un message dédié.
- **Rejet du XML OS invalide** (`_is_valid_os_xml`) :
  - dans `fingerprint()`, un XML OS non bien formé incrémente `os_detection_failures`, remet `os_xml = None` et affiche un message distinct (`Réponse XML invalide...`) ;
  - dans `_parse_host()`, un XML OS invalide est également écarté avant tout parsing ou ajout dans `evidence.raw` ;
  - un XML valide sans `osmatch` reste traité séparément (`Aucune empreinte du système exploitable...`) et conserve le comportement existant.
- **Invariants préservés** :
  - `_run_nmap_os()` appelle toujours `_run_nmap(cmd, timeout=60)` ;
  - l'hôte découvert est conservé avec `service_version=""` et sans `[os]` dans `evidence.raw` en cas de timeout ou de XML invalide ;
  - la découverte ping, la logique `sudo` et le pipeline `cli.py` ne sont pas modifiés.

### 2.2 `tests/test_device_fingerprint.py`

Ajout de deux classes de tests synthétiques (18 tests paramétrés inclus) :

- `TestOsTimeoutDiagnostics` : métadonnées de `stdout` partiel sans XML brut, rédaction et borne de `stderr`, gestion `bytes`/`str`/`None`/UTF-8 invalide, résistance à une exception secondaire de décodage.
- `TestOsFailureDistinctions` : conservation de l'hôte via `fingerprint()`, absence de XML tronqué dans la preuve, timeout de production vérifié à 60 s, distinction timeout / `FileNotFoundError` / sortie non nulle / sortie vide / absence de privilèges / XML invalide / XML valide sans `osmatch` / XML valide avec `osmatch`.

Aucun canary de secret réel n'est utilisé : les valeurs de test sont synthétiques.

---

## 3. Preuves de vérification

Environnement : Python `3.12.3`, pytest `9.1.1`, `HOME` isolé, `umask 022`.

| Commande | Résultat |
|---|---|
| `pytest tests/test_device_fingerprint.py -k 'OsTimeoutDiagnostics or OsFailureDistinctions' -q` | `18 passed, 57 deselected` |
| `pytest tests/test_device_fingerprint.py tests/test_process_control.py tests/test_scan_sudo.py tests/test_scan_adapters.py tests/test_cli_coherence.py -k 'not progress_label' -q --tb=short` | `213 passed, 2 deselected` (84,71 s) |
| `git diff --check` | propre (aucune erreur d'espace blanc) |

Les 2 tests désélectionnés sont les tests transitoires connus `progress_label` liés au rendu Rich, déjà signalés dans le diagnostic OS-01-MEASUREMENT-01 ; ils ne sont pas modifiés par ce correctif.

---

## 4. Sécurité et limites

- **Secrets :** `stderr` et le message de sortie non nulle passent par `redact_diagnostic()` ; les tests vérifient que `password=` et `token=` ne laissent pas fuiter leurs valeurs.
- **XML non fiable :** aucun XML partiel de timeout n'est décodé comme preuve ou stocké dans `evidence.raw` ; un XML invalide est rejeté avant `_parse_host()`.
- **Bornage :** la métadonnée `stdout` est constante (longueur + empreinte SHA-256) et `stderr` est limité à 200 caractères.
- **Limite de validation :** les tests sont synthétiques et fondés sur des sous-processus simulés ; aucune cible réseau n'a été scannée et aucune durée réelle de 60 s n'a été mesurée dans ce lot.
- **Décision ouverte :** le timeout reste fixé à 60 s ; DEC-12 n'est pas tranchée par ce correctif.
- **Périmètre :** `_run_nmap_os()`, la découverte ping, le chemin `os_with_context()` et le pipeline CLI ne changent pas.

---

## 5. Traçabilité SXAG

- **Skills chargés :** `tdd-workflow`, `verification-loop` ; checklist `security-review` consultée pour les aspects XML, sous-processus et diagnostics.
- **Spécialistes :** non sollicités (correctif local ciblé sur un module et ses tests).
- **Shared Memory :** `project_id="sentinelx-os-01-timeout-handling-01"`, `task_ref="CP/OS-01-TIMEOUT-HANDLING-01"`.
  - `START` : `dff2c36b-7417-43a8-9691-5d119ac7dff8`
  - `STEP` : `7b1712e8-41a3-40d9-846a-314634789b1e`
  - `END` : écrit après commit et push de la branche, avec `preservation="committed-and-pushed"`.
- **Livraison Git :** branche `os-01/timeout-handling-01` uniquement ; aucune fusion dans `main`, `a4-arena` ou une autre branche.

---

## 6. Fichiers touchés

- `recon/device_fingerprint.py` (+81 / -5)
- `tests/test_device_fingerprint.py` (+263 / -0)
- `agent-exchange/os-01/OS-01-TIMEOUT-HANDLING-01-REPORT.md` (ce rapport)
- `sxag/memory/handoffs/sentinelx-os-01-timeout-handling-01/` (checkpoints SXAG START, STEP, END)

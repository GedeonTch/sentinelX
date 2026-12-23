# CLI-UX-01 — Implementation report (owner approved)

**Mission:** `CLI-UX-01-IMPLEMENTATION-01`
**Branch:** `cli-ux-01/implementation-approved`
**Actual base SHA (`origin/a4-arena`):** `9cfae14e212e33d4e0601529eb39c24545d877ce`
**Implementation commit SHA:** `2e167b3159e4e9228f6cf15a5a384bbe520b8bf6`
**Report commit:** separate commit on the same branch, after the implementation commit.

## Preflight

- `git fetch origin --prune` was run before any work.
- `origin/a4-arena` was at `9cfae14e212e33d4e0601529eb39c24545d877ce`.
- `git diff --stat 73303f0 origin/a4-arena -- cli.py recon/device_fingerprint.py detect/tcp_scan.py detect/smb_enum.py core/finding.py` produced no output. The four source files did not change after plan preparation.
- The branch was created from the actual `origin/a4-arena` in an isolated worktree at `/tmp/cli-ux-01-impl`.
- `a4-arena` and `main` were not modified. No merge was done.

## Files changed

| File | Role |
|------|------|
| `cli.py` | C2 classification rule, C3 unified SMB presentation, A3 Finding State explanation, B2 batch confirmation labels |
| `recon/device_fingerprint.py` | B1 confirmation prompt and cancellation message |
| `detect/tcp_scan.py` | C1 results, B2 confirmation/cancellation prompts |
| `detect/smb_enum.py` | B3 French failure message |
| `tests/test_cli.py` | C2/C3/A3 regression tests and updated SMB failure assertions |
| `tests/test_device_fingerprint.py` | B1 prompt/context tests |
| `tests/test_scan_confirmations.py` | Updated discovery prompt and module-name checks |
| `tests/test_tcp_scan.py` | C1/B2 message tests and nmap diagnostic preservation tests |
| `tests/test_smb_enum.py` | Updated failure assertions to the French wording |

## Implementation by lot

### A1 — Inventory classification (decision C2 = A)

`cli.py:_is_inventory_observation()` is still the single classification point. It returns `True` when:

- `module == "device_fingerprint"`; or
- `module == "smb_enum"` **and** `severity == Severity.INFO` **and** `category in (Category.NETWORK, Category.SERVICE)`.

All other Findings are Security Findings. `Category` was added to the existing `core.finding` import; `core/finding.py` was not modified.

### A2 — SMB rendering and unified inventory presentation (decision C3 = B)

`cli.py:_render_smb_results()` now:

- classifies with `_is_inventory_observation()` only;
- renders **one** `SMB Inventory — {target}` section that contains:
  - the password policy summary once, when a policy Finding exists;
  - `Inventory Observations (M)` with a table of all inventory observations (`ID`, `Observation`, `Detail`, `Confidence`);
  - useful legacy details once per observation: domain (`Workgroup/Domain`), users (count and usernames), shares (accessible / access refused), and `smb_access_refused` (`Session anonyme refusée`);
- renders a separate `Security Findings (N)` block with `_render_security_block()`, sorted by severity, including the empty-block message when there are no security Findings;
- keeps the session line and `findings show` hint.

No persisted SMB Finding is dropped: every Finding is either in the unified inventory table or in the Security Findings block.

### A3 — Finding State in `findings show`

`cli.py:_render_finding_detail()` now explains State on the help line:

`State: lifecycle of the Finding — OPEN=actif, VERIFIED=confirmé par rescan, REMEDIATED=corrigé et vérifié, ACCEPTED=risque accepté`

The Finding model and state transitions were not changed.

### B1 — `device_fingerprint` messages

- Confirmation prompt: `[Découverte] Démarrer la découverte d'hôtes sur {target}?`
- `discovery_with_context()` cancellation message: `Découverte des hôtes annulée.`

### B2 — `tcp_scan` messages (decision C1 = A)

- `tcp_scan()` prompt: `[Analyse TCP] Analyser les ports TCP {ports} sur {target} (profil : {profile})?`
- `tcp_scan_with_context()` prompt: `[Analyse TCP] Scanner les ports TCP {ports} sur {target} (profil : {profile})?`
- `tcp_scan_with_context()` cancellation: `Analyse TCP annulée.`
- Result messages:
  - `Aucune réponse de l'analyse TCP sur {target}.`
  - `Hôte {target} hors ligne ou non rapporté par l'analyse.`
- Genuine diagnostics keep the tool name (`nmap not found`, `nmap TCP scan timed out`, `nmap error`, `failed (exit N)`, XML parsing errors, invalid port diagnostics).
- Also aligned the `netlab scan` batch consent label in `cli.py:_confirm_batch_scan()` to product labels (`[Analyse TCP]`, `[Analyse UDP]`) so the confirmation path sends no internal module name. The consent behavior and T25 flow are unchanged.

### B3 — `smb_enum` failure message

`detect/smb_enum.py:_report_failure()` now displays:

`Énumération SMB ÉCHOUÉE sur {target} : {reason}. Aucun résultat : ce n'est pas une absence de partages ou d'informations de domaine.`

## Constraint confirmation

- `core/finding.py` and `core/logger.py`: not modified.
- `detect/udp_scan.py`: not modified.
- `Finding.evidence.command`: not altered.
- `netlab doctor` output: not altered.
- T21 grouping and its classification/scoring behavior: unchanged outside the approved inventory rule.
- CLI-UX-01-B functionality: not reopened.
- `_is_inventory_observation()` remains the single classification point.

## Tests executed

All commands were run in `/tmp/cli-ux-01-impl` at implementation commit `2e167b3159e4e9228f6cf15a5a384bbe520b8bf6`.

| Command | Result |
|---------|--------|
| `python3 -m pytest tests/test_cli.py tests/test_device_fingerprint.py tests/test_scan_confirmations.py tests/test_tcp_scan.py tests/test_smb_enum.py -q` | `594 passed in 91.99s` |
| `python3 -m pytest tests/test_cli.py -k "T21 or grouped" -q` | `11 passed, 155 deselected` |
| `python3 -m pytest tests/test_tcp_scan.py -k "TestTcpScanUserMessages" -q` | `7 passed, 142 deselected` |
| `python3 -m pytest tests/test_scan_adapters.py tests/test_cli_coherence.py -q` | `94 passed in 78.42s` |
| `git diff --check` | exit 0, no whitespace errors |

New tests cover:

- every C2 classification case: device fingerprint, SMB domain, `smb_access_refused`, `smb_users_enumerated`, INFO shares, real security Findings (including SMBv1 and ADMIN$ CREDENTIAL/MEDIUM), CONFIG/INFO SMB Finding excluded, and TCP Findings excluded;
- dynamic SMB Security and Inventory counts;
- one unified SMB inventory section with no duplicate observation values;
- preserved domain, users, share access and password policy information;
- every persisted SMB Finding present in the CLI output;
- Finding State explanation with all four `FindingStatus` values;
- prompts without internal module names (`device_fingerprint`, `tcp_scan`, `udp_scan`);
- French cancellation and failure messages;
- reformulated TCP result messages;
- preserved `nmap` diagnostics.

No pre-existing test failures were observed in the executed suites.

## Known limitations and reservations

- The full repository test suite (106 test files) was not run. The five required test files and two closely related scan/CLI suites were run; all passed.
- No interactive `netlab` command was run against real targets; rendering was checked through Rich console capture in tests.
- The worktree `/tmp/cli-ux-01-impl` remains in place and still holds branch `cli-ux-01/implementation-approved`.

## Confirmation on integration

`a4-arena` was not modified. `main` was not modified. The implementation branch was pushed for separate review and integration.

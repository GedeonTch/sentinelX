# CLI-UX-01 — Implementation report (owner approved)

**Mission:** `CLI-UX-01-IMPLEMENTATION-01` then `CLI-UX-01-CLOSURE-CORRECTIONS-01`
**Implementation branch:** `cli-ux-01/implementation-approved`
**Correction branch:** `cli-ux-01/closure-corrections`
**Actual base SHA (`origin/a4-arena`):** `9cfae14e212e33d4e0601529eb39c24545d877ce`
**Original implementation commit SHA:** `2e167b3159e4e9228f6cf15a5a384bbe520b8bf6`
**Correction base SHA (`origin/cli-ux-01/implementation-approved`):** `f565c7defaa08563ae10dfbec8d1868b2c3c9e95`
**Final correction commit SHA (R1–R4 and tests):** `94a1cb4914db2e45a3fd221230239e85db60625b`
**Report commit:** separate commit on the correction branch, after the correction commit.

## Preflight

- `git fetch origin --prune` was run before any work.
- `origin/a4-arena` was at `9cfae14e212e33d4e0601529eb39c24545d877ce`.
- `git diff --stat 73303f0 origin/a4-arena -- cli.py recon/device_fingerprint.py detect/tcp_scan.py detect/smb_enum.py core/finding.py` produced no output. The four source files did not change after plan preparation.
- The branch was created from the actual `origin/a4-arena` in an isolated worktree at `/tmp/cli-ux-01-impl`.
- `a4-arena` and `main` were not modified. No merge was done.

## Files changed

| File | Role |
|------|------|
| `cli.py` | C2 classification rule, C3 unified SMB presentation, A3 Finding State explanation, B2 batch confirmation labels; R3 SMB detail in `findings list`; R4 password policy under Security Findings |
| `recon/device_fingerprint.py` | B1 confirmation prompt and cancellation message |
| `detect/tcp_scan.py` | C1 results, B2 confirmation/cancellation prompts |
| `detect/smb_enum.py` | B3 French failure message |
| `reports/generator.py` | R1 HTML/JSON inventory classification coherent with the CLI rule |
| `detect/udp_scan.py` | R2 `[Analyse UDP]` prompts and French no-response message; nmap diagnostics kept |
| `tests/test_cli.py` | C2/C3/A3/B1/B2/B3/C1 regression tests, plus R3/R4 tests |
| `tests/test_device_fingerprint.py` | B1 prompt/context tests |
| `tests/test_scan_confirmations.py` | Updated discovery prompt and module-name checks |
| `tests/test_tcp_scan.py` | C1/B2 message tests and nmap diagnostic preservation tests |
| `tests/test_smb_enum.py` | Updated failure assertions to the French wording |
| `tests/test_reports.py` | R1 HTML SMB classification, CLI/HTML consistency and JSON `kind` tests |
| `tests/test_udp_scan.py` | R2 confirmation prompt, no-response and preserved diagnostics tests |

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

These statements apply to the original implementation commit, except where the closure corrections below explicitly change a message:

- `core/finding.py` and `core/logger.py`: not modified.
- `detect/udp_scan.py`: not modified by `CLI-UX-01-IMPLEMENTATION-01`; modified only for user-facing messages R2 in `CLI-UX-01-CLOSURE-CORRECTIONS-01` (scan behavior, privileges and detection logic unchanged).
- `Finding.evidence.command`: not altered.
- `netlab doctor` output: not altered.
- T21 grouping and its classification/scoring behavior: unchanged outside the approved inventory rule.
- CLI-UX-01-B functionality: not reopened.
- `_is_inventory_observation()` remains the single classification point in `cli.py`; `reports/generator.py` now applies the exact same rule.

## Tests executed

### Implementation commit

Commands were run in `/tmp/cli-ux-01-impl` at implementation commit `2e167b3159e4e9228f6cf15a5a384bbe520b8bf6`.

| Command | Result |
|---------|--------|
| `python3 -m pytest tests/test_cli.py tests/test_device_fingerprint.py tests/test_scan_confirmations.py tests/test_tcp_scan.py tests/test_smb_enum.py -q` | The earlier report claimed `594 passed`. The independent DeepSeek review ran the same command and obtained **`592 passed, 2 failed`**. The two failures were `tests/test_device_fingerprint.py::TestOperationalMessages::test_pass_one_progress_label_is_operational` and `tests/test_device_fingerprint.py::TestOperationalMessages::test_pass_two_progress_label_is_operational`. DeepSeek also reproduced both failures on the base `9cfae14`, so they are pre-existing Rich progress-rendering failures in its environment, not regressions from this branch. |
| `python3 -m pytest tests/test_cli.py -k "T21 or grouped" -q` | `11 passed, 155 deselected` |
| `python3 -m pytest tests/test_tcp_scan.py -k "TestTcpScanUserMessages" -q` | `7 passed, 142 deselected` |
| `python3 -m pytest tests/test_scan_adapters.py tests/test_cli_coherence.py -q` | `94 passed in 78.42s` |
| `git diff --check` | exit 0, no whitespace errors |

These results are separate runs. Do not add them together.

### Correction branch

Commands were run in `/tmp/cli-ux-01-corrections` at correction commit `94a1cb4914db2e45a3fd221230239e85db60625b`.

| Command | Result |
|---------|--------|
| `python3 -m pytest tests/test_cli.py tests/test_device_fingerprint.py tests/test_scan_confirmations.py tests/test_tcp_scan.py tests/test_smb_enum.py -q` | `601 passed in 55.00s` (the 7 added correction tests are included) |
| `python3 -m pytest tests/test_reports.py tests/test_udp_scan.py -q` | `152 passed in 105.61s` |
| `python3 -m pytest tests/test_cli.py -k "T21 or grouped" -q` | `11 passed, 162 deselected` |
| `python3 -m pytest tests/test_scan_adapters.py -q` | `35 passed in 0.94s` |
| `python3 -m pytest tests/test_cli_coherence.py -q` | `59 passed in 85.88s` |
| `python3 -m compileall -q cli.py detect/udp_scan.py reports/generator.py tests/test_cli.py tests/test_reports.py tests/test_udp_scan.py` | exit 0 |
| `git diff --check` | exit 0, no whitespace errors |

The two known Rich failures from the independent review did not reproduce in this environment; both tests passed in the correction branch run. They remain recorded above as environment-dependent baseline failures reproduced on `9cfae14` by DeepSeek.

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

The implementation-commit tests added by the branch cover:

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

## Closure corrections (R1–R4)

**Base:** `f565c7defaa08563ae10dfbec8d1868b2c3c9e95`. **Final correction commit:** `94a1cb4914db2e45a3fd221230239e85db60625b`.

| Item | Status | Change | Validation |
|------|--------|--------|------------|
| R1 — HTML report classification coherence | Done | `reports/generator.py` now uses the exact same inventory rule as `cli._is_inventory_observation()`: `device_fingerprint` is inventory; `smb_enum` + `INFO` + `NETWORK`/`SERVICE` is inventory; all other Findings are security. `_finding_payload()["kind"]` follows the same rule. `_observed_ips()` keeps its existing discovery meaning (device_fingerprint only) to preserve the HTML structure. CVE scoring, severity, risk score and Finding data were not changed. | `tests/test_reports.py::TestSmbInventoryClassificationR1`: 10 passed. Includes CLI/HTML agreement on 8 representative Findings, HTML section separation for SMB inventory vs SMB security, and JSON `kind`. |
| R2 — Standalone UDP CLI messages | Done | `detect/udp_scan.py`: confirmation prompts in `udp_scan()` and `udp_scan_with_context()` now use `[Analyse UDP]` instead of `[udp_scan]`; the normal no-response display is `Aucune réponse de l'analyse UDP sur {target}.` and does not expose `nmap`; cancellation in `udp_scan_with_context()` is `Analyse UDP annulée.` Genuine `nmap` execution, tool-not-found, timeout, failed-exit and XML diagnostics are unchanged, as are scan behavior, privilege handling and `Finding.evidence.command`. | `tests/test_udp_scan.py::TestUdpScanUserMessages`: 6 passed. Covers both prompts, the French no-response message without `nmap`, and preserved `nmap` not-found, failed-exit and XML parse diagnostics. |
| R3 — SMB detail in findings list | Done | `cli.py::_render_inventory_block()` now uses `_smb_inventory_detail()` for `smb_enum` inventory Findings and keeps `service_version` for other inventory observations. Malformed or missing evidence falls back safely to `service_version` or `—`; `smb_users_enumerated` no longer claims `0 utilisateur(s)` when its evidence is malformed. Finding storage and evidence formats were not changed. | `tests/test_cli.py::TestSmbInventoryDetailR3`: 5 passed. Covers evidence detail in the block and in `findings list`, malformed evidence, service-version fallback, and non-SMB regression. |
| R4 — Password policy presentation | Done | `cli.py`: the password-policy summary moved out of `SMB Inventory` into the `Security Findings` block, rendered once with its `min_len`/`lockout` values, severity and service name. The inventory section now contains only inventory observations. | `tests/test_cli.py::TestUnifiedSmbPresentation`: placement under `Security Findings (3)`, before `Session :`, single occurrence, severity and value preserved. |

## Known limitations and reservations

- The full repository test suite (106 test files) was not run.
- No interactive `netlab` command was run against real targets; rendering was checked through Rich console capture in tests and HTML output in a temporary path.
- The two Rich progress-rendering failures reported by the independent DeepSeek review were reproduced by DeepSeek on base `9cfae14`; they did not fail in this correction environment.
- Worktrees `/tmp/cli-ux-01-impl` (implementation branch) and `/tmp/cli-ux-01-corrections` (correction branch) remain in place.

## Confirmation on integration (pre-integration state)

At the time of this report, `a4-arena` was not modified and `main` was not modified. The implementation branch and the correction branch were pushed for separate close-out and integration.

## Integration into a4-arena (2026-12-24)

| Field | Value |
|---|---|
| Source branch | `cli-ux-01/closure-corrections` @ `638fad11b3fcdaa08572e91d98d618d2689209f8` |
| Sole source | yes — `cli-ux-01/implementation-approved` was not merged separately |
| Integration base | `d9509ab83c22835de479ebefd37c9ebaa9981fd5` (`origin/a4-arena` before this integration) |
| Merge commit | `b30a4d73a461ee0533faa242976a0a698a3b04da` (`--no-ff`) |
| T23-B preservation | `sentinel/alerting.py` and `sentinel/notifications.py` unchanged by the merge; T23-B implementation `08ee34a` remains intact |
| CLI plan documents | `CLI-UX-01-IMPLEMENTATION-PLAN.md` and `CLI-UX-01-PLAN-INTEGRATION-REPORT.md` remain present on `a4-arena` |
| Final a4-arena integration SHA | `49d20c6f36f5140767bba45325738c15344c47fe` (remote `a4-arena` including this closure and the concurrent SXAG lot6/shell-policy merges) |
| Concurrent remote integration | During the final push, `origin/a4-arena` advanced with SXAG lot6 and shell-policy commits (`4d0473da6de38175b0376c9d7ac86ccf2c52260e`, `49d20c6f36f5140767bba45325738c15344c47fe`, and the lot6 merges) authored by the owner. They were preserved, not modified, by this session; this closure commit fast-forwards on top of `49d20c6f36f5140767bba45325738c15344c47fe`. |

### Post-merge validation

- CLI-UX-01 suite (`tests/test_cli.py`, `test_device_fingerprint.py`, `test_scan_confirmations.py`, `test_tcp_scan.py`, `test_smb_enum.py`, `test_reports.py`, `test_udp_scan.py`): `751 passed, 2 failed in 989.65s`.
- The two failures are the known Rich progress-rendering baseline failures `test_pass_one_progress_label_is_operational` and `test_pass_two_progress_label_is_operational`; DeepSeek reproduced both on base `9cfae14`, and they are not caused by this ticket. They were not altered or masked.
- `tests/test_cli_coherence.py`: `59 passed in 484.43s`.
- `tests/test_scan_adapters.py`: `35 passed in 7.57s`.
- `git diff --check`: clean. `python -m compileall -q sentinel detect recon reports`: exit 0.

### Final status

**INTEGRATED — PASS WITH RECORDED ENVIRONMENT RESERVATION** (2026-12-24).

The four closure corrections R1–R4 remain corrected and are not reopened. The full 106-file suite was not run; no real network scan and no Windows lab validation were performed.

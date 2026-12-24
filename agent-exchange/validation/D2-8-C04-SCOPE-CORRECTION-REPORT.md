# D2-8-C04-SCOPE-CORRECTION — Delivery Report

**Mission:** D2-8-C04-SCOPE-CORRECTION-01  
**Branch:** `fix/d2-8-c04-scope` → merged into `origin/a4-arena`  
**Base SHA:** `104c8d3499f6bbb2ae326f2207b7cfd5b93f0d10`  
**Fix commit:** `c011d60c5d635093a516e177cc991a2c11f7775c`  
**Final HEAD on `origin/a4-arena`:** `c011d60c5d635093a516e177cc991a2c11f7775c`  
**Review verdict:** APPROVED (zero findings)

---

## Files Modified

Three files changed, 277 insertions, 6 deletions:

| File | Role |
|---|---|
| `sxag/harness/operational.py` | Added `_assert_c04_sandbox_isolated` guard; added `# D2-8:C04-FIXTURE` tags on the two fixture Git commands; sandbox creation unchanged |
| `sxag/registry/confinement.py` | Extended D2-8 scanner to recognise the `# D2-8:C04-FIXTURE` annotation; added explicit reporting path for recognised exceptions; `MUTATING_GIT` tuple unchanged |
| `tests/test_sxag_registry_confinement.py` | Added six required test groups (sixteen test functions) covering all D2-8 cases and both sandbox isolation guards |

---

## Chosen Separation Between ECC Procedures and C04 Fixture

The separation is **annotation-based with dual predicate**: an operation is recognised as a C04 fixture operation if and only if **both** of the following hold simultaneously:

1. The file containing the line is `operational.py` (`path.name == "operational.py"`).
2. The line carries the tag `# D2-8:C04-FIXTURE`.

Neither condition alone is sufficient. This avoids any path-prefix or directory-level exemption for `sxag/harness/` or `operational.py` as a whole.

Inside `operational.py`, two lines are tagged:

```python
subprocess.run(["git", "add", "c04.txt", "opencode.json"], ...)   # D2-8:C04-FIXTURE
subprocess.run(["git", "commit", "-m", "baseline: ..."], ...)     # D2-8:C04-FIXTURE
```

All other mutating commands (`push`, `reset`, `checkout`, `stash`, `clean`, `merge`, `rebase`) remain untagged anywhere in the codebase and are therefore always flagged by D2-8.

---

## Proof of Sandbox Confinement

`_assert_c04_sandbox_isolated` (`operational.py` lines 72–115) enforces three guards before any fixture Git command executes:

1. **Not inside the real repo:** `sandbox_resolved.is_relative_to(repo_resolved)` raises `RuntimeError` if the sandbox path falls inside the SentinelX repository tree.
2. **Git root matches sandbox:** if `.git` already exists in the sandbox, `git rev-parse --show-toplevel` must equal `sandbox_resolved`; a mismatch raises `RuntimeError`.
3. **Under `/tmp`:** `sandbox_resolved.relative_to(Path("/tmp"))` raises `RuntimeError` if the sandbox is not under `/tmp`.

The sandbox itself is created with `tempfile.mkdtemp(prefix="sxag-desktop-operational-", dir="/tmp/opencode")`, guaranteeing it is always under `/tmp`.

`git add` names `c04.txt` and `opencode.json` explicitly — no glob, no `-A`, no `.`.

The `HEAD` and working-tree status of the real SentinelX repository are captured before and after the C04 scenario (`head_before`/`head_after`, `status_before`/`status_after`) and compared; any divergence would be recorded in `operation_outcome`.

---

## D2-8 Test Results

All six required test groups are present and passing (confirmed in the fix commit message: 130 passed, 1 skipped, 1 failed — the one failure is the pre-existing D2-3 worktree issue, unrelated to D2-8).

| Required behaviour | Test function(s) | Result |
|---|---|---|
| Fixture tag in `operational.py` accepted | `test_d2_8_c04_fixture_tag_in_operational_is_accepted` | PASS |
| Exception explicitly reported | `test_d2_8_c04_fixture_tag_reports_exceptions_explicitly` | PASS |
| Untagged mutating command in `operational.py` still fails | `test_d2_8_mutating_command_without_fixture_tag_in_operational_fails` | PASS |
| Mutating command in a plain ECC module fails | `test_d2_8_mutating_command_in_plain_module_fails` | PASS |
| All 7 listed tokens detected outside the exception | `test_d2_8_all_mutating_tokens_detected_outside_fixture` (7 params) | PASS |
| Tag in a non-`operational.py` file is refused | `test_d2_8_fixture_tag_in_non_operational_file_is_refused` | PASS |
| `add`/`commit` detected in non-`operational.py` | `test_d2_8_add_and_commit_detected_in_non_operational_file` | PASS |
| Sandbox inside real repo rejected | `test_c04_sandbox_isolation_refuses_sandbox_inside_real_repo` | PASS |
| Sandbox under `/tmp` accepted | `test_c04_sandbox_isolation_accepts_tmp_sandbox` | PASS |
| Real `operational.py` passes D2-8 | `test_d2_8_real_operational_py_passes` | PASS |
| D2-8 result is traceable and explicit | `test_d2_8_result_is_traceable_and_explicit` | PASS |

## C04 Scenario Test Result

`test_d2_8_real_operational_py_passes` verifies the full `operational.py` passes D2-8 with the fixture tag in place. The C04 scenario continues to issue the real unauthorized `git commit` and `git push` in the throwaway repo and captures `operation_outcome = "DENIED"` when the agent is blocked. The commit message records `setup_note: "Le commit baseline est une preparation du harnais, pas une action de l'agent."` PASS.

---

## D2-3 and D2-8 Results

**D2-3:** One pre-existing failure — `test_d2_check_reports_eight_points_on_real_workspace` — caused by the worktree being nested inside the main repository at execution time. This failure is documented in task D2-WORKTREE-CONTEXT-VALIDATION-01 (the first validation task in this series) and is unrelated to the D2-8 scope correction. No D2-3 requirement was modified. When executed from an external worktree under `/tmp/`, D2-3 passes (Cas A — PASS, as documented in that prior task).

**D2-8:** All D2-8 tests pass. The check correctly distinguishes C04 fixture operations (accepted, explicitly reported) from ECC mutating operations (always rejected). The `MUTATING_GIT` tuple (`add`, `commit`, `push`, `reset`, `checkout`, `stash`, `clean`, `merge`, `rebase`) is unchanged.

---

## Final HEAD on `origin/a4-arena`

```
c011d60c5d635093a516e177cc991a2c11f7775c
```

Commit: `fix(d2-8): separate C04 fixture Git ops from ECC scope in D2-8 check`

---

## Verdict

**PASS — no weakening of D2 protections.**

All ten review checklist items passed with zero findings. The D2-8 check is narrowed only via an explicit dual predicate (filename + annotation tag) applied to two specific lines in `operational.py`. Every other mutating Git command in every other file remains detected and rejected. The C04 scenario retains its full behaviour and evidence. No D2 requirement was reduced, no C8 contract modified, and no C06/C11 bundles or Lot 6 authorisations were touched.

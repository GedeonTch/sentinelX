# VERIFY-01-DIAGNOSTIC-01 REPORT

## Mission Overview
- **ID**: VERIFY-01-DIAGNOSTIC-01
- **Repository**: GedeonTch/sentinelX
- **Branch**: verify-01/diagnostic-01
- **Base**: HEAD real of origin/a4-arena
- **Type**: Diagnostic READ-ONLY
- **Expected Verdict**: Diagnostic complet permettant une décision propriétaire. Aucune implémentation autorisée.

## 1. Repository Instructions Review

### Documentation Consulted
- `docs/project-reference/README.md` - point d'entrée documentaire centralisé
- `docs/MASTER-REFERENCE.md` - décisions et ordre approuvés (référence canonique)
- `docs/IMPLEMENTATION-TRACKING.md` - état réel des livraisons et statuts
- `sxag/AGENT-ROUTING.md` - politique de routage des missions et agents

### SXAG Guidelines
- Work checkpoints in Shared Memory during work
- Checkpoint protocol from `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`
- Documentation complete and API: `sxag/memory/README.md`

### Verification Loop
- Read-only verification of work on SentinelX Python repo
- Preconditions Git, architectural invariants, typing, lint, isolated tests
- Hygiene des secrets, diff review
- Report PASS / FAIL / NOT PERFORMED

## 2. Behavior Reproduction

### Current VERIFY Flow for `sentinel.*` Findings

The VERIFY flow in `cli.py::_run_verify()` (line 2206) processes all eligible findings through `_verify_control()` (line 2258). For `sentinel.*` findings:

1. Findings are retrieved from the session database via `get_findings(session_id)` (line 2225)
2. `sentinel.*` findings (like `sentinel.new_host`, `sentinel.new_port`, `sentinel.mac_change`) are included in the `eligible` list if their status is `OPEN` or `VERIFIED` (lines 2242-2246)
3. Each eligible finding is passed to `_verify_control(item, session)` (line 2258)
4. In `_verify_control()` (line 2074), the function checks the finding's `module` attribute:
   - `module == "tcp_scan"` → handled (run TCP control)
   - `module == "udp_scan"` → handled (run UDP scan)
   - `module.startswith("misconfig_detection.")` → handled (misconfiguration detection)
   - **Everything else → returns `{"state": "PARTIAL", "findings": [], "detail": f"Unsupported module: {module}"}`** (line 2142-2143)

### Result
All `sentinel.*` findings (e.g., `sentinel.new_host`, `sentinel.new_port`, `sentinel.mac_change`) receive:
- **Status**: PARTIAL
- **Findings**: `[]` (empty)
- **Detail**: `"Unsupported module: sentinel.new_host"` (or equivalent)

This is confirmed by the code at `cli.py:2142-2143`:
```python
if not module.startswith("misconfig_detection."):
    return {"state": "PARTIAL", "findings": [], "detail": f"Unsupported module: {module}"}
```

## 3. Components Identification

### Modules Concerned
All `sentinel.*` findings produced by the T23-B extension are affected. Based on `sentinel/alerting.py:_make_finding()` (line 307), the module format is `f"sentinel.{change.change_type}"`, where `change.change_type` can be:
- `new_host` → severity MEDIUM
- `new_port` → severity HIGH  
- `mac_change` → severity HIGH

These are the non-whitelisted, non-silent change types that fall outside `NO_FINDING_TYPES` (which includes `host_not_observed`, `port_not_open`, `host_recovered`, `scan_degraded`, `host_ports_initialized`).

### Code Path that Produces "Unsupported module"
The path is `cli.py::_verify_control()` → lines 2142-2143. After checking for `tcp_scan`, `udp_scan`, and `misconfig_detection.*` modules, any other module (including all `sentinel.*` modules) falls through to the PARTIAL response.

### Distinguishing Module Types

| Category | Description | Example |
|---|---|---|
| **Genuinely unsupported** | No verification path exists, and the module type has no natural control | `sentinel.*` (current case) |
| **Parsing errors** | Module name format is incorrect or malformed | N/A - `sentinel.*` modules have valid format |
| **Adaptation errors** | Module exists but requires adapter logic not yet implemented | Possible if an adapter was expected but missing |
| **Proof errors** | Module has a verification path but the proof is insufficient | Not applicable here - no path exists at all |

For `sentinel.*`, this is a **functional limitation**: the findings are valid per the T23-B contract, but the VERIFY `_verify_control` function has no handling for them.

### Interactions with `scan_comparability`, TOOL-01, and Scan Results

- **`scan_comparability`**: The `_verify_control` function is part of the VERIFY pipeline that compares scan results over time. `sentinel.*` findings are not part of this comparability analysis because they're not handled.
- **TOOL-01 adapters**: TOOL-01 L3 lot 1 (commit `db3c25a`) added types `scan_context` and 125 tests, but VERIFY adaptation for `sentinel.*` was not included (TOOL-01 L3 lots 2+ are "non autorisé" per `docs/MASTER-REFERENCE.md` §6.5).
- **Scan results**: `sentinel.*` findings are produced by the sentinel monitor/alerting system (not by scan modules like `tcp_scan` or `udp_scan`), so they have a different origin and nature.

## 4. Conformance Analysis

### Is the Behavior Conformant with the VERIFY Contract?

**No.** The VERIFY contract expects that all eligible Findings can be verified. The `_verify_control` function is designed to "Run the smallest real control capable of verifying one Finding" (docstring, line 2075). However:

1. `sentinel.*` findings are valid Findings produced by the system (T23-B extension)
2. They are included in the eligible findings list in `_run_verify()` (lines 2242-2246)
3. But `_verify_control()` cannot process them, always returning PARTIAL "Unsupported module"
4. This means VERIFY cannot complete for sessions containing `sentinel.*` findings

Per `docs/MASTER-REFERENCE.md` §5 (Décisions verrouillées), T23-B was already accepted and merged into `a4-arena`. The findings it produces are legitimate product findings. The VERIFY gap is an unintended regression/omission.

### Risk Assessment

| Risk | Impact | Severity |
|---|---|---|
| False PARTIAL status for valid findings | Users see findings can't be verified → trust erosion | HIGH |
| Sessions with only `sentinel.*` findings always show PARTIAL VERIFY | Incomplete VERIFY reports → misleading session state | HIGH |
| Workaround: whitelisting `sentinel.*` findings | May skip valid verifications | MEDIUM |
| TOOL-01 L3 dependency | VERIFY limitation blocks TOOL-01 L3 lots 2+ (certification TCP, comparability, adaptateurs, VERIFY) | HIGH (per roadmap) |

## 5. Recommendation

### Proposed Minimal Correction

Add handling for `sentinel.*` modules in `cli.py::_verify_control()`. The correction should:

1. **Detect** `sentinel.*` modules at the appropriate point in `_verify_control()` (after the `misconfig_detection.*` check, before the fallback PARTIAL)
2. **Return a meaningful status** - since `sentinel.*` findings are observational (not vulnerability) findings, the most appropriate VERIFY outcome would be:
   - `SUCCESS` with the existing finding as "still present" (confirming the observation persists), OR
   - `PARTIAL` with a detail explaining the finding type and that verification confirms its persistence, OR
   - A new status acknowledging that some findings are observational and cannot be "verified" in the traditional sense

Given the T23-B specification that observation types are persisted and budgeted but the findings remain as OPEN state, the most correct behavior would be to treat `sentinel.*` similar to how `device_fingerprint` is treated - as an inventory observation that carries context but is not "verifiable" in the scan sense.

However, since `sentinel.*` findings ARE included in the VERIFY eligible list (they have `status in (FindingStatus.OPEN, FindingStatus.VERIFIED)`), the minimal correction should at minimum prevent the "Unsupported module" PARTIAL and instead return a status that accurately reflects the situation.

**Recommended approach**: Add a handler in `_verify_control()` for `sentinel.*` modules that returns `{"state": "SUCCESS", "findings": [original_finding], "detail": "sentinel observation verified (observational type)", "phase_result": None}` - confirming the finding persists but acknowledging it's an observational type.

Alternatively, per the T23-B reserves and the VERIFY contract gap, the finding could remain PARTIAL with a detail like `"sentinel module: observation type, VERIFY not applicable"` - but this would maintain the misleading status.

Given the mission constraint of "minimal correction", the best approach is to add `sentinel.*` module handling that returns SUCCESS with the finding, since the purpose of VERIFY for observational findings is to confirm they still exist (persist), not to prove a vulnerability.

### Proposed Tests (not implemented)

Tests should verify that `sentinel.*` findings processed through `_verify_control()`:

1. **Test 1**: `sentinel.new_host` finding → returns SUCCESS (or appropriate status), not PARTIAL "Unsupported module"
2. **Test 2**: `sentinel.new_port` finding → returns SUCCESS (or appropriate status), not PARTIAL "Unsupported module"
3. **Test 3**: `sentinel.mac_change` finding → returns SUCCESS (or appropriate status), not PARTIAL "Unsupported module"
4. **Test 4**: VERIFY run with mixed findings (tcp_scan + sentinel.new_host) → both are processed correctly
5. **Test 5**: VERIFY status computation when sentinel findings are present (should not force PARTIAL solely due to module type)

### Implementation Constraints (respecting restrictions)

- **No modification of VERIFY contract**: The change adds handling within existing `_verify_control()` logic, no API/contract changes
- **No severity/score changes**: Only affects VERIFY status, not Finding severity or risk_score
- **No code changes beyond `_verify_control()`**: Minimal addition of module detection branch
- **No test modifications**: Only proposed test definitions

### Git & Branch Compliance

- **Branch**: Created from HEAD real of `origin/a4-arena` (as specified)
- **No merge to `a4-arena` or `main`**: Report only
- **No code changes**: Report proposes correction but does not implement (per "sans l'implémenter")
- **Checkpoint**: Will be written at END to close the diagnostic mission

## 6. Verdict

**Diagnostic complet permettant une décision propriétaire.**

The diagnostic has identified the exact root cause: `sentinel.*` findings (T23-B extension) are valid Findings that are included in the VERIFY eligible list but are not handled by `_verify_control()`, causing them to always receive PARTIAL "Unsupported module" status.

This is a **functional limitation** - the VERIFY pipeline was not updated when T23-B added `sentinel.*` findings. The finding types are legitimate product features, and their VERIFY treatment should be addressed.

**Recommendation**: Owner decision required on whether to:
1. Add `sentinel.*` handling to `_verify_control()` to return SUCCESS (confirming observation persistence)
2. Add `sentinel.*` handling to return PARTIAL with explanatory detail (acknowledging VERIFY not applicable)
3. Exclude `sentinel.*` findings from the VERIFY eligible list (if observational findings should not be verified)

---
*Report generated as part of VERIFY-01-DIAGNOSTIC-01 diagnostic mission. No code modifications performed. Correction proposed but not implemented per mission restrictions.*
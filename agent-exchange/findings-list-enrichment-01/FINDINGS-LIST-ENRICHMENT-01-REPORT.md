# FINDINGS-LIST-ENRICHMENT-01 — Implementation Report

**Ticket:** FINDINGS-LIST-ENRICHMENT-01
**Governance:** SXAG
**Branch:** findings-list-enrichment-01/impl
**Issue:** https://github.com/GedeonTch/sentinelX/issues/5
**Model:** NOT ESTABLISHED

---

## Starting SHA

8d08f5886b23171e66f21421fb799dae9ff23242 (HEAD of origin/a4-arena at branch creation)

## Final Commit SHA

e15a00817a6de329f3aca0a12b92282b24b6267b

---

## Files Modified

- cli.py: +15 / -9 — three render functions enriched
- tests/test_cli.py: +257 / -6 — 23 new tests, 6 existing tests fixed

---

## Description of Changes

### cli.py

_render_findings_table(): Added Version (no_wrap), CVE(s) (no_wrap), CVSS max columns
after Service, before Status. Cells: service_version or em-dash, cve_refs joined or
em-dash, cvss_score formatted or em-dash. Score column already present, not duplicated.

_render_security_block(): Same three columns added after Service, before Status.

_render_finding_detail(): Added CVSS max line after CVEs. Updated footer to distinguish
CVSS max (external reference) from Score (SentinelX risk score from risk_scorer).

_render_inventory_block(): unchanged.

### tests/test_cli.py

New class TestFindingsListEnrichment (23 tests):
- Column headers present in both tables
- service_version present and empty
- Single CVE, multiple CVEs, empty list
- cvss_score as float, None, 0.0
- risk_score as float, None, 0.0
- findings show detail: CVSS max and Score as distinct labeled lines
- _render_inventory_block has no CVE/CVSS/Score column headers
- Width readability: Version and CVE(s) headers visible at 80 and 120 columns

Fixed 6 existing tests: added env COLUMNS=160 to runner.invoke calls and widened
direct Console captures from 80 to 160 columns. Root cause: 11-column table at
80 columns collapsed the ID cell to 4 chars, breaking prefix lookups.

---

## Test Results

131 passed in 265.04s — 0 failed
23 new enrichment tests: all passed
108 pre-existing tests: all passed (zero regressions)

---

## git diff --check

Exit code 0 — no whitespace errors

---

## SXAG Checkpoints

sxag/memory/checkpoint.py not found in this workspace (not on branch).
Checkpoints could not be written via the SXAG API.

Manual log:
START  - Branch created from 8d08f58
STEP 1 - cli.py enriched
STEP 2 - tests/test_cli.py enriched (23 new tests)
STEP 3 - Full suite run: 131 passed, 0 failed
RISK   - git diff --check passed before commit
END    - Commit e15a008 created and pushed

---

## Business Rules Verification

Read fields directly from Finding — no CVE lookup: OK
No network call or NVD API call at display time: OK
risk_score never calculated in cli.py: OK
CVSS max and Score labeled distinctly: OK
_render_inventory_block unchanged: OK
No modification to Finding, SQLite schema, or CVE knowledge base: OK
No print() in modules: OK
No import sqlite3 outside core/database.py: OK
Multiple CVEs all visible (joined with comma-space): OK
Absent values render as em-dash: OK

---

## Scope Compliance

Branch findings-list-enrichment-01/impl only — no merge to a4-arena or main.
Files modified: cli.py, tests/test_cli.py (plus this report).
No changes to core/finding.py, core/database.py, core/risk_scorer.py, or any KB file.

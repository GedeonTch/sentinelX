# SentinelX — Kiro Steering Document v1.1

> **Statut de ce document :** référence d'architecture stable (vision, pipeline, règles de couche, Finding, scoring).
> **Autorité produit :** `docs/MASTER-REFERENCE.md` (décisions et état des tickets). En cas de conflit, MASTER-REFERENCE a priorité.


> **Point d'entrée documentaire** : lire d'abord `docs/project-reference/README.md`, puis `docs/MASTER-REFERENCE.md` et `docs/IMPLEMENTATION-TRACKING.md`.

> **Rule #0 for Kiro and Cursor**: Do not try to impress the project owner.
> Build exactly what is specified, in a testable, understandable and verifiable way.
> If an implementation requires changing the architecture, data model, pipeline,
> scope, or any mandatory rule — STOP and request explicit approval before proceeding.

---

## A. Vision SentinelX

SentinelX is an open-source educational cybersecurity platform built in Python. It teaches offensive and defensive network security techniques through a real tool running on a controlled lab environment.

**Core principle**: understanding how an attack works is the prerequisite for knowing how to defend against it. Every offensive feature is paired with its defensive counterpart — attack command, detection technique, remediation method.

**LEGAL NOTICE**: SentinelX is designed exclusively for networks and systems you own or have explicit written authorization to test. Any other use is illegal.

### The Four Products

| Product | Version | Keyword | CLI Command | Status |
|---|---|---|---|---|
| NetLab | V1 | Audit | `netlab scan` / `netlab sentinel` | In development |
| Insight | V2 | Understand | `insight scan` / `insight learn` | Planned after V1 |
| Nexus | V3 | Centralize | `nexus gui` / `nexus api start` | Planned after V2 |
| Enterprise | V4 | Distribute | Agent Windows / Agent Linux / Probe | Future vision |

V4 Enterprise = central Manager + lightweight agents on each machine + network probes. Distributed SOC architecture. **Not part of current development.**

---

## B. Non-Negotiable Project Principles

These principles are above all implementation details. If any decision conflicts with them, implementation must change — not the principles.

1. **NetLab V1 is deterministic.** No AI decides that a vulnerability exists.
2. **A Finding must be justifiable by evidence.** No finding without proof.
3. **AI explains — it never detects or scores.** Detection is rules-based. AI comes after.
4. **A feature is not done until the developer understands it.** Code + tests + README read + can explain.
5. **Kiro never expands scope without explicit approval.** Ask before changing architecture.
6. **Security over convenience.** Never skip a confirmation prompt for speed.
7. **Implementation details may evolve** if they preserve architectural principles and are explicitly approved.

---

## C. The Central Pipeline

```text
DISCOVER → DETECT → ASSESS → EXPLAIN → LEARN → REMEDIATE → VERIFY
```

| Step | Role | Main V1 Modules |
|---|---|---|
| DISCOVER | Identify assets and exposed services | `device_fingerprint` (pipeline) ; `dns_enum`, `passive_recon` (standalone, not called by `scan`) |
| DETECT | Find weaknesses and misconfigurations | `tcp_scan`, `udp_scan`, `smb_enum`, `misconfig_detection`, `default_creds` |
| ASSESS | Calculate risk score for each Finding | `risk_scorer` (documented CVSS-based formula) |
| EXPLAIN | Produce 3-angle explanation | Local knowledge base (AI in V2 only) |
| LEARN | Train the user interactively | AI-guided Learning Zone — V2 only |
| REMEDIATE | Apply corrections | Manual (V1) / Auto-fix bash scripts (V2+) |
| VERIFY | Rescan and confirm the fix | `netlab rescan --session <id>` |

---

## D. V1 Scope — Explicit Boundaries

### What V1 IS

- CLI audit tool, cross-platform Windows + Linux
- Network discovery + port scanning + service detection
- CVE lookup from local knowledge base
- Risk scoring with documented formula
- Basic Sentinel: baseline learning + simple network change detection (new port, ARP change)
- HTML / JSON report generation (PDF explicitly out of scope V1 — browser print to PDF)
- Lab cleanup (artifact detection + restore)
- `netlab doctor` environment verification
- Contextual suggestions for standalone capabilities (smb_enum, default_creds, dns_enum, passive_recon) — never automatic execution

> **V1 Sentinel clarification**: Sentinel Core = baseline + detection of simple network changes (new port, MAC change, new host). NOT behavioral analysis. NOT EDR. NOT CrowdStrike. Simple, deterministic, rule-based only.

> **V1 Standalone modules**: `dns_enum`, `passive_recon`, `smb_enum`, `default_creds` are NOT called automatically by `netlab scan`. They are available as explicit commands and may be suggested contextually based on scan results. The user always makes the final decision.

### What V1 is NOT — Explicitly Out of Scope

- No AI imports (`openai`, `groq`, `anthropic`, `google.generativeai`) — V2
- No REST API — V2
- No auto-fix / port closing — V2 (requires bash integration)
- No GUI — V3
- No user accounts — V3
- No distributed agents — V4 Enterprise
- No SIEM, no EDR, no machine learning, no cloud
- No PDF export — V2 (weasyprint/reportlab dependency; use HTML + browser print)

> **Rule**: No new feature can be added while the current ticket is not finished, tested, README read, and understood by the developer.

---

## E. Tech Stack

- **Language**: Python 3.11+, cross-platform Windows + Linux
- **Low-level Linux tasks**: Bash scripts in `scripts/` only — called via subprocess
- **CLI**: Typer — never argparse, never click
- **Terminal display**: Rich — never `print()` directly in a module
- **Persistence**: SQLite via stdlib `sqlite3` — `~/.netlab/sessions/<session_id>.db`
- **External tools**: nmap, enum4linux — checked by `netlab doctor` at startup
- **Code language**: English (all code, variables, functions, comments, commits)
- **Pedagogical READMEs**: French (for the developer's learning)

---

## F. Absolute Architectural Rules

> ⛔ These rules cannot be bypassed.
> If a ticket seems to violate them, Kiro must STOP and request approval.

### Layer Separation

| Layer | What it does | What it NEVER does |
|---|---|---|
| Modules (scanners) | Produce Finding objects | Touch SQLite, calculate score, `print()` |
| `core/risk_scorer` | Calculate `risk_score` | Scan, write to DB, display |
| `core/database` | Read / write SQLite | Business logic, calculation, display |
| `cli.py` | Format user input/output | Contain any business logic |
| `reports/` | Generate PDF / HTML / JSON | Scan, calculate, modify the database |
| `scripts/*.sh` | Low-level Linux tasks only | Business logic, data manipulation |

### Mandatory Code Rules

- NEVER `print()` in a module — use Rich via `core/logger.py`
- NEVER `import sqlite3` outside `core/database.py`
- NEVER calculate `risk_score` outside `core/risk_scorer.py`
- NEVER run an active network action without explicit `(y/n)` confirmation
- NEVER delete a file in `restore.py` without verifying `session_id` ownership
- ALWAYS type Python functions — parameters and return value
- ALWAYS return `List[Finding]` or `Finding` from scan functions
- ALWAYS produce a pedagogical `README.md` with every module

---

## G. The Finding Model (Central Contract)

Every scan module MUST return `Finding` objects. This is the only format accepted by Core. No exceptions.

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional
import uuid, datetime


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Category(str, Enum):
    CONFIG = "config"
    SERVICE = "service"
    NETWORK = "network"
    CREDENTIAL = "credential"
    TRACE = "trace"


class Confidence(float, Enum):
    """Hérite de float — reste directement utilisable comme facteur
    dans risk_scorer.py (Confidence.CONFIRMED * base_severity marche
    tel quel), tout en empêchant une valeur invalide comme 0.9."""
    CONFIRMED = 1.00
    PROBABLE = 0.85
    POSSIBLE = 0.60


class Exposure(str, Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"


class FindingStatus(str, Enum):
    OPEN = "open"
    VERIFIED = "verified"
    REMEDIATED = "remediated"
    ACCEPTED = "accepted"


@dataclass
class Evidence:
    raw: str = ""              # sortie brute de la commande — jamais interprétée ici
    command: str = ""          # commande exécutée pour l'obtenir


@dataclass
class Explanation:
    what: str = ""
    attack: str = ""
    defense: str = ""


@dataclass
class Finding:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    module: str = ""           # e.g. "smb_enum", "tcp_scan", "default_creds"
    created_at: str = field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
    )
    target_ip: str = ""
    target_port: Optional[int] = None
    target_service: str = ""
    service_version: str = ""
    category: Category = Category.CONFIG
    severity: Severity = Severity.INFO
    confidence: Confidence = Confidence.PROBABLE
    exposure: Exposure = Exposure.INTERNAL
    evidence: Evidence = field(default_factory=Evidence)
    explanation: Optional[Explanation] = None   # None = pas encore documenté (voir base de connaissances)
    cve_refs: List[str] = field(default_factory=list)
    cvss_score: Optional[float] = None
    risk_score: Optional[float] = None  # set by risk_scorer only — never manually
    status: FindingStatus = FindingStatus.OPEN
    remediation_cmd: str = ""   # V2: bash command for auto-fix
```

### Evidence → Confidence → Finding Chain

```text
Discovery
    ↓
Identification (banner, version, behavior)
    ↓
Evidence (raw proof stored in evidence field)
    ↓
Vulnerability matching (CVE lookup from local DB)
    ↓
Confidence assignment (1.0 / 0.85 / 0.60)
    ↓
Finding created
```

> **Critical rule**: `banner says Apache 2.4.x` ≠ `Apache vulnerability confirmed`
> A Finding requires evidence. A CVE ref requires version confirmation.
> No vulnerability claim without sufficient evidence.

### Confidence Rules

| Value | When to use | Example |
|---|---|---|
| 1.0 Confirmed | Direct observation, tangible proof | Open port confirmed, TCP handshake |
| 0.85 Probable | Strong deduction, banner grabbing | Version inferred from HTTP/SSH banner |
| 0.60 Possible | Estimation, behavioral fingerprint | OS estimated by TTL and TCP behavior |

If `confidence < 0.7` → Finding displayed in grey and marked "unconfirmed". Its Finding-level `risk_score` remains determined by the documented model; V1 has no Global Risk Score from which to exclude it.

---

## H. V1 Finding Risk and Network Summary — Never a Black Box

### Finding-level risk

The `risk_score` belongs to one Finding and remains deterministic:

```text
risk_score = min(100, base_severity × confidence_factor × exposure_factor)
```

V1 configuration:

```text
Critical = 90    High = 70    Medium = 45    Low = 20    Info = 5
Confirmed = 1.00    Probable = 0.85    Possible = 0.60
External = 1.15    Internal = 1.00
```

- `risk_score` represents the current risk of **this Finding according to SentinelX policy**.
- It is not a probability, a universal risk measure, or a universal CVSS score.
- CVSS/Severity and SentinelX `risk_score` remain distinct concepts.
- `base_severity` uses the configured SentinelX severity values above. CVSS remains separate metadata/concept and does not become a universal score or replace the SentinelX policy values.
- Coefficients are stored in `config.yaml`, tested on at least 5 real cases, and the formula appears in every generated report.

### No Global Risk Score in V1

V1 does **not** define a single `Global Risk Score`, `Network Risk Score`, or `Overall Network Health` value intended to represent the complete posture of a network. Do not replace the maximum with an average or another arbitrary composite formula.

The maximum may be shown only as: **Worst Current Threat**.

> **Worst Current Threat** is the highest current `risk_score` among currently observed OPEN Findings. It answers: “What is the worst problem currently observed?” It is not a complete network posture score.

### V1 network summary

A session summary may expose these concepts separately:

```text
Worst Current Threat
Highest Severity
Targets with open findings
Assessment Completeness
Discovery / Assessment State
Priority Target
Main Open Problems
```

- **Highest Severity** is the maximum severity among OPEN Findings and remains visible separately from the numeric score. Example: `Highest Severity: Critical (potential)` and `Worst Current Threat: 54`.
- **Targets with open findings** is the number of distinct observed IPs in the session with at least one OPEN Finding, for example `3 / 4`. Do not call them infected machines or affected assets; an OPEN Finding is an observed problem/exposure, not proof of compromise.
- **Assessment Completeness** describes observed targets actually assessed, for example `20 targets observed`, `19 assessed`, `Assessment Completeness: 95%`. Do not automatically call this Network Coverage: SentinelX may not know every host actually present.
- **Discovery / Assessment State** must remain explicit: `OK`, `PARTIAL`, `DEGRADED`, `NO_HOSTS_OBSERVED`, or `UNKNOWN`. `0 findings` never means clean, and `DISCOVER = EMPTY` never means `risk = 0` or network clean. `NOT_OBSERVED ≠ ABSENT`.
- **Priority Target** is the currently observed target carrying the OPEN Finding with the highest current `risk_score`. It may include the Finding reason, but must not be described as compromised solely on this basis.
- **Main Open Problems** may list OPEN Findings for prioritization and allow detail by target. This is informative and is not a new risk aggregation formula.

### Finding identity, duplication, and accumulation

Do not invent a universal deduplication key. `Finding` has no `instance_id`, no uniform root-cause ID, `target_service` has module-dependent semantics, and VERIFY fingerprinting is session-scoped. Therefore, same service does not imply same problem; multiple evidence items do not imply multiple risks; and multiple instances do not imply multiple causes. A reliable “same vulnerability on N targets” blast-radius indicator is out of scope until robust vulnerability identity exists.

The number of Findings on a target must never multiply risk. It may be displayed as **Open observations**, but not as the number of distinct vulnerabilities without reliable identity. Duplicating one observation must not artificially increase risk.

### VERIFY and lifecycle

`OPEN → VERIFIED` means the problem is currently fixed. The Finding keeps its history and metadata: `severity`, `cvss`, `cve_refs`, `evidence`, `explanation`, `remediation`, and identity metadata. VERIFIED Findings are excluded from current risk. `VERIFIED → OPEN` restores the current risk calculated by the Finding-level model.

`PARTIAL` and `FAILED` are VERIFY result states, not persisted `FindingStatus` values, and must never be treated as “fixed”.

### Scoring and aggregation invariants

The future scoring and summary implementation must be:

```text
- deterministic / idempotent
- adding a real problem never decreases risk
- decreasing confidence cannot increase risk
- removing a false positive cannot increase risk
- duplicating one observation does not multiply risk artificially
- adding a clean target does not artificially decrease Worst Current Threat
- OPEN → VERIFIED decreases current risk
- VERIFIED → OPEN restores current risk
- insufficient assessment is never presented as clean
- NOT_OBSERVED ≠ ABSENT
```

### V1+ / V2 scope

The following are explicitly out of V1 scope: persistent asset identity for classic scans; stable Finding identity across sessions; inter-session trends; recurrence; freshness / `last_seen` / `last_scanned`; reliable vulnerability blast radius; Asset Criticality; threat intelligence / EPSS / KEV; temporal scoring; a single composite posture + coverage formula; and a proprietary complex model such as Tenable/Qualys.

### T05 gate

**T05 is suspended until this contract is implemented.** T05 must address current Finding risk and VERIFY transitions; it must not recreate a Global Risk Score for the network.

---

## I. SQLite Schema

One file per session: `~/.netlab/sessions/<session_id>.db`
Only `core/database.py` is authorized to import `sqlite3`.

| Table | Key Fields | Role |
|---|---|---|
| `assets` | id, ip, mac, hostname, os, first_seen, active | Network device inventory |
| `sessions` | id, start_time, end_time, target, profile, status, notes | One session = one full audit |
| `findings` | id, session_id, asset_id, module, category, severity, cvss, confidence, exposure, score, status, evidence, explanation, remediation_cmd, cve_refs | Core of the system |
| `baseline` | id, asset_id, target_network, ports, services, mac, gateway, dns, last_scan | Sentinel normal state — target_network guarantees no cross-contamination between networks |
| `events` | id, timestamp, type, asset_id, details, resolved | Sentinel detected events |

---

## J. Lab Cleanup — `restore.py` Functional Definition

```text
Name        : Lab State Cleanup
File        : cleanup/restore.py

Input       : session_id (current session only)

Step 1 — Detect
    Find all artifacts created or modified by NetLab
    during the current session (from artifact_detector)

Step 2 — Validate ownership
    Every artifact must belong to session_id
    Any artifact outside session scope → skip, log warning

Step 3 — Preview
    Display complete list of artifacts to be removed
    User must type "yes" in full to confirm

Step 4 — Action
    Remove / revert only NetLab-owned artifacts

Step 5 — Verify
    Confirm artifact no longer exists

Constraints:
    NEVER revert a security fix applied by the user
    NEVER touch files outside ~/.netlab/ and /tmp/netlab-<session_id>/
    Unit tests MANDATORY before integration
    Uses "yes" typed in full — never just "y"
```

---

## K. Sentinel Baseline Whitelist

```yaml
# ~/.netlab/baseline_whitelist.yaml
allowed_new_macs: []
allowed_port_changes:
  - host: 192.168.1.10
    ports: [8080]
allowed_new_hosts: []
sentinel_max_alerts_per_hour: 3   # beyond this → silent mode
```

---

## L. CLI Commands — V1 NetLab

```bash
netlab doctor
netlab scan --target 192.168.1.0/24 --profile normal
netlab scan --target 192.168.1.45 --profile stealth
netlab scan --target 192.168.1.45 --profile aggressive
netlab findings list --session S001
netlab findings show 1
netlab findings explain 1
netlab findings rescan --session S001
netlab sentinel start --target 192.168.1.0/24
netlab sentinel status [--network <network_id>]
netlab sentinel stop --session <id>
netlab report generate --session S001 --format html
netlab report generate --session S001 --format json
netlab cleanup --session S001
netlab cleanup --sessions --older-than 30d
netlab config set lab.scope 192.168.1.0/24
netlab config show
netlab --version

# Standalone specialized commands (not called by netlab scan)
netlab whois <ip>
netlab smb_enum --target <ip>
netlab creds_check --target <ip>
```

> **Note on PDF**: `netlab report generate --format pdf` is NOT supported in V1.
> Use `--format html` and print to PDF from the browser.
> PDF support is planned for V2.

---

## M. Development Order — 20 Tickets
> **⚠️ Ordre historique :** le tableau ci-dessous reflète la séquence originale de conception (v1.1).
> L'ordre de développement approuvé est **DEC-02** (`docs/MASTER-REFERENCE.md` §6.5) ; le suivi actuel est `docs/IMPLEMENTATION-TRACKING.md`.
> Ce tableau n'est pas mis à jour au fil des livraisons ; ne pas l'utiliser pour choisir le prochain ticket.


| Ticket | File | Why This Priority |
|---|---|---|
| #001 | `core/finding.py` | Central contract — everything depends on it ✅ |
| #002 | `core/database.py` | SQLite persistence — pipeline needs it between calls |
| #003 | `core/dependencies.py` + `netlab doctor` | Environment check before first real scan |
| #004 | `core/risk_scorer.py` | ASSESS — tested on 5+ real cases before use |
| #005 | `cli.py` | Typer structure — connects all modules |
| #006 | `recon/device_fingerprint.py` | DISCOVER — first pipeline step |
| #007 | `recon/dns_enum.py` | DISCOVER — DNS records + RDAP/WHOIS (standalone) |
| #008 | `recon/passive_recon.py` | DISCOVER (standalone) — local sources; mDNS only after confirmation; no active scan |
| #009 | `detect/tcp_scan.py` + `udp_scan.py` | DETECT — core value |
| #010 | `detect/service_detection.py` | DETECT — versions for CVE matching |
| #011 | `detect/smb_enum.py` | DETECT — Windows shares (use Grok in Cursor) |
| #012 | `detect/misconfig_detection.py` | DETECT — misconfigured services |
| #013 | `detect/default_creds.py` | DETECT — default credentials |
| #014 | `knowledge/ports.json` | Fingerprinting — identify service/version (Cursor) |
| #015 | `knowledge/vulnerabilities.json` | Explanation rules — {what, attack, defense} per detection rule |
| #016 | `sentinel/` (5 files) | Sentinel Core — baseline + monitoring |
| #017 | `reports/generator.py` | PDF/HTML/JSON export |
| #018 | `cleanup/artifact_detector.py` | Lab hygiene |
| #019 | `cleanup/restore.py` | Unit tests MANDATORY before integration |
| #020 | V1 unit tests (complete) | V1 completion criterion |

> **Responsibility split for #014 vs #015**:
> `ports.json` (#014) = identification — which service, which version. Cursor, no Kiro spec.
> `vulnerabilities.json` (#015) = interpretation — which explanation for which detected rule. Kiro spec required.

---

## N. Module Responsibilities

| Module | Model (Auto recommended) | Specific Constraint |
|---|---|---|
| `core/finding.py` | Most powerful | Zero external dependency |
| `core/database.py` | Most powerful | Only file authorized to import sqlite3 |
| `core/risk_scorer.py` | Most powerful | Only file that calculates risk_score |
| `core/dependencies.py` | Fast | Simple checks — no business logic |
| `cli.py` | Most powerful | Typer only — zero business logic |
| `recon/*.py` | Most powerful | Return `List[Finding]` — never `print()` |
| `smb_enum.py` | Grok in Cursor | Test on Windows VM mandatory |
| `default_creds.py` | Fast | Dictionary lookup — y/n confirmation mandatory |
| `sentinel/*.py` | Most powerful | Never modifies system configuration |
| `cleanup/restore.py` | Most powerful | Unit tests MANDATORY — waits for "yes" in full |
| `reports/generator.py` | Most powerful | Always includes scoring formula |
| MITM Lab (V2) | Grok in Cursor | Wireshark capture mandatory for validation |

> ⛔ NEVER use a lightweight model on:
> `restore.py`, `risk_scorer.py`, `core/finding.py`, `core/database.py`

---

## O. Workflow — Kiro + Cursor

### Kiro — Spec Before Code

Use Kiro for complex modules: Sentinel, MITM Lab (V2), `smb_enum`, Learning Zone (V2), `restore.py`.

For each complex module, Kiro must produce:

1. `requirements.md`
2. `design.md`
3. `tasks.md`
4. `README.md` (pedagogical — explains concepts, not just code)

**Always read and validate the spec before approving code.**

### Cursor — Code and Integration

Use Cursor directly (without Kiro spec) for:

- `default_creds.py`
- `knowledge/ports.json`
- `netlab doctor`
- bug fixes
- refactoring

### Claude — Architecture and Review

Use Claude (chat) for:

- Architectural decisions when in doubt
- Code review when something feels wrong
- Explaining concepts from the pedagogical README

---

## P. Ticket Format

### Structure

```text
Ticket #XXX — <filename>
─────────────────────────────────────────
Objective    : One sentence — what this file/function must do
Input        : Parameters (typed)
Output       : Return value (typed — e.g. List[Finding])
Test nominal : Normal case verification
Test edge    : Limit case + error case
Constraints  : What is forbidden in this file
README       : Concepts to explain in the pedagogical README
```

### Example — TICKET #001

```text
Ticket #001 — core/finding.py
─────────────────────────────────────────
Objective    : Create the Finding dataclass with all fields
               from Section G + to_dict() method
Input        : none (class definition)
Output       : Finding class importable from any module
Test nominal : Finding(module="tcp_scan", target_ip="192.168.1.1",
               severity=Severity.HIGH, confidence=Confidence.PROBABLE)
               → to_dict() returns a valid JSON-serializable dict
Test edge   : confidence=Confidence.POSSIBLE (0.60) → risk_score must remain None
               (not calculated here)
Constraints  : ZERO import sqlite3 / ZERO import cli / ZERO print()
README       : Explain vulnerability vs exposure, CVE, CVSS,
               confidence, finding lifecycle
```

---

## Q. Testing Strategy

### Test Types Required

| Type | What it covers |
|---|---|
| Unit | Single function, mocked dependencies |
| Integration | Module + database + real Finding flow |
| CLI | Command output and exit codes |
| Lab | Real scan on authorized lab network |
| Negative | Closed port not reported, low confidence excluded |
| Regression | Previous behavior preserved after changes |

> **Important**: A security detection feature cannot be validated only because its unit tests pass. Lab tests on real targets are mandatory.

### Example — `tcp_scan.py` Tests

```text
Unit        → parser correctly builds Finding from raw scan output
Integration → nmap subprocess called correctly, Finding stored in DB
Lab         → known open port detected on lab VM
Negative    → closed port not reported as open
Regression  → adding udp_scan doesn't break tcp_scan results
```

---

## R. Definition of Done — Per Ticket

A ticket is DONE only when ALL of these are checked:

```text
[ ] Code implemented and runs without error
[ ] Unit tests pass
[ ] Edge case tested
[ ] Error case tested
[ ] No architectural rule violated (grep check: no print(), no sqlite3 outside DB)
[ ] README.md generated by Kiro/Cursor
[ ] README read by developer
[ ] Developer can explain the implementation without looking at the code
[ ] Git diff reviewed by developer
[ ] Kiro approved to move to next ticket
```

**Additional rule for detection modules** (#009 to #013, #016):
A detection module cannot be marked DONE until every detection rule it introduces
has a corresponding entry in `knowledge/vulnerabilities.json` with its `{what, attack, defense}` triplet.
No orphan Finding without a matching explanation rule.

---

## S. Integration Checklist for External Code

Before integrating any module from Grok or external source:

```text
[ ] No direct print()
[ ] No import sqlite3
[ ] Returns List[Finding] or Finding
[ ] Confirmation (y/n) before any active network action
[ ] Pedagogical README present
[ ] Evidence field populated — not empty
[ ] confidence value set and justified
```

---

## T. V1 Completion Criteria

V1 is done when AND ONLY WHEN all of these pass:

**Functional**

- [ ] NetLab detects something → proves why (non-empty evidence)
- [ ] Confidence level documented and justified
- [ ] Risk calculated by transparent formula (`risk_score` by `risk_scorer`)
- [ ] Results persist between commands (SQLite `session_id`)
- [ ] Rescan shows what changed (status `VERIFIED`)
- [ ] HTML/JSON report generated (PDF is V2 — use HTML + browser print)
- [ ] Sentinel detects ARP change and new port without false positive on lab network

**Technical**

- [ ] `restore.py` passes all unit tests
- [ ] No module contains direct `print()` — verified by grep
- [ ] No module outside `core/database.py` imports `sqlite3` — verified by grep
- [ ] Every module has its README read and understood by developer
- [ ] `netlab doctor` passes without error on Linux AND Windows
- [ ] Scoring coefficients tested on minimum 5 real cases

---

## U. The Completion Rule

> A feature is not done when the AI has finished coding.
> It is done when:
> - the code is tested
> - the README is read
> - the developer understands what was built and can explain it

---

*SentinelX Steering Document v1.1 — August 2026*  
*NetLab → Insight → Nexus → Enterprise*  
*First a tool. Then intelligence. Then a platform. One day, a SOC.*

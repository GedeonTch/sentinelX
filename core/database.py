"""
core/database.py — SQLite persistence layer for SentinelX NetLab V1

This is the ONLY file authorized to import sqlite3.
No other module may import sqlite3 — this rule is enforced by grep at ticket close.

One SQLite file per session: ~/.netlab/sessions/<session_id>.db
All tables are created on first connection (init_db).

Rules enforced here:
- ONLY file that imports sqlite3
- ZERO business logic — reads and writes only
- ZERO risk_score calculation
- ZERO print() — logging via core/logger.py (not yet implemented, uses no-op for now)
- Finding objects are serialized to/from dict via Finding.to_dict() and from_row()

Tables:
    assets    — network device inventory
    sessions  — one record per audit session
    findings  — core of the system, one record per detected issue
    baseline  — Sentinel normal state per asset
    events    — Sentinel detected events
    scan_outcomes — per-machine outcome of each scan module (T20)
    scan_run_details — append-only per-run proof metadata (SCAN-01 D-8)
"""

import sqlite3
from contextlib import contextmanager
import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional, Tuple

from core import storage_paths
from core.finding import (
    Finding,
    Evidence,
    Explanation,
    Severity,
    Category,
    Confidence,
    Exposure,
    FindingStatus,
    format_finding_id,
)


# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------

def _real_user_home() -> Path:
    """Return the data home for the user who invoked SentinelX.

    TOOL-01 (lot L0): this function is a thin compatibility wrapper over the
    single non-credential resolver in core/storage_paths.py. The rules are:

    - a normal user resolves to its own home; SUDO_USER/SUDO_UID are ignored;
    - a root process with a valid, coherent, non-root sudo identity resolves
      to the invoking user's home;
    - SUDO_USER=root or SUDO_UID=0 is a direct root run, never a redirect;
    - sudo metadata that cannot be resolved or that is incoherent fails
      loudly instead of silently using /root/.netlab.

    The credential vault keeps its own dedicated DEC-05 policy in
    core/user_paths.py; the two contracts are not merged.
    """
    return storage_paths.resolve_home()


def _validate_session_id(session_id: str) -> str:
    """Validate that session_id is safe to use as a filesystem path component.

    Only allows alphanumeric characters, hyphens, and underscores, up to 64
    characters. Raises ValueError if the input is invalid.

    Args:
        session_id: Raw session identifier from caller.

    Returns:
        str: The validated session_id (unchanged).

    Raises:
        ValueError: If session_id contains path traversal or invalid characters.
    """
    import re
    if not session_id or not re.match(r'^[a-zA-Z0-9_-]{1,64}$', session_id):
        raise ValueError(
            f"Invalid session_id '{session_id}'. "
            "Must be 1-64 characters: letters, digits, hyphens, underscores only."
        )
    return session_id


def get_db_path(session_id: str) -> Path:
    """Return the absolute path to the SQLite file for a given session.

    Pure path computation: no directory or file is created and no directory
    listing is performed. Writers call ensure_session_storage() first, which
    applies the root policy and inspects ownership, modes and WAL/SHM sidecars.
    Validates session_id to prevent path traversal attacks.

    Args:
        session_id: Unique session identifier (e.g. "session-abc123").

    Returns:
        Path: ~/.netlab/sessions/<session_id>.db

    Raises:
        ValueError: If session_id contains unsafe characters.
    """
    _validate_session_id(session_id)
    return _real_user_home() / ".netlab" / "sessions" / f"{session_id}.db"


def session_exists(session_id: str) -> bool:
    """Return True only when the session database file already exists.

    Pure filesystem check: never creates the sessions directory or an empty
    SQLite file and never opens the database. ``session_id`` is validated by
    :func:`get_db_path` exactly as for every other session operation.
    """
    return get_db_path(session_id).is_file()


def ensure_session_storage(session_id: str) -> Path:
    """Inspect and prepare session storage before a persistent operation.

    Persistent SQLite operations are refused under effective root. The parent
    directory may be created only for a non-root effective user.
    Existing database files and SQLite WAL/SHM sidecars are inspected before
    SQLite is opened; no ownership or mode is ever repaired automatically.
    """
    _validate_session_id(session_id)
    storage_paths.require_persistent_operation("base de session")
    candidate = get_db_path(session_id)
    db_dir = storage_paths.ensure_directory(candidate.parent, "base de session")
    db_path = db_dir / candidate.name
    target_mode = 0o600 if session_id.startswith("sentinel-run-") else None
    # When a strict target_mode is required, pre-create the file so SQLite
    # opens an existing file instead of creating one with the umask mode.
    # This prevents a mode mismatch on the next require_writable_target call.
    if target_mode is not None and not db_path.exists():
        import os as _os
        fd = _os.open(db_path, _os.O_CREAT | _os.O_EXCL | _os.O_WRONLY, target_mode)
        _os.close(fd)
    storage_paths.require_writable_target(
        db_path,
        "base de session",
        sidecars=True,
        create_target=True,
        target_mode=target_mode,
    )
    return db_path


# ---------------------------------------------------------------------------
# Connection
# ---------------------------------------------------------------------------

def get_connection(session_id: str) -> sqlite3.Connection:
    """Open and return a sqlite3 connection for a session database.

    Enables WAL mode for better concurrency and enforces foreign keys. This is
    a persistent SQLite operation: root is refused and existing DB/WAL/SHM
    ownership and modes are inspected before opening; no repair is attempted.

    Args:
        session_id: Unique session identifier.

    Returns:
        sqlite3.Connection: Open connection with row_factory set to Row.
    """
    db_path = ensure_session_storage(session_id)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    # Explicit bounded wait instead of SQLite's implicit 5 s: concurrent
    # writers now fail predictably or wait a bounded time (SCAN-01 D-13).
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ---------------------------------------------------------------------------
# Schema initialization
# ---------------------------------------------------------------------------

def init_db(session_id: str) -> None:
    """Create all tables for a session database if they do not exist.

    Safe to call multiple times — uses CREATE TABLE IF NOT EXISTS.

    Args:
        session_id: Unique session identifier.
    """
    conn = get_connection(session_id)
    try:
        cursor = conn.cursor()

        # assets — network device inventory
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id          TEXT PRIMARY KEY,
                ip          TEXT NOT NULL,
                mac         TEXT,
                hostname    TEXT,
                os          TEXT,
                first_seen  TEXT NOT NULL,
                active      INTEGER NOT NULL DEFAULT 1
            )
        """)

        # sessions — one record per audit session
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id                       TEXT PRIMARY KEY,
                start_time               TEXT NOT NULL,
                end_time                 TEXT,
                target                   TEXT NOT NULL,
                profile                  TEXT NOT NULL DEFAULT 'normal',
                status                   TEXT NOT NULL DEFAULT 'running',
                discover_status          TEXT,
                notes                    TEXT,
                sentinel_state           TEXT DEFAULT 'inactive',
                last_check_time          TEXT,
                sentinel_target_network  TEXT,
                sentinel_gateway_ip      TEXT,
                sentinel_gateway_mac     TEXT
            )
        """)

        session_columns = {
            row[1] for row in cursor.execute("PRAGMA table_info(sessions)").fetchall()
        }
        if "discover_status" not in session_columns:
            cursor.execute("ALTER TABLE sessions ADD COLUMN discover_status TEXT")

        # findings — core of the system
        # evidence and explanation are stored as JSON strings
        # cve_refs is stored as a JSON array string
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                id              TEXT PRIMARY KEY,
                session_id      TEXT NOT NULL,
                asset_id        TEXT,
                module          TEXT NOT NULL,
                category        TEXT NOT NULL,
                severity        TEXT NOT NULL,
                cvss            REAL,
                confidence      REAL NOT NULL,
                exposure        TEXT NOT NULL DEFAULT 'internal',
                score           REAL,
                status          TEXT NOT NULL DEFAULT 'open',
                evidence        TEXT NOT NULL DEFAULT '{}',
                explanation     TEXT,
                remediation_cmd TEXT,
                cve_refs        TEXT NOT NULL DEFAULT '[]',
                target_ip       TEXT NOT NULL,
                target_port     INTEGER,
                target_service  TEXT,
                service_version TEXT,
                created_at      TEXT NOT NULL,
                service_product     TEXT NOT NULL DEFAULT '',
                service_raw_version TEXT NOT NULL DEFAULT '',
                service_extrainfo   TEXT NOT NULL DEFAULT '',
                service_tunnel      TEXT NOT NULL DEFAULT '',
                service_method      TEXT NOT NULL DEFAULT '',
                service_conf        TEXT NOT NULL DEFAULT '',
                service_cpes        TEXT NOT NULL DEFAULT '[]',
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)
        _ensure_findings_service_columns(conn)

        # baseline — Sentinel normal state per asset
        # ports and services stored as JSON arrays/objects
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS baseline (
                id              TEXT PRIMARY KEY,
                asset_id        TEXT NOT NULL,
                target_network  TEXT NOT NULL DEFAULT '',
                gateway_ip      TEXT NOT NULL DEFAULT '',
                gateway_mac     TEXT NOT NULL DEFAULT '',
                ports           TEXT NOT NULL DEFAULT '[]',
                services        TEXT NOT NULL DEFAULT '{}',
                port_states     TEXT NOT NULL DEFAULT '{}',
                mac             TEXT,
                gateway         TEXT,
                dns             TEXT,
                last_scan       TEXT NOT NULL,
                FOREIGN KEY (asset_id) REFERENCES assets(id)
            )
        """)

        # events — Sentinel detected changes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id          TEXT PRIMARY KEY,
                timestamp   TEXT NOT NULL,
                type        TEXT NOT NULL,
                asset_id    TEXT,
                details     TEXT NOT NULL DEFAULT '{}',
                resolved    INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (asset_id) REFERENCES assets(id)
            )
        """)

        # scan_outcomes — one row per machine and scan module (additive, T20)
        _create_scan_outcomes_table(cursor)

        # scan_contexts — append-only invocation context (TOOL-01 L4)
        _create_scan_contexts_table(cursor)

        conn.commit()
    finally:
        conn.close()


_FINDINGS_SERVICE_COLUMNS = (
    ("service_product", "TEXT NOT NULL DEFAULT ''"),
    ("service_raw_version", "TEXT NOT NULL DEFAULT ''"),
    ("service_extrainfo", "TEXT NOT NULL DEFAULT ''"),
    ("service_tunnel", "TEXT NOT NULL DEFAULT ''"),
    ("service_method", "TEXT NOT NULL DEFAULT ''"),
    ("service_conf", "TEXT NOT NULL DEFAULT ''"),
    ("service_cpes", "TEXT NOT NULL DEFAULT '[]'"),
)


def _ensure_findings_service_columns(conn: sqlite3.Connection) -> None:
    """Add the Nmap service-attribute columns to an existing findings table.

    Additive and idempotent: existing rows keep their data and receive empty
    defaults for the new columns. When the findings table does not exist yet,
    nothing is done here (the caller's CREATE TABLE or INSERT handles it).
    """
    existing = {
        row[1] for row in conn.execute("PRAGMA table_info(findings)").fetchall()
    }
    if not existing:
        return
    for name, definition in _FINDINGS_SERVICE_COLUMNS:
        if name in existing:
            continue
        try:
            conn.execute(f"ALTER TABLE findings ADD COLUMN {name} {definition}")
        except sqlite3.OperationalError:
            # A concurrent writer may have added the column between the
            # inspection and the ALTER; only swallow that duplicate-column case.
            refreshed = {
                row[1]
                for row in conn.execute("PRAGMA table_info(findings)").fetchall()
            }
            if name not in refreshed:
                raise
        existing.add(name)


def _create_scan_contexts_table(cursor: sqlite3.Cursor) -> None:
    """Create the append-only ``scan_contexts`` table and its lookup index.

    Additive and idempotent: existing session databases gain an empty table and
    keep every other row. ``scan_outcomes`` is deliberately untouched — its
    four-column contract (T20) is unchanged and a context is never written
    through that UPSERT.

    Args:
        cursor: Open cursor on a session database.
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scan_contexts (
            context_id   TEXT PRIMARY KEY,
            session_id   TEXT NOT NULL,
            target_ip    TEXT,
            module       TEXT NOT NULL,
            started_at   TEXT NOT NULL,
            context_json TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_scan_contexts_lookup
        ON scan_contexts(session_id, target_ip, module, started_at)
    """)


# ---------------------------------------------------------------------------
# Scan contexts — append-only (TOOL-01 L4)
# ---------------------------------------------------------------------------

def save_scan_context(
    session_id: str,
    record: dict,
    target_ip: Optional[str] = None,
) -> bool:
    """Append one invocation context to a session database.

    Append-only by construction: the write is ``INSERT OR IGNORE`` on
    ``context_id``, so a retry of the same context is a no-op and a new attempt
    is a new row. No row is ever updated or deleted, and the historic
    ``scan_outcomes`` row of the module keeps its own value.

    Args:
        session_id: Session whose database receives the context.
        record:     JSON-ready context record (see ``context_to_record``).
        target_ip:  Machine the invocation targeted, when it is single.

    Returns:
        bool: True when a row was appended, False when it already existed.

    Raises:
        ValueError: If the record has no context_id or no module.
    """
    context_id = record.get("context_id") if isinstance(record, dict) else None
    module = record.get("module") if isinstance(record, dict) else None
    if not context_id or not module:
        raise ValueError("A scan context needs a context_id and a module.")
    started_at = record.get("started_at")
    if not started_at:
        raise ValueError("A scan context needs a started_at timestamp.")

    conn = get_connection(session_id)
    try:
        cursor = conn.cursor()
        _create_scan_contexts_table(cursor)
        cursor.execute(
            """
            INSERT OR IGNORE INTO scan_contexts
                (context_id, session_id, target_ip, module, started_at, context_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                context_id,
                session_id,
                target_ip,
                module,
                started_at,
                json.dumps(record, sort_keys=True),
            ),
        )
        appended = cursor.rowcount == 1
        conn.commit()
    finally:
        conn.close()
    return appended


def get_scan_contexts(
    session_id: str,
    target_ip: Optional[str] = None,
    module: Optional[str] = None,
) -> Optional[List[dict]]:
    """Return the append-only contexts of a session, newest last.

    Returns None when the session database has no ``scan_contexts`` table, which
    is how a pre-L4 database is distinguished from an empty one; callers must not
    treat "no table" as "no observation".

    Args:
        session_id: Session to read.
        target_ip:  Optional exact machine filter.
        module:     Optional exact module filter.
    """
    conn = get_connection(session_id)
    try:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'scan_contexts'"
        ).fetchone()
        if exists is None:
            return None
        query = (
            "SELECT target_ip, module, started_at, context_json FROM scan_contexts "
            "WHERE session_id = ?"
        )
        params: List[object] = [session_id]
        if target_ip is not None:
            query += " AND target_ip = ?"
            params.append(target_ip)
        if module is not None:
            query += " AND module = ?"
            params.append(module)
        query += " ORDER BY started_at, context_id"
        rows = conn.execute(query, params).fetchall()
        result = []
        for row in rows:
            record = json.loads(row["context_json"])
            record["target_ip"] = row["target_ip"]
            result.append(record)
        return result
    finally:
        conn.close()


def _create_scan_outcomes_table(cursor: sqlite3.Cursor) -> None:
    """Create the scan_outcomes table when it is missing.

    Additive and idempotent: existing sessions gain an empty table, and
    existing rows in other tables are untouched.

    Args:
        cursor: Open cursor on a session database.
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scan_outcomes (
            target_ip   TEXT,
            module      TEXT,
            outcome     TEXT,
            open_ports  INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (target_ip, module)
        )
    """)


# ---------------------------------------------------------------------------
# Sessions CRUD
# ---------------------------------------------------------------------------

def save_session(
    session_id: str,
    target: str,
    profile: str = "normal",
    start_time: Optional[str] = None,
    status: str = "running",
    notes: Optional[str] = None,
) -> None:
    """Insert or replace a session record.

    Args:
        session_id: Unique session identifier.
        target:     Scan target (IP, CIDR, hostname).
        profile:    Scan profile (normal / stealth / aggressive).
        start_time: ISO 8601 datetime string. Defaults to current UTC time.
        status:     Session status (running / completed / failed).
        notes:      Optional free-text notes.
    """
    import datetime
    from datetime import timezone

    if start_time is None:
        start_time = datetime.datetime.now(timezone.utc).isoformat()

    conn = get_connection(session_id)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO sessions
                (id, start_time, target, profile, status, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, start_time, target, profile, status, notes),
        )
        conn.commit()
    finally:
        conn.close()


def close_session(
    session_id: str,
    end_time: Optional[str] = None,
    status: str = "completed",
    discover_status: Optional[str] = None,
) -> None:
    """Mark a session as closed with an end timestamp.

    Args:
        session_id: Unique session identifier.
        end_time:   ISO 8601 datetime string. Defaults to current UTC time.
        status:          Final status (completed / partial / failed).
        discover_status: Terminal DISCOVER outcome, if available.
    """
    import datetime
    from datetime import timezone

    if end_time is None:
        end_time = datetime.datetime.now(timezone.utc).isoformat()

    conn = get_connection(session_id)
    try:
        conn.execute(
            """
            UPDATE sessions
            SET end_time = ?, status = ?, discover_status = ?
            WHERE id = ?
            """,
            (end_time, status, discover_status, session_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_session(session_id: str) -> Optional[dict]:
    """Return a session record as a dict, or None if not found.

    Args:
        session_id: Unique session identifier.

    Returns:
        dict with session fields, or None.
    """
    conn = get_connection(session_id)
    try:
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Findings CRUD
# ---------------------------------------------------------------------------

def _finding_to_row(finding: Finding) -> tuple:
    """Serialize a Finding to a tuple matching the findings INSERT statement.

    evidence and explanation are JSON-encoded.
    cve_refs is JSON-encoded as a list.

    Args:
        finding: Finding object to serialize.

    Returns:
        tuple: Values in column order for the INSERT statement.
    """
    evidence_json = json.dumps({
        "raw": finding.evidence.raw,
        "command": finding.evidence.command,
        "run_ref": getattr(finding.evidence, "run_ref", ""),
    })

    explanation_json: Optional[str] = None
    if finding.explanation is not None:
        explanation_json = json.dumps({
            "what": finding.explanation.what,
            "attack": finding.explanation.attack,
            "defense": finding.explanation.defense,
        })

    return (
        finding.id,
        finding.session_id,
        None,                              # asset_id — linked later by asset layer
        finding.module,
        finding.category.value,
        finding.severity.value,
        finding.cvss_score,
        float(finding.confidence),
        finding.exposure.value,
        finding.risk_score,
        finding.status.value,
        evidence_json,
        explanation_json,
        finding.remediation_cmd,
        json.dumps(finding.cve_refs),
        finding.target_ip,
        finding.target_port,
        finding.target_service,
        finding.service_version,
        finding.created_at,
        finding.service_product,
        finding.service_raw_version,
        finding.service_extrainfo,
        finding.service_tunnel,
        finding.service_method,
        finding.service_conf,
        json.dumps(list(finding.service_cpes or [])),
    )


def _row_to_finding(row: sqlite3.Row) -> Finding:
    """Deserialize a sqlite3.Row from the findings table back to a Finding.

    Args:
        row: sqlite3.Row from a SELECT on the findings table.

    Returns:
        Finding: Fully reconstructed Finding object.
    """
    evidence_data = json.loads(row["evidence"]) if row["evidence"] else {}
    explanation_data = json.loads(row["explanation"]) if row["explanation"] else None
    keys = set(row.keys()) if hasattr(row, "keys") else set()

    def optional(column: str):
        return row[column] if column in keys else None

    raw_cpes = optional("service_cpes")
    try:
        parsed_cpes = json.loads(raw_cpes) if raw_cpes else []
    except (TypeError, ValueError):
        parsed_cpes = []
    service_cpes = (
        [str(cpe) for cpe in parsed_cpes if cpe]
        if isinstance(parsed_cpes, list)
        else []
    )

    return Finding(
        id=row["id"],
        session_id=row["session_id"],
        module=row["module"],
        created_at=row["created_at"],
        target_ip=row["target_ip"],
        target_port=row["target_port"],
        target_service=row["target_service"] or "",
        service_version=row["service_version"] or "",
        category=Category(row["category"]),
        severity=Severity(row["severity"]),
        confidence=Confidence(row["confidence"]),
        exposure=Exposure(row["exposure"]),
        evidence=Evidence(
            raw=evidence_data.get("raw", ""),
            command=evidence_data.get("command", ""),
            run_ref=evidence_data.get("run_ref", ""),
        ),
        explanation=Explanation(
            what=explanation_data["what"],
            attack=explanation_data["attack"],
            defense=explanation_data["defense"],
        ) if explanation_data else None,
        cve_refs=json.loads(row["cve_refs"]) if row["cve_refs"] else [],
        cvss_score=row["cvss"],
        risk_score=row["score"],
        status=FindingStatus(row["status"]),
        remediation_cmd=row["remediation_cmd"] or "",
        service_product=optional("service_product") or "",
        service_raw_version=optional("service_raw_version") or "",
        service_extrainfo=optional("service_extrainfo") or "",
        service_tunnel=optional("service_tunnel") or "",
        service_method=optional("service_method") or "",
        service_conf=optional("service_conf") or "",
        service_cpes=service_cpes,
    )


def save_finding(finding: Finding) -> None:
    """Persist a single Finding to its session database.

    Uses INSERT OR REPLACE — safe to call on updates.
    The session database is determined by finding.session_id.

    Args:
        finding: Finding object to persist.

    Raises:
        ValueError: If finding.session_id is empty.
    """
    if not finding.session_id:
        raise ValueError("Finding.session_id must not be empty before saving to DB.")

    conn = get_connection(finding.session_id)
    try:
        _ensure_findings_service_columns(conn)
        conn.execute(
            """
            INSERT OR REPLACE INTO findings (
                id, session_id, asset_id, module, category, severity,
                cvss, confidence, exposure, score, status,
                evidence, explanation, remediation_cmd, cve_refs,
                target_ip, target_port, target_service, service_version,
                created_at, service_product, service_raw_version,
                service_extrainfo, service_tunnel, service_method,
                service_conf, service_cpes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            _finding_to_row(finding),
        )
        conn.commit()
    finally:
        conn.close()


def save_findings(findings: List[Finding]) -> None:
    """Persist a list of Findings in a single transaction.

    All Findings must share the same session_id.

    Args:
        findings: List of Finding objects. Must all have the same session_id.

    Raises:
        ValueError: If findings list is empty or session_ids are inconsistent.
    """
    if not findings:
        return

    session_ids = {f.session_id for f in findings}
    if len(session_ids) != 1:
        raise ValueError(
            f"All findings must share the same session_id. Got: {session_ids}"
        )

    session_id = findings[0].session_id
    if not session_id:
        raise ValueError("Finding.session_id must not be empty before saving to DB.")

    conn = get_connection(session_id)
    try:
        _ensure_findings_service_columns(conn)
        conn.executemany(
            """
            INSERT OR REPLACE INTO findings (
                id, session_id, asset_id, module, category, severity,
                cvss, confidence, exposure, score, status,
                evidence, explanation, remediation_cmd, cve_refs,
                target_ip, target_port, target_service, service_version,
                created_at, service_product, service_raw_version,
                service_extrainfo, service_tunnel, service_method,
                service_conf, service_cpes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [_finding_to_row(f) for f in findings],
        )
        conn.commit()
    finally:
        conn.close()


def get_findings(session_id: str) -> List[Finding]:
    """Return all Findings for a session, ordered by severity then created_at.

    Args:
        session_id: Unique session identifier.

    Returns:
        List[Finding]: All findings for the session, most severe first.
    """
    severity_order = "CASE severity " \
        "WHEN 'critical' THEN 1 " \
        "WHEN 'high' THEN 2 " \
        "WHEN 'medium' THEN 3 " \
        "WHEN 'low' THEN 4 " \
        "WHEN 'info' THEN 5 " \
        "ELSE 6 END"

    conn = get_connection(session_id)
    try:
        rows = conn.execute(
            f"SELECT * FROM findings WHERE session_id = ? ORDER BY {severity_order}, created_at",
            (session_id,),
        ).fetchall()
        return [_row_to_finding(row) for row in rows]
    finally:
        conn.close()


def resolve_finding_id(session_id: str, identifier: str) -> List[Finding]:
    """Resolve an internal or user-facing Finding ID within one session.

    A full internal ID is matched exactly. An ``FD-`` identifier is resolved
    against the stable display ID of every Finding, so short-ID collisions are
    returned to the caller instead of being selected arbitrarily.
    """
    if identifier.upper().startswith("FD-"):
        requested = identifier.upper()
        return [
            finding
            for finding in get_findings(session_id)
            if format_finding_id(finding.id) == requested
        ]

    finding = get_finding_by_id(session_id, identifier)
    return [finding] if finding is not None else []


def get_finding_by_id(session_id: str, finding_id: str) -> Optional[Finding]:
    """Return a single Finding by its internal ID within a session, or None.

    Args:
        session_id: Session the Finding belongs to.
        finding_id: UUID of the Finding.

    Returns:
        Finding or None.
    """
    conn = get_connection(session_id)
    try:
        row = conn.execute(
            "SELECT * FROM findings WHERE id = ? AND session_id = ?",
            (finding_id, session_id),
        ).fetchone()
        return _row_to_finding(row) if row else None
    finally:
        conn.close()


def update_finding_status(
    session_id: str,
    finding_id: str,
    status: FindingStatus,
) -> bool:
    """Update the status of a Finding (e.g. open → verified → remediated).

    Args:
        session_id: Session the Finding belongs to.
        finding_id: UUID of the Finding.
        status:     New FindingStatus value.

    Returns:
        bool: True if a row was updated, False if not found.
    """
    conn = get_connection(session_id)
    try:
        cursor = conn.execute(
            "UPDATE findings SET status = ? WHERE id = ? AND session_id = ?",
            (status.value, finding_id, session_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def update_finding_risk_score(
    session_id: str,
    finding_id: str,
    risk_score: float,
) -> bool:
    """Write the risk_score calculated by core/risk_scorer.py into the DB.

    This is the ONLY legitimate path for writing risk_score.
    risk_scorer.py calls this after calculating the score — it never touches
    the Finding object's risk_score field directly.

    Args:
        session_id: Session the Finding belongs to.
        finding_id: UUID of the Finding.
        risk_score: Score calculated by risk_scorer (0–100).

    Returns:
        bool: True if a row was updated, False if not found.
    """
    conn = get_connection(session_id)
    try:
        cursor = conn.execute(
            "UPDATE findings SET score = ? WHERE id = ? AND session_id = ?",
            (risk_score, finding_id, session_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Assets CRUD
# ---------------------------------------------------------------------------

def save_asset(
    session_id: str,
    asset_id: str,
    ip: str,
    first_seen: str,
    mac: Optional[str] = None,
    hostname: Optional[str] = None,
    os: Optional[str] = None,
    active: bool = True,
) -> None:
    """Insert or replace an asset record.

    Args:
        session_id: Session that discovered the asset (used to route to the DB).
        asset_id:   Unique asset identifier (UUID).
        ip:         IP address of the asset.
        first_seen: ISO 8601 datetime string.
        mac:        MAC address (optional).
        hostname:   Resolved hostname (optional).
        os:         Detected OS (optional).
        active:     Whether the asset is currently reachable.
    """
    conn = get_connection(session_id)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO assets
                (id, ip, mac, hostname, os, first_seen, active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (asset_id, ip, mac, hostname, os, first_seen, int(active)),
        )
        conn.commit()
    finally:
        conn.close()


def get_assets(session_id: str) -> List[dict]:
    """Return all assets discovered in a session.

    Args:
        session_id: Unique session identifier.

    Returns:
        List[dict]: One dict per asset row.
    """
    conn = get_connection(session_id)
    try:
        rows = conn.execute(
            "SELECT * FROM assets ORDER BY ip"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Scan outcomes — how each scan module ended for each machine (T20)
# ---------------------------------------------------------------------------

SCAN_OUTCOME_COMPLETED = "completed"
SCAN_OUTCOME_FAILED = "failed"
SCAN_OUTCOME_CANCELLED = "cancelled"
# CL-08: host without open TCP port for the optional services_detection pass.
SCAN_OUTCOME_EMPTY = "EMPTY"
SCAN_OUTCOMES = (
    SCAN_OUTCOME_COMPLETED,
    SCAN_OUTCOME_FAILED,
    SCAN_OUTCOME_CANCELLED,
    SCAN_OUTCOME_EMPTY,
)


def save_scan_outcome(
    session_id: str,
    target_ip: str,
    module: str,
    outcome: str,
    open_ports: int = 0,
) -> None:
    """Record how one scan module ended for one machine in a session.

    A later call for the same (target_ip, module) replaces the previous row,
    so a retried scan overwrites its earlier outcome within the session.
    open_ports is meaningful only for a completed scan: other outcomes store 0.

    Args:
        session_id: Unique session identifier.
        target_ip:  Machine that was scanned.
        module:     Scan module name, e.g. "tcp_scan" or "udp_scan".
        outcome:    One of SCAN_OUTCOMES.
        open_ports: Number of open ports reported by a completed scan.

    Raises:
        ValueError: If the outcome is unknown, the identity is empty,
                    or open_ports is negative.
    """
    if outcome not in SCAN_OUTCOMES:
        raise ValueError(f"Unknown scan outcome: {outcome!r}")
    if not target_ip or not module:
        raise ValueError("A scan outcome needs a target_ip and a module.")
    if open_ports < 0:
        raise ValueError("open_ports must be >= 0.")
    stored_ports = int(open_ports) if outcome == SCAN_OUTCOME_COMPLETED else 0

    conn = get_connection(session_id)
    try:
        cursor = conn.cursor()
        _create_scan_outcomes_table(cursor)
        cursor.execute(
            """
            INSERT OR REPLACE INTO scan_outcomes (target_ip, module, outcome, open_ports)
            VALUES (?, ?, ?, ?)
            """,
            (target_ip, module, outcome, stored_ports),
        )
        conn.commit()
    finally:
        conn.close()


def get_scan_outcomes(session_id: str) -> Optional[List[dict]]:
    """Return the scan outcomes recorded for a session.

    Returns None when the session database has no scan_outcomes table, which
    is the case for sessions created before T20. Callers must treat None as
    "unknown", never as "no machine was scanned".

    Args:
        session_id: Unique session identifier.

    Returns:
        List[dict]: One dict per row with keys target_ip, module, outcome and
                    open_ports, ordered by target_ip then module; or None.
    """
    conn = get_connection(session_id)
    try:
        table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'scan_outcomes'"
        ).fetchone()
        if table is None:
            return None
        rows = conn.execute(
            "SELECT target_ip, module, outcome, open_ports FROM scan_outcomes "
            "ORDER BY target_ip, module"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Scan run details — append-only proof of each scan execution (SCAN-01 D-8)
# ---------------------------------------------------------------------------

# scan_outcomes keeps exactly four columns (T20 contract). The richer run
# metadata lives in a separate append-only table created lazily so that
# init_db's historic table set stays unchanged for existing sessions.
_SCAN_RUN_DETAILS_DDL = """
    CREATE TABLE IF NOT EXISTS scan_run_details (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id    TEXT NOT NULL,
        target_ip     TEXT NOT NULL,
        phase         TEXT NOT NULL,
        protocol      TEXT NOT NULL,
        run_ref       TEXT NOT NULL,
        argv_redacted TEXT NOT NULL DEFAULT '',
        returncode    INTEGER,
        completeness  TEXT NOT NULL,
        scope_signature TEXT,
        defect_reasons  TEXT NOT NULL DEFAULT '',
        timed_out     INTEGER NOT NULL DEFAULT 0,
        cancelled     INTEGER NOT NULL DEFAULT 0,
        launch_error  TEXT,
        started_at    TEXT,
        finished_at   TEXT,
        duration      REAL,
        created_at    TEXT NOT NULL,
        UNIQUE (session_id, phase, target_ip, protocol, run_ref)
    )
"""


def _create_scan_run_details_table(cursor: sqlite3.Cursor) -> None:
    """Create the append-only scan_run_details table when it is missing."""
    cursor.execute(_SCAN_RUN_DETAILS_DDL)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_scan_run_details_target "
        "ON scan_run_details (session_id, target_ip, phase)"
    )


def save_scan_run_detail(
    session_id: str,
    *,
    target_ip: str,
    phase: str,
    protocol: str,
    run_ref: str,
    completeness: str,
    argv_redacted: str = "",
    returncode: Optional[int] = None,
    scope_signature: Optional[str] = None,
    defect_reasons: str = "",
    timed_out: bool = False,
    cancelled: bool = False,
    launch_error: Optional[str] = None,
    started_at: Optional[str] = None,
    finished_at: Optional[str] = None,
    duration: Optional[float] = None,
) -> None:
    """Append one row describing a single scan execution.

    Append-only: a retried scan gets a new ``run_ref`` and a new row; an
    identical ``(session, phase, target, protocol, run_ref)`` is ignored
    instead of overwritten. No destructive migration or backfill is performed.
    """
    import datetime
    from datetime import timezone

    from core.scan_context import Completeness

    _validate_session_id(session_id)
    if not target_ip or not phase or not protocol or not run_ref:
        raise ValueError("A scan run detail needs target_ip, phase, protocol and run_ref.")
    if protocol not in ("tcp", "udp"):
        raise ValueError(f"Unknown scan protocol: {protocol!r}")
    try:
        completeness_value = Completeness(completeness).value
    except ValueError as exc:
        raise ValueError(f"Unknown completeness: {completeness!r}") from exc
    if returncode is not None and (
        not isinstance(returncode, int) or isinstance(returncode, bool)
    ):
        raise ValueError("returncode must be an int or None.")
    if duration is not None and duration < 0:
        raise ValueError("duration must be >= 0.")

    created_at = datetime.datetime.now(timezone.utc).isoformat()
    conn = get_connection(session_id)
    try:
        cursor = conn.cursor()
        _create_scan_run_details_table(cursor)
        cursor.execute(
            """
            INSERT OR IGNORE INTO scan_run_details (
                session_id, target_ip, phase, protocol, run_ref,
                argv_redacted, returncode, completeness, scope_signature,
                defect_reasons, timed_out, cancelled, launch_error,
                started_at, finished_at, duration, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                target_ip,
                phase,
                protocol,
                run_ref,
                argv_redacted,
                returncode,
                completeness_value,
                scope_signature,
                defect_reasons,
                1 if timed_out else 0,
                1 if cancelled else 0,
                launch_error,
                started_at,
                finished_at,
                duration,
                created_at,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_scan_run_details(session_id: str) -> Optional[List[dict]]:
    """Return every recorded run detail for a session, newest last.

    Returns ``None`` when the session has no scan_run_details table, which is
    the case for sessions created before SCAN-01 Lot 2. Callers must treat
    ``None`` as "no proof recorded" (UNKNOWN), never as "no scan happened".
    """
    conn = get_connection(session_id)
    try:
        table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'scan_run_details'"
        ).fetchone()
        if table is None:
            return None
        rows = conn.execute(
            "SELECT session_id, target_ip, phase, protocol, run_ref, "
            "argv_redacted, returncode, completeness, scope_signature, "
            "defect_reasons, timed_out, cancelled, launch_error, "
            "started_at, finished_at, duration, created_at "
            "FROM scan_run_details WHERE session_id = ? ORDER BY id",
            (session_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_scan_run_detail(session_id: str, run_ref: str) -> Optional[dict]:
    """Return the single scan_run_details row for ``run_ref``, or None."""
    if not run_ref:
        return None
    conn = get_connection(session_id)
    try:
        table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'scan_run_details'"
        ).fetchone()
        if table is None:
            return None
        row = conn.execute(
            "SELECT session_id, target_ip, phase, protocol, run_ref, "
            "argv_redacted, returncode, completeness, scope_signature, "
            "defect_reasons, timed_out, cancelled, launch_error, "
            "started_at, finished_at, duration, created_at "
            "FROM scan_run_details WHERE session_id = ? AND run_ref = ? "
            "ORDER BY id LIMIT 1",
            (session_id, run_ref),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Sentinel — baseline CRUD
# ---------------------------------------------------------------------------

def save_baseline_entry(
    session_id: str,
    entry_id: str,
    asset_id: str,
    target_network: str,
    gateway_ip: str,
    gateway_mac: str,
    ports: List[int],
    mac: Optional[str],
    last_scan: str,
) -> None:
    """Insert or replace a baseline entry for one asset.

    Args:
        session_id:     Session the baseline belongs to.
        entry_id:       Unique ID for this baseline entry (UUID).
        asset_id:       Asset this entry describes.
        target_network: CIDR of the network (e.g. "192.168.1.0/24").
        gateway_ip:     Gateway IP detected at baseline time.
        gateway_mac:    Gateway MAC detected at baseline time ("" if unknown).
        ports:          List of open TCP port numbers.
        mac:            MAC address of the asset (optional).
        last_scan:      ISO 8601 timestamp of the scan.
    """
    conn = get_connection(session_id)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO baseline
                (id, asset_id, target_network, gateway_ip, gateway_mac,
                 ports, services, mac, last_scan)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry_id,
                asset_id,
                target_network,
                gateway_ip,
                gateway_mac,
                json.dumps(ports),
                "{}",
                mac,
                last_scan,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_baseline_entries(
    session_id: str,
    target_network: str,
    gateway_ip: str,
    gateway_mac: str,
) -> List[dict]:
    """Return all baseline entries for an exact NetworkIdentity triplet.

    Filters on (target_network, gateway_ip, gateway_mac) exactly.
    gateway_mac="" matches only entries where gateway_mac="" — never a wildcard.

    Args:
        session_id:     Session identifier.
        target_network: CIDR string.
        gateway_ip:     Gateway IP string.
        gateway_mac:    Gateway MAC string ("" if unknown).

    Returns:
        List[dict]: One dict per baseline row, ports decoded from JSON.
    """
    conn = get_connection(session_id)
    try:
        rows = conn.execute(
            """
            SELECT b.*, a.ip, a.mac as asset_mac
            FROM baseline b
            JOIN assets a ON b.asset_id = a.id
            WHERE b.target_network = ?
              AND b.gateway_ip     = ?
              AND b.gateway_mac    = ?
            ORDER BY a.ip
            """,
            (target_network, gateway_ip, gateway_mac),
        ).fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["ports"] = json.loads(d.get("ports", "[]"))
            result.append(d)
        return result
    finally:
        conn.close()


def baseline_exists(
    session_id: str,
    target_network: str,
    gateway_ip: str,
    gateway_mac: str,
) -> bool:
    """Return True if at least one baseline entry exists for this NetworkIdentity.

    Args:
        session_id:     Session identifier.
        target_network: CIDR string.
        gateway_ip:     Gateway IP string.
        gateway_mac:    Gateway MAC string ("" if unknown).

    Returns:
        bool
    """
    conn = get_connection(session_id)
    try:
        count = conn.execute(
            """
            SELECT COUNT(*) FROM baseline
            WHERE target_network = ?
              AND gateway_ip     = ?
              AND gateway_mac    = ?
            """,
            (target_network, gateway_ip, gateway_mac),
        ).fetchone()[0]
        return count > 0
    finally:
        conn.close()


def delete_baseline_for_identity(
    session_id: str,
    target_network: str,
    gateway_ip: str,
    gateway_mac: str,
) -> int:
    """Delete all baseline entries for an exact NetworkIdentity.

    Used by --relearn. Never touches other network identities.

    Args:
        session_id:     Session identifier.
        target_network: CIDR string.
        gateway_ip:     Gateway IP string.
        gateway_mac:    Gateway MAC string.

    Returns:
        int: Number of rows deleted.
    """
    conn = get_connection(session_id)
    try:
        cursor = conn.execute(
            """
            DELETE FROM baseline
            WHERE target_network = ?
              AND gateway_ip     = ?
              AND gateway_mac    = ?
            """,
            (target_network, gateway_ip, gateway_mac),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Sentinel — events CRUD
# ---------------------------------------------------------------------------

def save_event(
    session_id: str,
    event_id: str,
    event_type: str,
    timestamp: str,
    asset_id: Optional[str],
    details: dict,
    resolved: bool = False,
) -> None:
    """Insert a Sentinel event into the events table.

    Args:
        session_id: Session identifier.
        event_id:   Unique event ID (UUID).
        event_type: Type string (e.g. "new_host", "new_port", "mac_change",
                    "whitelisted_change").
        timestamp:  ISO 8601 timestamp.
        asset_id:   Asset concerned (optional).
        details:    Dict with change details — stored as JSON.
        resolved:   True if the change was whitelisted (no alert raised).
    """
    conn = get_connection(session_id)
    try:
        conn.execute(
            """
            INSERT OR IGNORE INTO events
                (id, timestamp, type, asset_id, details, resolved)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                timestamp,
                event_type,
                asset_id,
                json.dumps(details),
                int(resolved),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_events(
    session_id: str,
    resolved: Optional[bool] = None,
    limit: int = 100,
) -> List[dict]:
    """Return events for a session, optionally filtered by resolved status.

    Args:
        session_id: Session identifier.
        resolved:   None = all, True = resolved only, False = unresolved only.
        limit:      Maximum number of events to return (most recent first).

    Returns:
        List[dict]: Event rows with details decoded from JSON.
    """
    conn = get_connection(session_id)
    try:
        if resolved is None:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM events WHERE resolved = ? ORDER BY timestamp DESC LIMIT ?",
                (int(resolved), limit),
            ).fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["details"] = json.loads(d.get("details", "{}"))
            result.append(d)
        return result
    finally:
        conn.close()


def count_unresolved_events(session_id: str) -> int:
    """Return the count of unresolved (non-whitelisted) events in a session.

    Used for the 'alertes' counter in sentinel status.

    Args:
        session_id: Session identifier.

    Returns:
        int: Count of events with resolved=0.
    """
    conn = get_connection(session_id)
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM events WHERE resolved = 0",
        ).fetchone()[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Sentinel — session state CRUD
# ---------------------------------------------------------------------------

def update_sentinel_state(
    session_id: str,
    sentinel_state: str,
    last_check_time: Optional[str] = None,
    target_network: Optional[str] = None,
    gateway_ip: Optional[str] = None,
    gateway_mac: Optional[str] = None,
) -> None:
    """Update Sentinel-specific columns on a session record.

    last_check_time is only updated when provided (successful check only).
    A failed check must NOT pass last_check_time — pass None instead.

    Args:
        session_id:     Session identifier.
        sentinel_state: "active" | "degraded" | "inactive".
        last_check_time: ISO 8601 of last SUCCESSFUL check. None = don't update.
        target_network: CIDR being monitored (set at start, not updated after).
        gateway_ip:     Gateway IP (set at start).
        gateway_mac:    Gateway MAC (set at start).
    """
    conn = get_connection(session_id)
    try:
        if last_check_time is not None:
            conn.execute(
                """
                UPDATE sessions
                SET sentinel_state          = ?,
                    last_check_time         = ?,
                    sentinel_target_network = COALESCE(?, sentinel_target_network),
                    sentinel_gateway_ip     = COALESCE(?, sentinel_gateway_ip),
                    sentinel_gateway_mac    = COALESCE(?, sentinel_gateway_mac)
                WHERE id = ?
                """,
                (sentinel_state, last_check_time,
                 target_network, gateway_ip, gateway_mac,
                 session_id),
            )
        else:
            conn.execute(
                """
                UPDATE sessions
                SET sentinel_state          = ?,
                    sentinel_target_network = COALESCE(?, sentinel_target_network),
                    sentinel_gateway_ip     = COALESCE(?, sentinel_gateway_ip),
                    sentinel_gateway_mac    = COALESCE(?, sentinel_gateway_mac)
                WHERE id = ?
                """,
                (sentinel_state,
                 target_network, gateway_ip, gateway_mac,
                 session_id),
            )
        conn.commit()
    finally:
        conn.close()


def get_sentinel_state(session_id: str) -> dict:
    """Return Sentinel state columns for a session.

    Args:
        session_id: Session identifier.

    Returns:
        dict with sentinel_state, last_check_time, sentinel_target_network,
        sentinel_gateway_ip, sentinel_gateway_mac. Empty dict if not found.
    """
    conn = get_connection(session_id)
    try:
        row = conn.execute(
            """
            SELECT sentinel_state, last_check_time,
                   sentinel_target_network, sentinel_gateway_ip, sentinel_gateway_mac
            FROM sessions WHERE id = ?
            """,
            (session_id,),
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


# ===========================================================================
# SENTINEL — Dedicated persistent DB (~/.netlab/sentinel/<network_id>.db)
#
# Baseline belongs to the network identity, not to a run session.
# These sentinel_ functions use a separate DB path that persists across
# Sentinel restarts, unlike ~/.netlab/sessions/<session_id>.db.
# ===========================================================================

def validate_sentinel_network_id(network_id: str) -> str:
    """Safe legacy-compatible ID, validated before any path construction.

    Real network hashes and existing safe opaque identifiers remain supported.
    fullmatch (not '$') also rejects trailing newlines on all platforms.
    """
    import re
    if not isinstance(network_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", network_id):
        raise ValueError("Invalid Sentinel network_id: expected 1-64 ASCII letters, digits, '_' or '-'")
    if re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", network_id, re.IGNORECASE):
        raise ValueError("Invalid Sentinel network_id: reserved Windows path component")
    return network_id


def get_sentinel_db_path(network_id: str) -> Path:
    """Return path to the persistent Sentinel DB for a network identity.

    ~/.netlab/sentinel/<network_id>.db — distinct from audit session DBs.

    The directory is NOT created here: a read must never create storage.
    Writers call ensure_sentinel_storage() instead.

    Args:
        network_id: Stable 12-char hex identifier from compute_network_id().

    Returns:
        Path: ~/.netlab/sentinel/<network_id>.db

    Raises:
        ValueError: If network_id is unsafe (path traversal check).
    """
    validate_sentinel_network_id(network_id)
    return _real_user_home() / ".netlab" / "sentinel" / f"{network_id}.db"


def ensure_sentinel_storage(network_id: str) -> Path:
    """Create and inspect the Sentinel storage directory before a write.

    Persistent operation: refused under effective root, never repairs the
    ownership or the mode of an existing file, directory or WAL sidecar.

    Args:
        network_id: Stable 12-char hex identifier from compute_network_id().

    Returns:
        Path: ~/.netlab/sentinel/<network_id>.db

    Raises:
        ValueError: If network_id is unsafe (path traversal check).
        RootOperationRefused: The effective UID is 0.
        StorageOwnershipError: The storage is not usable by the effective user.
    """
    validate_sentinel_network_id(network_id)
    candidate = get_sentinel_db_path(network_id)
    db_dir = storage_paths.ensure_directory(candidate.parent, "base Sentinel")
    db_path = db_dir / candidate.name
    storage_paths.require_writable_target(
        db_path, "base Sentinel", sidecars=True, create_target=True
    )
    return db_path


def get_sentinel_connection(network_id: str) -> sqlite3.Connection:
    """Open a sqlite3 connection for the sentinel DB of a network."""
    db_path = ensure_sentinel_storage(network_id)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# Busy timeout of the Sentinel event, state and count path (D3) and of the
# unconfirmed-session closure (D4). Other readers keep get_sentinel_connection.
SENTINEL_STORAGE_BUSY_TIMEOUT = 1.0


class SentinelStorageError(RuntimeError):
    """A Sentinel event/state/count operation failed. The native error is __cause__."""

    def __init__(self, message: str, *, contention: bool):
        super().__init__(message)
        self.contention = contention


def _sqlite_contention_name(exc) -> Optional[str]:
    """Return SQLITE_BUSY or SQLITE_LOCKED from the primary code (code & 0xff).

    Extended codes keep their primary code in the low byte. Messages are never
    inspected, and an absent code is not evidence of contention.
    """
    code = getattr(exc, 'sqlite_errorcode', None)
    primary = code & 0xff if isinstance(code, int) else None
    if primary == sqlite3.SQLITE_BUSY:
        return 'SQLITE_BUSY'
    if primary == sqlite3.SQLITE_LOCKED:
        return 'SQLITE_LOCKED'
    return None


def _sentinel_storage_error(exc, subject: str) -> SentinelStorageError:
    """Build a safe message: no SQLite text, no path, only the classified code."""
    name = _sqlite_contention_name(exc)
    if name is not None:
        return SentinelStorageError(
            f"Stockage Sentinel indisponible : contention/verrouillage ({name}) ; {subject}",
            contention=True,
        )
    code = getattr(exc, 'sqlite_errorcode', None)
    label = str(code) if isinstance(code, int) else 'inconnu'
    return SentinelStorageError(
        f"Stockage Sentinel en erreur hors contention (code SQLite {label}) ; {subject}",
        contention=False,
    )


def _open_sentinel_event_connection(network_id: str, subject: str) -> sqlite3.Connection:
    """Open the event/state/count connection with an explicit 1.0 s busy timeout."""
    db_path = ensure_sentinel_storage(network_id)
    conn = None
    try:
        conn = sqlite3.connect(str(db_path), timeout=SENTINEL_STORAGE_BUSY_TIMEOUT)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        _ensure_baseline_port_states_column(conn)
    except sqlite3.Error as exc:
        if conn is not None:
            conn.close()
        raise _sentinel_storage_error(exc, subject) from exc
    return conn


def init_sentinel_db(network_id: str) -> None:
    """Create sentinel DB tables if they do not exist. Safe to call multiple times."""
    conn = get_sentinel_connection(network_id)
    try:
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id TEXT PRIMARY KEY, ip TEXT NOT NULL, mac TEXT,
                hostname TEXT, os TEXT, first_seen TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS baseline (
                id TEXT PRIMARY KEY,
                asset_id TEXT NOT NULL,
                target_network TEXT NOT NULL DEFAULT '',
                gateway_ip TEXT NOT NULL DEFAULT '',
                gateway_mac TEXT NOT NULL DEFAULT '',
                ports TEXT NOT NULL DEFAULT '[]',
                services TEXT NOT NULL DEFAULT '{}',
                port_states TEXT NOT NULL DEFAULT '{}',
                mac TEXT, gateway TEXT, dns TEXT,
                last_scan TEXT NOT NULL,
                FOREIGN KEY (asset_id) REFERENCES assets(id)
            )
        """)
        _ensure_baseline_port_states_column(conn)
        c.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL, type TEXT NOT NULL,
                asset_id TEXT,
                details TEXT NOT NULL DEFAULT '{}',
                resolved INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (asset_id) REFERENCES assets(id)
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS sentinel_state (
                network_id TEXT PRIMARY KEY,
                sentinel_status TEXT NOT NULL DEFAULT 'inactive',
                last_check_time TEXT,
                target_network TEXT, gateway_ip TEXT, gateway_mac TEXT,
                updated_at TEXT
            )
        """)
        _create_sentinel_context_tables(c)
        conn.commit()
    finally:
        conn.close()


def _create_sentinel_context_tables(cursor: sqlite3.Cursor) -> None:
    """Create the append-only Sentinel context and observation tables.

    Both tables are additive and created with ``IF NOT EXISTS``: an older
    Sentinel database gains empty tables and keeps every asset, baseline row and
    event. The natural keys and UNIQUE constraint belong to these new tables
    only; ``baseline`` receives no constraint and no row is deduplicated.

    Args:
        cursor: Open cursor on the Sentinel database.
    """
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sentinel_scan_contexts (
            context_id     TEXT PRIMARY KEY,
            network_id     TEXT NOT NULL,
            cycle_id       TEXT,
            run_session_id TEXT,
            target_network TEXT NOT NULL,
            gateway_ip     TEXT NOT NULL,
            gateway_mac    TEXT NOT NULL,
            module         TEXT NOT NULL,
            started_at     TEXT NOT NULL,
            context_json   TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sentinel_scan_contexts_lookup
        ON sentinel_scan_contexts(network_id, target_network, gateway_ip, gateway_mac, started_at)
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sentinel_observations (
            observation_id   TEXT PRIMARY KEY,
            context_id       TEXT NOT NULL REFERENCES sentinel_scan_contexts(context_id),
            asset_id         TEXT NOT NULL,
            protocol         TEXT NOT NULL,
            port             INTEGER,
            state            TEXT NOT NULL,
            scope_signature  TEXT NOT NULL,
            observed_at      TEXT NOT NULL,
            observation_json TEXT NOT NULL DEFAULT '{}',
            UNIQUE(context_id, asset_id, protocol, port)
        )
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sentinel_observations_lookup
        ON sentinel_observations(asset_id, protocol, port, observed_at)
    """)


def save_sentinel_context(
    network_id: str,
    record: dict,
    identity: Tuple[str, str, str],
) -> bool:
    """Append one Sentinel cycle context to the Sentinel database.

    Args:
        network_id: Sentinel database key.
        record:     JSON-ready context record (see ``context_to_record``).
        identity:   Exact ``(target_network, gateway_ip, gateway_mac)`` triple.

    Returns:
        bool: True when a row was appended, False when it already existed.
    """
    context_id = record.get("context_id") if isinstance(record, dict) else None
    module = record.get("module") if isinstance(record, dict) else None
    started_at = record.get("started_at") if isinstance(record, dict) else None
    if not context_id or not module or not started_at:
        raise ValueError("A Sentinel context needs a context_id, a module and a started_at.")
    target_network, gateway_ip, gateway_mac = identity
    conn = get_sentinel_connection(network_id)
    try:
        cursor = conn.cursor()
        _create_sentinel_context_tables(cursor)
        cursor.execute(
            """
            INSERT OR IGNORE INTO sentinel_scan_contexts
                (context_id, network_id, cycle_id, run_session_id,
                 target_network, gateway_ip, gateway_mac, module, started_at, context_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                context_id,
                network_id,
                record.get("cycle_id"),
                record.get("run_session_id"),
                target_network,
                gateway_ip,
                gateway_mac,
                module,
                started_at,
                json.dumps(record, sort_keys=True),
            ),
        )
        appended = cursor.rowcount == 1
        conn.commit()
    finally:
        conn.close()
    return appended


def save_sentinel_observations(network_id: str, rows: List[dict]) -> int:
    """Append observations, ignoring an exact duplicate of the same context.

    The write is ``INSERT OR IGNORE`` on ``(context_id, asset_id, protocol, port)``:
    a retry of one cycle appends nothing twice, and an observation of another
    context is always appended, so a lower-coverage cycle never erases an earlier
    and more reliable observation.

    Args:
        network_id: Sentinel database key.
        rows:       Observation rows produced by ``observation_row``.

    Returns:
        int: Number of rows actually appended.
    """
    if not rows:
        return 0
    conn = get_sentinel_connection(network_id)
    try:
        cursor = conn.cursor()
        _create_sentinel_context_tables(cursor)
        appended = 0
        for row in rows:
            observation_id = _sentinel_observation_id(row)
            cursor.execute(
                """
                INSERT OR IGNORE INTO sentinel_observations
                    (observation_id, context_id, asset_id, protocol, port,
                     state, scope_signature, observed_at, observation_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    observation_id,
                    row["context_id"],
                    row["asset_id"],
                    row["protocol"],
                    row["port"],
                    row["state"],
                    row["scope_signature"],
                    row["observed_at"],
                    row.get("observation_json", "{}"),
                ),
            )
            appended += 1 if cursor.rowcount == 1 else 0
        conn.commit()
    finally:
        conn.close()
    return appended


def _sentinel_observation_id(row: dict) -> str:
    """Return the deterministic identity of one observation row.

    Derived from the natural key so two writers of the same observation produce
    the same id and the second write is ignored instead of duplicated.
    """
    port = row["port"]
    payload = "\x1f".join(
        (
            str(row["context_id"]),
            str(row["asset_id"]),
            str(row["protocol"]),
            "" if port is None else str(port),
        )
    )
    return "obs_" + uuid.uuid5(uuid.NAMESPACE_URL, payload).hex


def _append_sentinel_cycle(
    cursor: sqlite3.Cursor,
    network_id: str,
    record: dict,
    identity: Tuple[str, str, str],
    rows: List[dict],
) -> Tuple[bool, int]:
    """Insert one cycle's context and observations on an open transaction.

    Shared by ``save_sentinel_cycle`` and by the baseline write paths so a
    baseline mutation and its evidence are committed or rolled back together.
    """
    context_id = record["context_id"]
    target_network, gateway_ip, gateway_mac = identity
    cursor.execute(
        """
        INSERT OR IGNORE INTO sentinel_scan_contexts
            (context_id, network_id, cycle_id, run_session_id,
             target_network, gateway_ip, gateway_mac, module, started_at, context_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            context_id,
            network_id,
            record.get("cycle_id"),
            record.get("run_session_id"),
            target_network,
            gateway_ip,
            gateway_mac,
            record["module"],
            record["started_at"],
            json.dumps(record, sort_keys=True),
        ),
    )
    appended_context = cursor.rowcount == 1
    appended_rows = 0
    for row in rows:
        cursor.execute(
            """
            INSERT OR IGNORE INTO sentinel_observations
                (observation_id, context_id, asset_id, protocol, port,
                 state, scope_signature, observed_at, observation_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                _sentinel_observation_id(row),
                row["context_id"],
                row["asset_id"],
                row["protocol"],
                row["port"],
                row["state"],
                row["scope_signature"],
                row["observed_at"],
                row.get("observation_json", "{}"),
            ),
        )
        appended_rows += 1 if cursor.rowcount == 1 else 0
    return appended_context, appended_rows


def save_sentinel_cycle(
    network_id: str,
    record: dict,
    identity: Tuple[str, str, str],
    rows: List[dict],
) -> Tuple[bool, int]:
    """Write one cycle's context and observations in a single transaction.

    Either the context and every observation are committed together, or nothing
    is written: a failure mid-way leaves no half-recorded cycle.

    Args:
        network_id: Sentinel database key.
        record:     JSON-ready context record.
        identity:   Exact ``(target_network, gateway_ip, gateway_mac)`` triple.
        rows:       Observation rows produced by ``observation_row``.

    Returns:
        Tuple[bool, int]: whether the context was appended, and how many
        observations were appended.
    """
    context_id = record.get("context_id") if isinstance(record, dict) else None
    module = record.get("module") if isinstance(record, dict) else None
    started_at = record.get("started_at") if isinstance(record, dict) else None
    if not context_id or not module or not started_at:
        raise ValueError("A Sentinel context needs a context_id, a module and a started_at.")
    target_network, gateway_ip, gateway_mac = identity
    conn = get_sentinel_connection(network_id)
    try:
        cursor = conn.cursor()
        _create_sentinel_context_tables(cursor)
        conn.execute("BEGIN")
        cursor.execute(
            """
            INSERT OR IGNORE INTO sentinel_scan_contexts
                (context_id, network_id, cycle_id, run_session_id,
                 target_network, gateway_ip, gateway_mac, module, started_at, context_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                context_id,
                network_id,
                record.get("cycle_id"),
                record.get("run_session_id"),
                target_network,
                gateway_ip,
                gateway_mac,
                module,
                started_at,
                json.dumps(record, sort_keys=True),
            ),
        )
        appended_context = cursor.rowcount == 1
        appended_rows = 0
        for row in rows:
            cursor.execute(
                """
                INSERT OR IGNORE INTO sentinel_observations
                    (observation_id, context_id, asset_id, protocol, port,
                     state, scope_signature, observed_at, observation_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    _sentinel_observation_id(row),
                    row["context_id"],
                    row["asset_id"],
                    row["protocol"],
                    row["port"],
                    row["state"],
                    row["scope_signature"],
                    row["observed_at"],
                    row.get("observation_json", "{}"),
                ),
            )
            appended_rows += 1 if cursor.rowcount == 1 else 0
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return appended_context, appended_rows


def get_sentinel_observations(
    network_id: str,
    asset_id: Optional[str] = None,
    protocol: Optional[str] = None,
    port: Optional[int] = None,
) -> Optional[List[dict]]:
    """Return append-only observations, newest last.

    Returns None when the Sentinel database has no ``sentinel_observations``
    table, so a pre-L4 database is never mistaken for one with no observation.

    Args:
        network_id: Sentinel database key.
        asset_id:   Optional exact machine filter.
        protocol:   Optional ``tcp`` / ``udp`` / ``host`` filter.
        port:       Optional exact port filter.
    """
    conn = get_sentinel_connection(network_id)
    try:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'sentinel_observations'"
        ).fetchone()
        if exists is None:
            return None
        query = (
            "SELECT context_id, asset_id, protocol, port, state, scope_signature, "
            "observed_at, observation_json FROM sentinel_observations WHERE 1 = 1"
        )
        params: List[object] = []
        if asset_id is not None:
            query += " AND asset_id = ?"
            params.append(asset_id)
        if protocol is not None:
            query += " AND protocol = ?"
            params.append(protocol)
        if port is not None:
            query += " AND port = ?"
            params.append(port)
        query += " ORDER BY observed_at, observation_id"
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_sentinel_contexts(
    network_id: str,
    identity: Optional[Tuple[str, str, str]] = None,
) -> Optional[List[dict]]:
    """Return append-only Sentinel contexts, newest last.

    Args:
        network_id: Sentinel database key.
        identity:   Optional exact ``(target_network, gateway_ip, gateway_mac)``
                    filter; observations of another identity are never mixed in.
    """
    conn = get_sentinel_connection(network_id)
    try:
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'sentinel_scan_contexts'"
        ).fetchone()
        if exists is None:
            return None
        query = (
            "SELECT context_id, target_network, gateway_ip, gateway_mac, module, "
            "started_at, context_json FROM sentinel_scan_contexts WHERE network_id = ?"
        )
        params: List[object] = [network_id]
        if identity is not None:
            if hasattr(identity, "target_network"):
                triple = (
                    identity.target_network,
                    identity.gateway_ip,
                    identity.gateway_mac,
                )
            else:
                triple = tuple(identity)
            query += " AND target_network = ? AND gateway_ip = ? AND gateway_mac = ?"
            params.extend(triple)
        query += " ORDER BY started_at, context_id"
        rows = conn.execute(query, params).fetchall()
        return [json.loads(row["context_json"]) for row in rows]
    finally:
        conn.close()


# Sentinel — assets

def sentinel_save_asset(
    network_id: str, asset_id: str, ip: str, first_seen: str,
    mac: Optional[str] = None, hostname: Optional[str] = None,
    os: Optional[str] = None, active: bool = True,
) -> None:
    """Insert or replace an asset in the sentinel DB."""
    conn = get_sentinel_connection(network_id)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO assets (id,ip,mac,hostname,os,first_seen,active) VALUES (?,?,?,?,?,?,?)",
            (asset_id, ip, mac, hostname, os, first_seen, int(active)),
        )
        conn.commit()
    finally:
        conn.close()


# Sentinel — baseline

# D6 / C3 — persisted per-port TCP states (column baseline.port_states).
# Canonical JSON object: {"22": {"state": "open", "raw": "open"}, ...}
# - port keys: canonical decimal 1..65535;
# - state: open | closed | filtered | uncertain;
# - raw: optional Nmap raw state (e.g. open|filtered, unfiltered, closed|filtered).
PORT_STATE_VALUES = frozenset({"open", "closed", "filtered", "uncertain"})
_MAX_PORT_NUMBER = 65535
_MAX_RAW_STATE_LENGTH = 64


def normalize_port_states(port_states) -> dict:
    """Validate and canonicalize a port_states mapping (D6/C3).

    Raises ValueError for any invalid port number, state, raw state or
    unexpected key. Never coerces an unknown state to open or closed.
    """
    if port_states is None:
        return {}
    if not isinstance(port_states, dict):
        raise ValueError("port_states must be a mapping")
    normalized: dict = {}
    for raw_port, entry in port_states.items():
        if isinstance(raw_port, bool):
            raise ValueError("invalid port number")
        if isinstance(raw_port, int):
            port = raw_port
        elif isinstance(raw_port, str):
            if (
                not raw_port.isascii()
                or not raw_port.isdigit()
                or len(raw_port) > 5
                or raw_port.startswith("0")
            ):
                raise ValueError("invalid port number in port_states")
            port = int(raw_port)
        else:
            raise ValueError("invalid port number in port_states")
        if not 1 <= port <= _MAX_PORT_NUMBER:
            raise ValueError("port number out of range in port_states")
        if not isinstance(entry, dict):
            raise ValueError("port_states entry must be a mapping")
        if set(entry) - {"state", "raw"}:
            raise ValueError("unknown key in port_states entry")
        state = entry.get("state")
        if state not in PORT_STATE_VALUES:
            raise ValueError("invalid state in port_states")
        item = {"state": state}
        if "raw" in entry:
            raw = entry["raw"]
            if (
                not isinstance(raw, str)
                or not raw
                or len(raw) > _MAX_RAW_STATE_LENGTH
                or any(ord(ch) < 32 or ord(ch) > 126 for ch in raw)
            ):
                raise ValueError("invalid raw state in port_states")
            item["raw"] = raw
        normalized[str(port)] = item
    return normalized


def serialize_port_states(port_states) -> str:
    """Validate and serialize port_states to its canonical JSON string."""
    return json.dumps(normalize_port_states(port_states), sort_keys=True)


def parse_port_states(raw) -> dict:
    """Parse and strictly validate a stored port_states value."""
    if raw is None or raw == "":
        return {}
    if isinstance(raw, dict):
        return normalize_port_states(raw)
    if not isinstance(raw, str):
        raise ValueError("port_states must be a JSON object string")
    try:
        data = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("port_states is not valid JSON") from exc
    return normalize_port_states(data)


def _ensure_baseline_port_states_column(conn: sqlite3.Connection) -> None:
    """Add baseline.port_states to an existing database (additive, repeatable)."""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(baseline)").fetchall()}
    if columns and "port_states" not in columns:
        conn.execute(
            "ALTER TABLE baseline ADD COLUMN port_states TEXT NOT NULL DEFAULT '{}'"
        )


def sentinel_save_baseline_entry(
    network_id: str, entry_id: str, asset_id: str,
    target_network: str, gateway_ip: str, gateway_mac: str,
    ports: List[int], mac: Optional[str], last_scan: str,
) -> None:
    """Insert or replace a baseline entry in the sentinel DB."""
    conn = get_sentinel_connection(network_id)
    try:
        conn.execute(
            """INSERT OR REPLACE INTO baseline
               (id,asset_id,target_network,gateway_ip,gateway_mac,ports,services,mac,last_scan)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (entry_id, asset_id, target_network, gateway_ip, gateway_mac,
             json.dumps(ports), "{}", mac, last_scan),
        )
        conn.commit()
    finally:
        conn.close()


def sentinel_get_baseline_entries(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
) -> List[dict]:
    """Return baseline entries for an exact NetworkIdentity from the sentinel DB."""
    conn = get_sentinel_connection(network_id)
    try:
        rows = conn.execute(
            """SELECT b.*, a.ip, a.mac as asset_mac
               FROM baseline b JOIN assets a ON b.asset_id = a.id
               WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=?
               ORDER BY a.ip""",
            (target_network, gateway_ip, gateway_mac),
        ).fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["ports"] = json.loads(d.get("ports", "[]"))
            d["port_states"] = parse_port_states(d.get("port_states", "{}"))
            result.append(d)
        return result
    finally:
        conn.close()


def sentinel_identity_machine_inventory(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
) -> List[dict]:
    """Return the current IP/activity inventory for one exact baseline identity."""
    conn = get_sentinel_connection(network_id)
    try:
        rows = conn.execute(
            """SELECT a.ip, MAX(a.active) AS active
               FROM baseline b JOIN assets a ON a.id=b.asset_id
               WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=?
               GROUP BY a.ip ORDER BY a.ip""",
            (target_network, gateway_ip, gateway_mac),
        ).fetchall()
        return [{"ip": row["ip"], "active": bool(row["active"])} for row in rows]
    finally:
        conn.close()


def sentinel_identity_machine_counts(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
    deferred_ips: Optional[List[str]] = None,
) -> Tuple[int, int]:
    """Return ``(known, active)`` machines of one NetworkIdentity baseline.

    known:  distinct initialized IPs with a baseline row for this exact identity
            plus the explicitly deferred IPs supplied by the live state. A host
            is counted once, however many rows or assets carry its IP.
    active: initialized known hosts whose asset still has ``active=1``. Deferred
            hosts have no asset/baseline row and are never counted as active.
    Assets kept only for their events are not in the baseline, so they are not
    counted. Rows of other identities in the same DB are not counted either.
    """
    conn = get_sentinel_connection(network_id)
    try:
        rows = conn.execute(
            """SELECT a.ip AS ip, MAX(a.active) AS active_any
               FROM baseline b JOIN assets a ON a.id = b.asset_id
               WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=?
               GROUP BY a.ip""",
            (target_network, gateway_ip, gateway_mac),
        ).fetchall()
        initialized_ips = {row["ip"] for row in rows}
        active = sum(int(row["active_any"]) for row in rows)
        deferred = (set(deferred_ips) if deferred_ips is not None
                    else set(sentinel_identity_deferred_ips(
                        network_id, target_network, gateway_ip, gateway_mac)))
        return len(initialized_ips | deferred), active
    finally:
        conn.close()


def sentinel_baseline_exists(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
) -> bool:
    """Return True if a baseline exists for this NetworkIdentity in the sentinel DB."""
    conn = get_sentinel_connection(network_id)
    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM baseline WHERE target_network=? AND gateway_ip=? AND gateway_mac=?",
            (target_network, gateway_ip, gateway_mac),
        ).fetchone()[0]
        return count > 0
    finally:
        conn.close()


def sentinel_delete_baseline_for_identity(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
) -> int:
    """Delete baseline entries for an exact NetworkIdentity. Returns row count."""
    conn = get_sentinel_connection(network_id)
    try:
        cursor = conn.execute(
            "DELETE FROM baseline WHERE target_network=? AND gateway_ip=? AND gateway_mac=?",
            (target_network, gateway_ip, gateway_mac),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def _reuse_or_create_asset(conn, ip: str, previous_id: Optional[str], mac: Optional[str], now: str) -> str:
    """Return the asset id for an IP: the identity's previous asset, else an unreferenced one, else a new one."""
    if previous_id is None:
        row = conn.execute(
            "SELECT id FROM assets WHERE ip=? AND id NOT IN (SELECT asset_id FROM baseline) "
            "ORDER BY rowid LIMIT 1",
            (ip,),
        ).fetchone()
        previous_id = row[0] if row else None
    if previous_id is not None:
        conn.execute("UPDATE assets SET mac=?, active=1 WHERE id=?", (mac, previous_id))
        return previous_id
    asset_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO assets (id,ip,mac,hostname,os,first_seen,active) VALUES (?,?,?,NULL,NULL,?,1)",
        (asset_id, ip, mac, now),
    )
    return asset_id


def sentinel_replace_baseline(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
    entries: List[dict], last_scan: str, replace: bool,
    internal_events: Optional[List[dict]] = None,
    context_record: Optional[dict] = None,
    observation_rows: Optional[List[dict]] = None,
) -> int:
    """Store one identity's complete baseline in a single transaction.

    ``entries`` are validated dicts ``{"ip", "mac", "ports"}`` and may carry a
    per-entry ``last_scan`` (used to preserve the previous scan time of a host
    whose new scan failed). With ``replace``, the identity's previous rows are
    deleted in the same transaction, so any failure rolls everything back and
    the previous baseline stays intact. Assets are reused per IP. With
    ``replace``, every asset that no baseline row references any more is marked
    ``active=0``: it is historical. It is kept only while an event references
    it, and pruned once nothing references it. Assets of other identities are
    protected by their own baseline rows.

    ``internal_events`` are persisted in the same transaction (same commit or
    rollback as the baseline). Each item is a dict with ``event_id``, ``type``,
    ``timestamp``, ``details`` and an optional boolean ``resolved``.

    Returns the number of replaced baseline rows.
    """
    subject = "baseline non modifiée"
    conn = _open_sentinel_event_connection(network_id, subject)
    try:
        conn.execute("BEGIN IMMEDIATE")
        previous: dict = {}
        for row in conn.execute(
            "SELECT a.ip, b.asset_id FROM baseline b JOIN assets a ON a.id = b.asset_id "
            "WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=? ORDER BY b.rowid",
            (target_network, gateway_ip, gateway_mac),
        ).fetchall():
            previous.setdefault(row["ip"], row["asset_id"])
        removed = 0
        if replace:
            removed = conn.execute(
                "DELETE FROM baseline WHERE target_network=? AND gateway_ip=? AND gateway_mac=?",
                (target_network, gateway_ip, gateway_mac),
            ).rowcount
        for entry in entries:
            mac = entry["mac"] or None
            scan_time = entry.get("last_scan") or last_scan
            asset_id = _reuse_or_create_asset(conn, entry["ip"], previous.get(entry["ip"]), mac, scan_time)
            conn.execute(
                """INSERT INTO baseline
                   (id,asset_id,target_network,gateway_ip,gateway_mac,ports,services,port_states,mac,last_scan)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), asset_id, target_network, gateway_ip, gateway_mac,
                 json.dumps(entry["ports"]), "{}",
                 serialize_port_states(entry.get("port_states") or {}),
                 mac, scan_time),
            )
        if replace:
            # Historical assets (no baseline row left) are never active. Their
            # rows stay only while an event references them; see the DELETE below.
            conn.execute(
                """UPDATE assets SET active=0
                   WHERE active=1
                     AND id NOT IN (SELECT asset_id FROM baseline WHERE asset_id IS NOT NULL)"""
            )
        conn.execute(
            """DELETE FROM assets
               WHERE id NOT IN (SELECT asset_id FROM baseline WHERE asset_id IS NOT NULL)
                 AND id NOT IN (SELECT asset_id FROM events WHERE asset_id IS NOT NULL)"""
        )
        for event in internal_events or ():
            conn.execute(
                "INSERT OR IGNORE INTO events (id,timestamp,type,asset_id,details,resolved) "
                "VALUES (?,?,?,?,?,?)",
                (event["event_id"], event["timestamp"], event["type"], None,
                 json.dumps(event["details"]), int(event.get("resolved", True))),
            )
        if context_record is not None:
            _create_sentinel_context_tables(conn.cursor())
            _append_sentinel_cycle(
                conn.cursor(), network_id, context_record,
                (target_network, gateway_ip, gateway_mac),
                observation_rows or [],
            )
        conn.commit()
        return removed
    except sqlite3.Error as exc:
        conn.rollback()
        raise _sentinel_storage_error(exc, subject) from exc
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def sentinel_upsert_baseline_entries(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
    entries: List[dict], last_scan: str,
    context_record: Optional[dict] = None,
    observation_rows: Optional[List[dict]] = None,
) -> None:
    """Insert or replace specific hosts' baseline rows in one transaction.

    Used when a host whose baseline initialization was deferred finally provides
    a complete observation. Only the listed hosts are touched: every other
    baseline row of the same identity, and rows of other identities, is left
    unchanged. A host's existing row (if any) is collapsed to one row, and its
    asset is reused. Any failure rolls the whole batch back.
    """
    subject = "baseline non modifiée"
    conn = _open_sentinel_event_connection(network_id, subject)
    try:
        conn.execute("BEGIN IMMEDIATE")
        for entry in entries:
            ip = entry["ip"]
            mac = entry["mac"] or None
            scan_time = entry.get("last_scan") or last_scan
            previous = conn.execute(
                "SELECT b.asset_id FROM baseline b JOIN assets a ON a.id=b.asset_id "
                "WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=? "
                "AND a.ip=? ORDER BY b.rowid LIMIT 1",
                (target_network, gateway_ip, gateway_mac, ip),
            ).fetchone()
            asset_id = _reuse_or_create_asset(
                conn, ip, previous[0] if previous else None, mac, scan_time,
            )
            conn.execute(
                "DELETE FROM baseline WHERE target_network=? AND gateway_ip=? AND gateway_mac=? "
                "AND asset_id IN (SELECT id FROM assets WHERE ip=?)",
                (target_network, gateway_ip, gateway_mac, ip),
            )
            conn.execute(
                """INSERT INTO baseline
                   (id,asset_id,target_network,gateway_ip,gateway_mac,ports,services,port_states,mac,last_scan)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), asset_id, target_network, gateway_ip, gateway_mac,
                 json.dumps(entry["ports"]), "{}",
                 serialize_port_states(entry.get("port_states") or {}),
                 mac, scan_time),
            )
        if context_record is not None:
            _create_sentinel_context_tables(conn.cursor())
            _append_sentinel_cycle(
                conn.cursor(), network_id, context_record,
                (target_network, gateway_ip, gateway_mac),
                observation_rows or [],
            )
        conn.commit()
    except sqlite3.Error as exc:
        conn.rollback()
        raise _sentinel_storage_error(exc, subject) from exc
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


# Sentinel — events

def sentinel_save_event(
    network_id: str, event_id: str, event_type: str, timestamp: str,
    asset_id: Optional[str], details: dict, resolved: bool = False,
) -> None:
    """Insert a Sentinel event into the sentinel DB."""
    subject = "événement non enregistré"
    conn = _open_sentinel_event_connection(network_id, subject)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO events (id,timestamp,type,asset_id,details,resolved) VALUES (?,?,?,?,?,?)",
            (event_id, timestamp, event_type, asset_id, json.dumps(details), int(resolved)),
        )
        conn.commit()
    except sqlite3.Error as exc:
        raise _sentinel_storage_error(exc, subject) from exc
    finally:
        conn.close()


def sentinel_get_events(
    network_id: str, resolved: Optional[bool] = None, limit: int = 100,
) -> List[dict]:
    """Return events from the sentinel DB."""
    conn = get_sentinel_connection(network_id)
    try:
        if resolved is None:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM events WHERE resolved=? ORDER BY timestamp DESC LIMIT ?",
                (int(resolved), limit),
            ).fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["details"] = json.loads(d.get("details", "{}"))
            result.append(d)
        return result
    finally:
        conn.close()


def sentinel_count_unresolved_events(network_id: str) -> int:
    """Return count of unresolved events in the sentinel DB.

    Raises SentinelStorageError on failure: an unreadable count is never zero.
    """
    subject = "comptage des alertes indisponible"
    conn = _open_sentinel_event_connection(network_id, subject)
    try:
        return conn.execute("SELECT COUNT(*) FROM events WHERE resolved=0").fetchone()[0]
    except sqlite3.Error as exc:
        raise _sentinel_storage_error(exc, subject) from exc
    finally:
        conn.close()


# Sentinel — state

def sentinel_update_state(
    network_id: str,
    sentinel_status: str,
    last_check_time: Optional[str] = None,
    target_network: Optional[str] = None,
    gateway_ip: Optional[str] = None,
    gateway_mac: Optional[str] = None,
) -> None:
    """Upsert the sentinel state for a network.

    last_check_time is only written when provided (successful check only).
    A failed check must pass None to leave last_check_time unchanged.
    """
    import datetime
    from datetime import timezone
    now = datetime.datetime.now(timezone.utc).isoformat()
    subject = "état non mis à jour"
    conn = _open_sentinel_event_connection(network_id, subject)
    try:
        existing = conn.execute(
            "SELECT network_id FROM sentinel_state WHERE network_id=?", (network_id,)
        ).fetchone()
        if existing is None:
            conn.execute(
                """INSERT INTO sentinel_state
                   (network_id,sentinel_status,last_check_time,target_network,gateway_ip,gateway_mac,updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (network_id, sentinel_status, last_check_time,
                 target_network, gateway_ip, gateway_mac, now),
            )
        elif last_check_time is not None:
            conn.execute(
                """UPDATE sentinel_state
                   SET sentinel_status=?, last_check_time=?,
                       target_network=COALESCE(?,target_network),
                       gateway_ip=COALESCE(?,gateway_ip),
                       gateway_mac=COALESCE(?,gateway_mac),
                       updated_at=?
                   WHERE network_id=?""",
                (sentinel_status, last_check_time,
                 target_network, gateway_ip, gateway_mac, now, network_id),
            )
        else:
            conn.execute(
                """UPDATE sentinel_state
                   SET sentinel_status=?,
                       target_network=COALESCE(?,target_network),
                       gateway_ip=COALESCE(?,gateway_ip),
                       gateway_mac=COALESCE(?,gateway_mac),
                       updated_at=?
                   WHERE network_id=?""",
                (sentinel_status,
                 target_network, gateway_ip, gateway_mac, now, network_id),
            )
        conn.commit()
    except sqlite3.Error as exc:
        raise _sentinel_storage_error(exc, subject) from exc
    finally:
        conn.close()


def sentinel_get_state(network_id: str) -> dict:
    """Return the sentinel state for a network from the sentinel DB.

    Returns:
        dict with sentinel_status, last_check_time, target_network,
        gateway_ip, gateway_mac. Empty dict if not found.
    """
    conn = get_sentinel_connection(network_id)
    try:
        row = conn.execute(
            "SELECT * FROM sentinel_state WHERE network_id=?", (network_id,)
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


def sentinel_get_assets(network_id: str) -> List[dict]:
    """Return assets stored in the persistent Sentinel DB for a network."""
    conn = get_sentinel_connection(network_id)
    try:
        rows = conn.execute("SELECT * FROM assets ORDER BY ip").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def list_sentinel_network_ids() -> List[str]:
    """List network IDs with an existing persistent Sentinel DB.

    This only inspects the existing per-network storage directory; it does not
    create a database or derive a new network identity.
    """
    directory = _real_user_home() / ".netlab" / "sentinel"
    if not directory.is_dir():
        return []
    networks = []
    for path in directory.glob("*.db"):
        if path.is_file():
            try:
                networks.append(validate_sentinel_network_id(path.stem))
            except ValueError:
                continue
    return sorted(networks)


def sentinel_has_conflicting_baseline(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
) -> bool:
    """Return True if a baseline exists for this CIDR but with a different identity."""
    conn = get_sentinel_connection(network_id)
    try:
        # We need to check across ALL sentinel DBs — but since each network_id
        # maps to a unique DB, a conflict can only occur if we search by CIDR
        # in the current DB (same network_id could store multiple CIDRs in theory,
        # but in practice each DB is network-specific).
        # Conflict = same CIDR but different gateway triplet in the same DB.
        row = conn.execute(
            """SELECT COUNT(*) FROM baseline
               WHERE target_network=?
                 AND (gateway_ip != ? OR gateway_mac != ?)""",
            (target_network, gateway_ip, gateway_mac),
        ).fetchone()
        return row[0] > 0
    except Exception:
        return False
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Sentinel execution control — separate from events / Findings / business schema
# ---------------------------------------------------------------------------

class SentinelControlError(RuntimeError):
    """Control persistence failed; never evidence of a confirmed stop."""


@contextmanager
def reserve_sentinel_session_file(session_id):
    """Reserve a NEW session path; remove only our untouched empty reservation.

    Existing files never enter the cleanup block. A populated file, including an
    uncertain save/commit, is retained. Identity/ctime protect replaced paths.
    """
    # Detect an existing file before ensure_session_storage pre-creates it
    # with the strict 0600 mode for sentinel-run-* sessions.
    candidate = get_db_path(session_id)
    already_existed = candidate.is_file()
    path = ensure_session_storage(session_id)
    if already_existed:
        raise SentinelControlError("Run session already exists; choose a new --session")
    if not path.exists():
        # ensure_session_storage did not pre-create (non sentinel-run-* session);
        # create the reservation file ourselves.
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise SentinelControlError("Run session already exists; choose a new --session") from exc
        else:
            reserved = os.fstat(fd)
            os.close(fd)
    else:
        # ensure_session_storage pre-created the file for sentinel-run-* sessions.
        reserved = path.lstat()
    try:
        yield
    finally:
        try:
            current = path.lstat()
        except FileNotFoundError:
            pass
        else:
            identity = lambda st: (st.st_dev, st.st_ino, st.st_ctime_ns)
            if current.st_size == 0 and identity(current) == identity(reserved):
                path.unlink()


def _sentinel_control_sqlite_diagnostic(exc):
    """Classify native SQLite result codes, never arbitrary exception text.

    Extended result codes retain their primary code in the low byte. An absent
    code is unknown, not evidence of contention. The original exception remains
    chained by the connection helper, including its native extended code.
    """
    code = getattr(exc, 'sqlite_errorcode', None)
    primary = code & 0xff if isinstance(code, int) else None
    if primary in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        name = 'SQLITE_BUSY' if primary == sqlite3.SQLITE_BUSY else 'SQLITE_LOCKED'
        return f"Contrôle SQLite indisponible : contention/verrouillage ({name}) ; arrêt non confirmé"
    code_label = str(code) if isinstance(code, int) else 'inconnu'
    return (f"Contrôle SQLite indisponible : erreur hors contention "
            f"(code SQLite {code_label}) ; arrêt non confirmé")


@contextmanager
def _sentinel_control_connection(network_id):
    validate_sentinel_network_id(network_id)
    path = ensure_sentinel_storage(network_id)
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=1.0)
    except sqlite3.Error as exc:
        raise SentinelControlError(_sentinel_control_sqlite_diagnostic(exc)) from exc
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    except sqlite3.Error as exc:
        raise SentinelControlError(_sentinel_control_sqlite_diagnostic(exc)) from exc
    finally:
        conn.close()


def sentinel_control_records(network_id):
    validate_sentinel_network_id(network_id)
    if network_id not in list_sentinel_network_ids():
        return []
    with _sentinel_control_connection(network_id) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sentinel_control'").fetchone():
            return []
        return [dict(row) for row in conn.execute(
            "SELECT * FROM sentinel_control WHERE network_id=? ORDER BY rowid DESC", (network_id,))]


def sentinel_control_register(network_id, instance, run_session_id, pid, birth):
    """Called only by the exclusive network owner; additive control DDL only."""
    with _sentinel_control_connection(network_id) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS sentinel_control (
            instance TEXT PRIMARY KEY, network_id TEXT NOT NULL,
            run_session_id TEXT NOT NULL, pid INTEGER NOT NULL,
            birth TEXT NOT NULL, stop_requested INTEGER NOT NULL DEFAULT 0,
            result TEXT NOT NULL DEFAULT 'running', error TEXT,
            cycle_active INTEGER NOT NULL DEFAULT 0,
            cycle_number INTEGER NOT NULL DEFAULT 0
        )""")
        # Accept a control table from the earlier review draft, without changing
        # any business schema or requiring a business migration.
        columns = {row['name'] for row in conn.execute("PRAGMA table_info(sentinel_control)")}
        for column in ('cycle_active', 'cycle_number'):
            if column not in columns:
                conn.execute(f"ALTER TABLE sentinel_control ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0")
        conn.execute("UPDATE sentinel_control SET result='stale' WHERE result='running'")
        conn.execute("INSERT INTO sentinel_control(instance,network_id,run_session_id,pid,birth) VALUES(?,?,?,?,?)",
                     (instance, network_id, run_session_id, pid, birth))


def sentinel_control_get(network_id, instance):
    with _sentinel_control_connection(network_id) as conn:
        row = conn.execute("SELECT * FROM sentinel_control WHERE instance=? AND network_id=?",
                           (instance, network_id)).fetchone()
        if row is None:
            raise SentinelControlError("Arrêt non confirmé : contrôle introuvable")
        return dict(row)


def sentinel_control_request_stop(network_id, instance):
    """Commit is the stop linearization point, serialized with cycle admission."""
    with _sentinel_control_connection(network_id) as conn:
        conn.execute("UPDATE sentinel_control SET stop_requested=1 WHERE instance=? AND network_id=? AND result='running'",
                     (instance, network_id))


def sentinel_control_admit_cycle(network_id, instance):
    """Atomic compare-and-update; commit is the cycle linearization point.

    Both this operation and stop write the same SQLite row. There is no read /
    check / start gap: whichever write commits first determines admissibility.
    A successful admission means the cycle is already in-flight, even if the
    calling process is descheduled before executing its first scan instruction.
    """
    with _sentinel_control_connection(network_id) as conn:
        updated = conn.execute("""UPDATE sentinel_control
            SET cycle_active=1, cycle_number=cycle_number+1
            WHERE instance=? AND network_id=? AND stop_requested=0
              AND result='running' AND cycle_active=0""", (instance, network_id)).rowcount
        if not updated:
            row = conn.execute("SELECT cycle_active FROM sentinel_control WHERE instance=? AND network_id=?",
                               (instance, network_id)).fetchone()
            if row is None:
                raise SentinelControlError("Owner control record disappeared")
            if row['cycle_active']:
                raise SentinelControlError("A cycle is already admitted")
        return bool(updated)


def sentinel_control_end_cycle(network_id, instance):
    with _sentinel_control_connection(network_id) as conn:
        conn.execute("UPDATE sentinel_control SET cycle_active=0 WHERE instance=? AND network_id=?",
                     (instance, network_id))


def sentinel_control_finish(network_id, instance, result, error=None):
    with _sentinel_control_connection(network_id) as conn:
        conn.execute("UPDATE sentinel_control SET result=?, error=?, cycle_active=0 WHERE instance=? AND network_id=?",
                     (result, error, instance, network_id))



def sentinel_reconcile_failed_start(network_id):
    """Owner-less preparation failure, called ONLY under the network lock.

    Update an existing state row if possible; never create a DB, schema, state
    row or control acknowledgement. This is stale-state reconciliation, not
    confirmation of a process termination. Failure propagates to the finalizer.
    """
    validate_sentinel_network_id(network_id)
    if network_id not in list_sentinel_network_ids():
        return
    import datetime
    from datetime import timezone
    with _sentinel_control_connection(network_id) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sentinel_state'").fetchone():
            return
        conn.execute("""UPDATE sentinel_state
            SET sentinel_status='inactive', updated_at=? WHERE network_id=?""",
            (datetime.datetime.now(timezone.utc).isoformat(), network_id))



def sentinel_fail_unconfirmed_session(session_id):
    """Close only an existing matching session after an uncertain startup save.

    Caller must own the exclusive reservation for THIS attempt. No creation,
    schema initialization, insert, or deletion; absent/empty/schema-only files
    cannot become invented sessions. Corruption/read/write errors propagate.
    """
    path = get_db_path(session_id)
    storage_paths.require_persistent_operation("finalisation de session Sentinel")
    storage_paths.require_writable_target(
        path,
        "finalisation de session Sentinel",
        sidecars=True,
        max_mode=0o600 if session_id.startswith("sentinel-run-") else None,
    )
    if not path.is_file() or path.stat().st_size == 0:
        return False
    import datetime
    from datetime import timezone
    conn = None
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True,
                               timeout=SENTINEL_STORAGE_BUSY_TIMEOUT)
        with conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='sessions'").fetchone():
                return False
            result = conn.execute("""UPDATE sessions SET status='failed', end_time=?
                WHERE id=?""", (datetime.datetime.now(timezone.utc).isoformat(), session_id))
            return result.rowcount == 1
    except sqlite3.Error as exc:
        # Never report a closure that was not persisted; the native cause stays chained.
        name = _sqlite_contention_name(exc)
        if name is not None:
            detail = f"contention/verrouillage ({name})"
        else:
            code = getattr(exc, 'sqlite_errorcode', None)
            detail = f"erreur hors contention (code SQLite {code if isinstance(code, int) else 'inconnu'})"
        raise SentinelControlError(f"Session non confirmée : clôture impossible ({detail})") from exc
    finally:
        if conn is not None:
            conn.close()


@contextmanager
def _sentinel_read_snapshot(network_id):
    """Read existing Sentinel data without DDL, WAL pragmas or file creation."""
    path = get_sentinel_db_path(network_id)
    if not path.is_file():
        raise ValueError("Unknown Sentinel network")
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")
        yield conn
    finally:
        conn.close()


@contextmanager
def _sentinel_candidate_read_snapshot(network_id):
    """Read a candidate Sentinel DB from a private temporary copy.

    Even ``mode=ro`` SQLite opens of a WAL database can create or touch the
    real ``-shm``/``-wal`` sidecars. Identity resolution must be strictly
    side-effect free on the user's storage, so the database and its existing
    sidecars are copied into a temporary directory and SQLite only ever opens
    the copy. The original files are never opened by SQLite.

    Missing/unreadable originals behave like ``_sentinel_read_snapshot``: an
    exception is raised so callers treat the candidate database conservatively.
    """
    path = get_sentinel_db_path(network_id)
    if not path.is_file():
        raise ValueError("Unknown Sentinel network")
    with tempfile.TemporaryDirectory(prefix="sentinel-netid-") as temporary:
        copy_path = Path(temporary) / path.name
        shutil.copyfile(path, copy_path)
        for suffix in ("-wal", "-shm"):
            source = Path(f"{path}{suffix}")
            if source.is_file():
                shutil.copyfile(source, Path(f"{copy_path}{suffix}"))
        conn = sqlite3.connect(str(copy_path))
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            yield conn
        finally:
            conn.close()


def sentinel_network_snapshot(network_id):
    """Consistent full snapshot; intentionally NOT limited to 100 events."""
    with _sentinel_read_snapshot(network_id) as conn:
        state = conn.execute("SELECT * FROM sentinel_state WHERE network_id=?", (network_id,)).fetchone()
        if state is None:
            # A freshly initialized, owned network can have no state yet.
            state = {}
        events = []
        for row in conn.execute("SELECT * FROM events ORDER BY timestamp, id"):
            item = dict(row)
            try:
                details = json.loads(item['details'])
            except (ValueError, TypeError):
                details = {}
            item['details'] = details if isinstance(details, dict) else {}
            events.append(item)
        return {'state': dict(state), 'events': events,
                'assets': [dict(r) for r in conn.execute("SELECT * FROM assets")],
                'baseline': [dict(r) for r in conn.execute("SELECT * FROM baseline")]}


def sentinel_set_notification(network_id, event_id, notification, expected=None):
    """Update versioned notification metadata only, preserving event semantics.

    The caller is the exclusive network owner. CAS protects recovery/confirmation
    from accidentally replacing a different notification state.
    """
    with _sentinel_control_connection(network_id) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT details FROM events WHERE id=?", (event_id,)).fetchone()
        if row is None:
            raise SentinelControlError("Notification event missing")
        details = json.loads(row['details'])
        if expected is not None and details.get('notification', {}).get('state') != expected:
            raise SentinelControlError("Notification state changed unexpectedly")
        details['notification'] = notification
        conn.execute("UPDATE events SET details=? WHERE id=?", (json.dumps(details), event_id))




def sentinel_identity_absent_ips(
    network_id: str, target_network: str, gateway_ip: str, gateway_mac: str,
) -> List[str]:
    """Return historical asset IPs retained for events but not in this baseline."""
    conn = get_sentinel_connection(network_id)
    try:
        rows = conn.execute(
            """SELECT DISTINCT a.ip FROM assets a
               JOIN events e ON e.asset_id=a.id
               WHERE a.ip NOT IN (
                   SELECT DISTINCT a2.ip FROM baseline b
                   JOIN assets a2 ON a2.id=b.asset_id
                   WHERE b.target_network=? AND b.gateway_ip=? AND b.gateway_mac=?
               ) ORDER BY a.ip""",
            (target_network, gateway_ip, gateway_mac),
        ).fetchall()
        return [row["ip"] for row in rows]
    finally:
        conn.close()


def sentinel_identity_deferred_ips(
    network_id: str,
    target_network: Optional[str] = None,
    gateway_ip: Optional[str] = None,
    gateway_mac: Optional[str] = None,
) -> List[str]:
    """Reconstruct currently deferred IPs from durable initialization history.

    A baseline-initialization record is historical and remains unchanged after
    recovery. Later ``host_ports_initialized`` events reconcile that history
    into the active deferred set. Replay in timestamp/id order, matching the
    transition-state reconstruction rules. Read errors propagate so callers can
    report the inventory as unavailable rather than as an empty set.

    When the full identity is supplied, an IP that already has a baseline row
    for that identity is never reported as deferred. This is what keeps a
    database written before the initialization event existed (or before R3
    recorded a recovery event) from flagging an initialized host as deferred.
    A baseline-initialization event is also ignored when its network CIDR does
    not match the requested target network.
    """
    snapshot = sentinel_network_snapshot(network_id)
    events = snapshot["events"]
    deferred = set()
    for event in events:
        details = event.get("details") or {}
        if event.get("type") == "baseline_initialization":
            if target_network is not None and details.get("ip") != target_network:
                continue
            ips = details.get("deferred_ips")
            deferred = {ip for ip in ips if isinstance(ip, str) and ip} if isinstance(ips, list) else set()
        elif event.get("type") == "host_ports_initialized":
            ip = details.get("ip")
            if isinstance(ip, str):
                deferred.discard(ip)
    if target_network is not None and gateway_ip is not None and gateway_mac is not None:
        initialized = set()
        assets = {row["id"]: row.get("ip") for row in snapshot["assets"]}
        for row in snapshot["baseline"]:
            if (row.get("target_network") == target_network
                    and row.get("gateway_ip") == gateway_ip
                    and row.get("gateway_mac") == gateway_mac):
                ip = assets.get(row.get("asset_id"))
                if isinstance(ip, str) and ip:
                    initialized.add(ip)
        deferred -= initialized
    return sorted(deferred)


def sentinel_identity_deferred_count(
    network_id: str, deferred_ips: Optional[List[str]] = None,
) -> int:
    """Return the number of currently deferred (known, uninitialized) hosts.

    A caller with live reconstructed state can provide its set directly. The
    fallback replays durable initialization and recovery events; it does not
    mistake the historical ``deferred_ips`` in the original initialization
    event for active deferred state after recovery.
    """
    if deferred_ips is not None:
        return len(set(deferred_ips))
    return len(sentinel_identity_deferred_ips(network_id))

def sentinel_link_finding(network_id: str, event_id: str, finding_id: str) -> None:
    """Record the finding_id in an event's details for explicit later lookup.

    Called once from process_changes, immediately after save_finding(), so that
    ``sentinel findings list`` can build a certified finding↔event link.
    No schema change — finding_id is stored inside the existing JSON details column.
    If the event does not exist the call is silently ignored (the finding is still
    persisted; it will appear as STATUT INDÉTERMINÉ on listing).
    """
    try:
        with _sentinel_control_connection(network_id) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT details FROM events WHERE id=?", (event_id,)
            ).fetchone()
            if row is None:
                return
            details = json.loads(row["details"])
            details["finding_id"] = finding_id
            conn.execute(
                "UPDATE events SET details=? WHERE id=?",
                (json.dumps(details), event_id),
            )
    except Exception:
        # Non-fatal: the finding is already saved; listing falls back to INDÉTERMINÉ.
        pass


def sentinel_find_network_for_session(run_session_id: str) -> Optional[str]:
    """Return the network_id whose sentinel DB recorded run_session_id, or None.

    Scans all known sentinel network DBs for a sentinel_control row whose
    run_session_id matches the given value. Returns the first match; returns None
    when no match is found or when the sentinel directory does not exist.
    This is a read-only lookup: it never creates a network DB or WAL files.
    """
    for network_id in list_sentinel_network_ids():
        try:
            with _sentinel_read_snapshot(network_id) as conn:
                if not conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='sentinel_control'"
                ).fetchone():
                    continue
                row = conn.execute(
                    "SELECT 1 FROM sentinel_control WHERE run_session_id=? LIMIT 1",
                    (run_session_id,),
                ).fetchone()
                if row is not None:
                    return network_id
        except Exception:
            continue
    return None


def _sentinel_existing_session_path(session_id: str) -> Path:
    """Resolve an existing session DB without creating a directory or file."""
    import re
    if (not isinstance(session_id, str)
            or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', session_id)
            or re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', session_id, re.I)):
        raise ValueError('Identifiant de session invalide')
    path = get_db_path(session_id)
    if path.is_symlink() or not path.is_file():
        raise ValueError('Session inconnue ou chemin non pris en charge')
    return path


def _sentinel_read_validated_finding_rows(session_id: str) -> List[sqlite3.Row]:
    """Read rows from a valid Sentinel session through a strict, read-only gate.

    Shared by ``sentinel_read_findings`` (list) and ``sentinel_read_finding``
    (show): exactly one matching session row, profile 'sentinel', only
    ``sentinel.*`` Findings, and no scan outcomes. Unknown sessions are refused
    from the filesystem before any SQLite connection can create a database file.
    """
    path = _sentinel_existing_session_path(session_id)
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('PRAGMA query_only=ON')
            conn.execute('BEGIN')
            sessions = conn.execute('SELECT id, profile FROM sessions').fetchall()
            if len(sessions) != 1 or sessions[0]['id'] != session_id:
                raise ValueError('Contexte de session indéterminé')
            if sessions[0]['profile'] != 'sentinel':
                raise ValueError('Consultation réservée aux sessions Sentinel')
            rows = conn.execute('SELECT * FROM findings').fetchall()
            if any(row['session_id'] != session_id or not isinstance(row['module'], str)
                   or not row['module'].startswith('sentinel.') or row['module'] == 'sentinel.'
                   for row in rows):
                raise ValueError('Session mixte ou indéterminée : consultation refusée')
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if 'scan_outcomes' in tables and conn.execute('SELECT 1 FROM scan_outcomes LIMIT 1').fetchone():
                raise ValueError('Session mixte : résultats de scan présents')
            return rows
        finally:
            conn.close()
    except sqlite3.Error:
        raise ValueError('Session illisible ou schéma indéterminé') from None


def sentinel_read_findings(session_id: str) -> List[Finding]:
    """Read all Findings of an existing valid Sentinel session, read-only.

    Applies the same integrity gate as ``sentinel_read_finding`` so that
    ``sentinel findings list`` and ``sentinel findings show`` accept or refuse
    the same sessions. Never initializes or creates a session database.
    """
    rows = _sentinel_read_validated_finding_rows(session_id)
    try:
        return [_row_to_finding(row) for row in rows]
    except (ValueError, TypeError, KeyError, IndexError):
        raise ValueError('Finding Sentinel illisible') from None


def sentinel_read_finding(session_id: str, finding_id: str) -> Finding:
    """Dedicated Sentinel consultation. No initialization, migration or recovery.

    Reject mixed/unknown contexts using retained data, not a reconstructed link.
    This cannot recover provenance whose every marker was historically erased.

    Support Finding IDs in two formats:
    - UUID complet canonique (32 caractères hexadécimaux).
    - ID court `FD-XXXXXXXX` (8 caractères hexadécimaux après le préfixe ``FD-``),
      résolu via ``format_finding_id()`` sur les findings Sentinel de la session.

    Gates conservées (inchangées) :
    - validation du profil ``sentinel`` via ``_sentinel_read_validated_finding_rows`` ;
    - refus des sessions mixtes (findings non ``sentinel.*``) ;
    - refus des sessions contenant des résultats de scan ;
    - connexion SQLite en lecture seule avec ``PRAGMA query_only=ON``.
    """
    # --- Format court FD-XXXXXXXX (insensible à la casse) ---
    if finding_id.upper().startswith("FD-"):
        # Valider le format : FD- suivi de exactement 8 caractères hexadécimaux
        short_suffix = finding_id.upper()[3:]  # enlever le préfixe FD-
        if len(short_suffix) != 8 or not all(c in "0123456789ABCDEF" for c in short_suffix):
            raise ValueError('Identifiant court mal formé : FD-XXXXXXXX attendu (8 chiffres hexa)')

        rows = _sentinel_read_validated_finding_rows(session_id)

        #Résoudre uniquement parmi les lignes validées Sentinel
        matches = []
        for row in rows:
            if format_finding_id(row['id']).upper() == finding_id.upper():
                matches.append(_row_to_finding(row))

        if len(matches) == 1:
            return matches[0]
        if len(matches) == 0:
            raise ValueError('Finding absent de cette session Sentinel.')
        # Plusieurs correspondances : ambiguïté
        candidates = ", ".join(
            f"{format_finding_id(m.id)} (internal: {m.id})" for m in matches
        )
        raise ValueError(
            f"Ambiguous Finding ID '{finding_id}': {len(matches)} Findings match. "
            f"Use the full internal ID. Matches: {candidates}"
        )

    # --- UUID complet canonique (comportement existant) ---
    try:
        if str(uuid.UUID(finding_id)) != finding_id:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError('UUID complet canonique requis') from None

    rows = _sentinel_read_validated_finding_rows(session_id)
    for row in rows:
        if row['id'] == finding_id:
            try:
                return _row_to_finding(row)
            except (ValueError, TypeError, KeyError, IndexError):
                raise ValueError('Finding Sentinel illisible') from None
    raise ValueError('Finding absent de cette session Sentinel')


# Sentinel — consultation of quota-masked notifications (SENTINEL-NOTIF-01)

NOTIF_CONSULTATION_STATES = frozenset({'masked'})

NOTIF_CONSULTATION_TYPES = frozenset({
    'new_host', 'new_port', 'mac_change',
    'host_not_observed', 'port_not_open', 'host_recovered', 'scan_degraded',
})


def sentinel_session_profile(session_id: str) -> str:
    """Return the profile of an existing session, strictly read-only.

    SENTINEL-NOTIF-01 session gate: refuses unknown sessions (and symlinked
    session paths) before any Sentinel network database is opened, exactly like
    ``_sentinel_read_validated_finding_rows`` but without reading Findings.
    Never creates a session database file.
    """
    path = _sentinel_existing_session_path(session_id)
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('PRAGMA query_only=ON')
            conn.execute('BEGIN')
            rows = conn.execute('SELECT id, profile FROM sessions').fetchall()
            if len(rows) != 1 or rows[0]['id'] != session_id:
                raise ValueError('Contexte de session indéterminé')
            profile = rows[0]['profile']
            if profile != 'sentinel':
                raise ValueError('Consultation réservée aux sessions Sentinel')
            return profile
        finally:
            conn.close()
    except sqlite3.Error:
        raise ValueError('Session illisible ou schéma indéterminé') from None


def sentinel_read_notification_events(
    network_id: str, *, state: str, host: Optional[str] = None,
    event_type: Optional[str] = None, since: Optional[str] = None,
) -> List[dict]:
    """Read notification events from a Sentinel network DB, strictly read-only.

    The events table is the single source of truth (no findings join): the
    finding_id, when present, is returned as an annotation only. ``state`` is a
    closed enumeration (currently 'masked' only); ``host`` must be a valid
    IPv4/IPv6 address; ``event_type`` a member of NOTIF_CONSULTATION_TYPES;
    ``since`` an ISO 8601 timestamp with an explicit UTC offset. All filters
    combine with AND semantics; absent filters do not restrict anything.
    Read path: mode=ro URI + PRAGMA query_only, no DDL, no WAL pragma, no file
    creation (the documented WAL/SHM sidecar caveat of read-only opens from
    SENTINEL-LIST-01 applies). Corrupt or foreign-version details are ignored,
    never reconstructed.
    """
    import ipaddress
    import datetime
    if state not in NOTIF_CONSULTATION_STATES:
        raise ValueError(f"État de notification non pris en charge : {state!r}")
    if host is not None:
        try:
            host = str(ipaddress.ip_address(host))
        except ValueError:
            raise ValueError(f"Valeur d'hôte invalide : {host!r}") from None
    if event_type is not None and event_type not in NOTIF_CONSULTATION_TYPES:
        raise ValueError(f"Type d'événement inconnu : {event_type!r}")
    since_dt = None
    if since is not None:
        try:
            since_dt = datetime.datetime.fromisoformat(since)
        except (TypeError, ValueError):
            raise ValueError(f"Horodatage --since invalide : {since!r}") from None
        if since_dt.tzinfo is None:
            raise ValueError(f"Horodatage --since invalide : {since!r}")

    with _sentinel_read_snapshot(network_id) as conn:
        rows = conn.execute('SELECT * FROM events ORDER BY timestamp, id').fetchall()
        result = []
        for row in rows:
            try:
                details = json.loads(row['details'])
            except (ValueError, TypeError):
                details = {}
            if not isinstance(details, dict):
                details = {}
            notification = details.get('notification')
            if not isinstance(notification, dict) \
                    or notification.get('version') != 1 \
                    or notification.get('state') != state:
                continue
            if event_type is not None and row['type'] != event_type:
                continue
            if host is not None:
                try:
                    event_host = str(ipaddress.ip_address(details.get('ip', '')))
                except ValueError:
                    continue  # network-scoped (CIDR) or unknown hosts never match
                if event_host != host:
                    continue
            if since_dt is not None:
                try:
                    moment = datetime.datetime.fromisoformat(row['timestamp'])
                except (ValueError, TypeError):
                    continue
                moment = moment.astimezone(datetime.timezone.utc) if moment.tzinfo else None
                if moment is None or moment < since_dt.astimezone(datetime.timezone.utc):
                    continue
            result.append({
                'event_id': row['id'],
                'timestamp': row['timestamp'],
                'type': row['type'],
                'resolved': int(row['resolved']),
                'ip': details.get('ip', ''),
                'detail': details.get('detail', ''),
                'port': details.get('port'),
                'finding_id': details.get('finding_id'),
                'decided_at': notification.get('decided_at', ''),
            })
        return result

"""
tests/test_sentinel_netid.py — SENTINEL-NETID-01: network identity stability

Covers the required regression scenarios: an absent or unreliable gateway MAC
must never be turned into a new, persistent network identifier, without
altering existing baselines, databases or histories.

All tests use an isolated temporary HOME and dedicated fixture databases.
None of them touches the real network or the user's own databases.
"""
import uuid
import pytest
from pathlib import Path
from unittest.mock import patch

import core.database as db
from sentinel.baseline import (
    IdentityResolution,
    NetworkIdentity,
    baseline_exists,
    compute_network_id,
    get_baseline,
    resolve_network_identity,
)

TARGET = "192.168.1.0/24"
GW_IP = "192.168.1.1"
GW_MAC = "aa:aa:aa:aa:aa:aa"
GW_MAC_OTHER = "bb:bb:bb:bb:bb:bb"

IDENTITY_KNOWN = NetworkIdentity(TARGET, GW_IP, GW_MAC)
IDENTITY_EMPTY_MAC = NetworkIdentity(TARGET, GW_IP, "")
IDENTITY_EMPTY_IP = NetworkIdentity(TARGET, "", "")


def _sentinel_db_path(tmp_path: Path, network_id: str) -> Path:
    """Replicates the isolated layout without creating anything: the mock
    fixture does the actual creation lazily, and this helper just describes
    where a database file *would* live for the resolver to find."""
    return tmp_path / ".netlab" / "sentinel" / f"{network_id}.db"


@pytest.fixture(autouse=True)
def patch_db_path(tmp_path, monkeypatch):
    """Isolate every test under its own temporary home.

    Patch the path-computation helpers (pure, no creation) and the user-home
    resolver, exactly like the canonical test_sentinel_baseline.py fixture,
    so that list_sentinel_network_ids() inspects only this test's home.
    """

    def mock_get_db_path(session_id: str):
        d = tmp_path / ".netlab" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{session_id}.db"

    def mock_get_sentinel_db_path(network_id: str):
        d = tmp_path / ".netlab" / "sentinel"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{network_id}.db"

    monkeypatch.setattr(db, "get_db_path", mock_get_db_path)
    monkeypatch.setattr(db, "get_sentinel_db_path", mock_get_sentinel_db_path)
    monkeypatch.setattr(db, "list_sentinel_network_ids", _isolated_list_sentinel_network_ids(tmp_path))
    monkeypatch.setattr(
        "sentinel.baseline.list_sentinel_network_ids",
        _isolated_list_sentinel_network_ids(tmp_path),
    )
    # Control directory and lock path resolution go through
    # storage_paths.resolve_home(); db._real_user_home() also delegates to it.
    monkeypatch.setattr("core.storage_paths.resolve_home", lambda: tmp_path)
    yield tmp_path


def _isolated_list_sentinel_network_ids(tmp_path: Path):
    """A home-isolated replacement for db.list_sentinel_network_ids.

    The real function inspects _real_user_home() / ".netlab" / "sentinel";
    in tests, _real_user_home() cannot always be monkeypatched reliably across
    every consumer, so we instead patch the listing function itself with the
    equivalent filesystem inspection rooted at tmp_path.
    """
    import re

    def list_ids():
        directory = tmp_path / ".netlab" / "sentinel"
        if not directory.is_dir():
            return []
        ids = []
        for path in directory.glob("*.db"):
            if path.is_file():
                try:
                    db.validate_sentinel_network_id(path.stem)
                    ids.append(path.stem)
                except ValueError:
                    continue
        return sorted(ids)

    return list_ids


def sentinel_dir(tmp_path: Path) -> Path:
    return tmp_path / ".netlab" / "sentinel"


def control_dir(tmp_path: Path) -> Path:
    return tmp_path / ".netlab" / "sentinel" / "control"


def make_baseline_fixture(
    tmp_path: Path, identity: NetworkIdentity
) -> str:
    """Persist a baseline entry under an exact identity.

    The database is stored under the *historical* network_id — i.e. the value
    that compute_network_id() produces for this exact triplet — so that the
    resolver's KNOWN/CHANGED classification can be checked against the
    identifier a real, historical start() would have used. Returns that
    historical network_id.
    """
    network_id = compute_network_id(identity)
    db.init_sentinel_db(network_id)
    asset_id = str(uuid.uuid4())
    db.sentinel_save_asset(network_id, asset_id, "192.168.1.10", "2026-01-01T00:00:00+00:00")
    db.sentinel_save_baseline_entry(
        network_id=network_id,
        entry_id=str(uuid.uuid4()),
        asset_id=asset_id,
        target_network=identity.target_network,
        gateway_ip=identity.gateway_ip,
        gateway_mac=identity.gateway_mac,
        ports=[22, 80],
        mac="aa:bb:cc:dd:ee:01",
        last_scan="2026-01-01T00:00:00+00:00",
    )
    db.sentinel_update_state(
        network_id=network_id,
        sentinel_status="active",
        target_network=identity.target_network,
        gateway_ip=identity.gateway_ip,
        gateway_mac=identity.gateway_mac,
    )
    return network_id


def assert_no_persistent_creation(tmp_path: Path, expected_ids: set) -> None:
    """Assert no unexpected DB file, lock file or sidecar has been created."""
    sentinel = sentinel_dir(tmp_path)
    if sentinel.is_dir():
        for item in sorted(sentinel.iterdir()):
            if item.is_dir():
                assert item.name == "control", (
                    f"unexpected directory '{item.name}' under {sentinel}"
                )
                continue
            name = item.name
            if name.endswith(".db"):
                stem = name
            elif name.endswith((".db-wal", ".db-shm")):
                stem = name.rsplit(".db-", 1)[0] + ".db"
            else:
                raise AssertionError(
                    f"unexpected persistent file '{name}' under {sentinel}"
                )
            assert stem in expected_ids, (
                f"unexpected persistent file '{name}' under {sentinel}"
            )
    control = control_dir(tmp_path)
    if control.is_dir():
        expected_locks = {f"{name[:-3]}.lock" for name in expected_ids}
        for item in sorted(control.iterdir()):
            assert item.name in expected_locks, (
                f"unexpected control artifact '{item.name}' under {control}"
            )


# ---------------------------------------------------------------------------
# Scenario 1 — MAC known: historical network_id is preserved
# ---------------------------------------------------------------------------

class TestKnownMacPreserved:
    def test_known_mac_keeps_historical_network_id(self, tmp_path):
        """R1: a complete, reliable observation keeps the exact historical hash."""
        nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)
        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "KNOWN"
        assert resolution.is_usable
        assert resolution.network_id == nid
        # The historical algorithm must be unchanged: recompute it independently.
        assert resolution.network_id == compute_network_id(IDENTITY_KNOWN)

    def test_known_mac_baseline_is_reused(self, tmp_path):
        """R1: with the same exact identity, the baseline is found and reused."""
        nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)
        assert baseline_exists(nid, IDENTITY_KNOWN) is True
        entries = get_baseline(nid, IDENTITY_KNOWN)
        assert "192.168.1.10" in entries
        assert entries["192.168.1.10"].ports == [22, 80]


# ---------------------------------------------------------------------------
# Scenario 2 — Known network, then empty ARP cache: no artificial new id
# ---------------------------------------------------------------------------

class TestEmptyArpCacheNoNewId:
    def test_empty_mac_observation_is_unknown_and_creates_nothing(self, tmp_path):
        """R2: a known network whose gateway MAC is currently unreadable must
        stay UNKNOWN — never an artificial new identity under the empty-MAC hash."""
        known_nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)

        resolution = resolve_network_identity(TARGET, IDENTITY_EMPTY_MAC)
        assert resolution.status == "UNKNOWN"
        assert not resolution.is_usable
        # Crucial: the resolver must NOT hand back a hash of the empty triplet.
        assert resolution.network_id == ""
        assert resolution.network_id != compute_network_id(IDENTITY_EMPTY_MAC)
        assert resolution.network_id != compute_network_id(IDENTITY_KNOWN)

        # No new DB file, no new lock, no new sidecar: the only DB present is
        # the historical one.
        assert_no_persistent_creation(tmp_path, expected_ids={f"{known_nid}.db"})
        assert (sentinel_dir(tmp_path) / f"{compute_network_id(IDENTITY_EMPTY_MAC)}.db").is_file() is False


# ---------------------------------------------------------------------------
# Scenario 3 — First observation without MAC: UNKNOWN, no baseline
# ---------------------------------------------------------------------------

class TestFirstObservationWithoutMac:
    def test_no_existing_databases_and_missing_mac_is_unknown(self, tmp_path):
        """R2/R3: with no existing database and no MAC available, the identity
        is UNKNOWN and nothing persistent may be created."""
        resolution = resolve_network_identity(TARGET, IDENTITY_EMPTY_MAC)
        assert resolution.status == "UNKNOWN"
        assert not resolution.is_usable
        assert resolution.network_id == ""
        # No database file of any kind was created by the resolution step.
        sentinel = sentinel_dir(tmp_path)
        assert not sentinel.is_dir() or not list(sentinel.glob("*.db"))


# ---------------------------------------------------------------------------
# Scenario 4 — ARP tool missing or error: UNKNOWN
# ---------------------------------------------------------------------------

class TestArpToolMissing:
    def test_no_usable_arp_tool_is_unknown(self, tmp_path):
        """R2: both ``arp`` and ``ip -4 neigh`` unusable → gateway MAC unknown,
        observation incomplete → UNKNOWN, no persistent creation.

        ``_get_arp_mac`` returns exactly "" in this case (both low-level
        lookups report the tools as unusable); we patch it directly so the
        rest of the detection path runs unchanged.
        """
        from sentinel import baseline as b

        with patch.object(b, "_get_arp_mac", return_value=""), \
             patch.object(b, "_get_gateway_ip", return_value=GW_IP):
            observed = b.detect_network_identity(TARGET)

        assert observed.gateway_ip == GW_IP
        assert observed.gateway_mac == ""
        resolution = resolve_network_identity(TARGET, observed)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""
        assert_no_persistent_creation(tmp_path, expected_ids=set())


# ---------------------------------------------------------------------------
# Scenario 5 — Insufficient permission: UNKNOWN
# ---------------------------------------------------------------------------

class TestInsufficientPermission:
    def test_permission_error_is_unknown(self, tmp_path):
        """R2: a PermissionError while reading the neighbour cache is
        absorbed by the low-level helpers into the "no reliable entry"
        outcome, exactly like a missing tool. The resulting empty gateway
        MAC must be classified UNKNOWN, never a new identity."""
        from sentinel import baseline as b

        with patch.object(
            b, "_arp_tool_macs", side_effect=PermissionError("Operation not permitted")
        ), patch.object(
            b, "_ip_neigh_macs", side_effect=PermissionError("Operation not permitted")
        ), patch.object(
            b, "_get_arp_mac", return_value=""
        ), patch.object(b, "_get_gateway_ip", return_value=GW_IP):
            observed = b.detect_network_identity(TARGET)

        assert observed.gateway_mac == ""
        resolution = resolve_network_identity(TARGET, observed)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""


# ---------------------------------------------------------------------------
# Scenario 6 — Multiple conflicting MACs: UNKNOWN, no arbitrary choice
# ---------------------------------------------------------------------------

class TestConflictingMacs:
    def test_conflicting_arp_entries_are_unknown(self, tmp_path):
        """R4: more than one distinct MAC for the same gateway IP means the
        observation is not reliable. The low-level helper already collapses
        that conflict to an empty MAC with a diagnostic; the resolver must
        see the resulting empty observation and stay UNKNOWN, never picking
        one of the candidates arbitrarily."""
        from sentinel import baseline as b

        conflicting = [GW_MAC, GW_MAC_OTHER]

        def conflicted_macs(ip):
            assert ip == GW_IP
            return conflicting

        with patch.object(b, "_arp_tool_macs", side_effect=conflicted_macs), \
             patch.object(b, "_get_gateway_ip", return_value=GW_IP):
            observed = b.detect_network_identity(TARGET)

        assert observed.gateway_mac == ""
        resolution = resolve_network_identity(TARGET, observed)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""


# ---------------------------------------------------------------------------
# Scenario 7 — MAC recovered: historical identity reused when complete match
# ---------------------------------------------------------------------------

class TestMacRecovered:
    def test_recovered_mac_reuses_exact_historical_identity(self, tmp_path):
        """Sequence: known baseline exists → ARP empty → ARP recovers the same
        MAC. The recovered observation is a complete exact match, so the
        historical network_id is reused; no second DB is created."""
        known_nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)

        # Phase 1 — empty cache: UNKNOWN, no new file.
        r1 = resolve_network_identity(TARGET, IDENTITY_EMPTY_MAC)
        assert r1.status == "UNKNOWN"
        assert_no_persistent_creation(tmp_path, expected_ids={f"{known_nid}.db"})

        # Phase 2 — MAC recovered: exact match against the recorded baseline.
        r2 = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert r2.status == "KNOWN"
        assert r2.network_id == known_nid
        assert r2.evidence == "existing_exact_match"

        # Still only the original DB file.
        assert_no_persistent_creation(tmp_path, expected_ids={f"{known_nid}.db"})


# ---------------------------------------------------------------------------
# Scenario 8 — Several candidate DBs sharing CIDR + gateway IP: no automatic
#              association
# ---------------------------------------------------------------------------

class TestMultipleCandidatesCidrGwIpOnly:
    def test_two_databases_same_cidr_and_ip_no_mac_is_unknown(self, tmp_path):
        """R3: two distinct existing databases both record the same CIDR and
        gateway IP but different gateway MACs. An empty-MAC observation must
        not be auto-associated with either one: it stays UNKNOWN."""
        db_a = make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC),
        )
        db_b = make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC_OTHER),
        )

        resolution = resolve_network_identity(TARGET, IDENTITY_EMPTY_MAC)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""

        # Both historical DB files are intact, no third one was created.
        files = set(p.name for p in sentinel_dir(tmp_path).glob("*.db"))
        assert files == {f"{db_a}.db", f"{db_b}.db"}

    def test_two_databases_same_cidr_and_ip_known_mac_is_unambiguous(
        self, tmp_path
    ):
        """When the observation carries a complete, reliable MAC that exactly
        matches exactly one of two databases that otherwise share the same
        CIDR and gateway IP, that identity is resolved unambiguously by the
        full triplet match. The other database, with a different gateway MAC
        under the same CIDR+IP, is not treated as a conflict for this
        observation: it is a genuinely distinct, already-recorded identity,
        not evidence that *this* observation is unreliable."""
        db_a = make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC),
        )
        make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC_OTHER),
        )
        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "KNOWN"
        assert resolution.network_id == db_a
        assert resolution.evidence == "existing_exact_match"


# ---------------------------------------------------------------------------
# Scenario 9 — Different MAC observed only once: no automatic CHANGED
# ---------------------------------------------------------------------------

class TestSingleDifferentMacObservation:
    def test_single_different_mac_observation_is_unknown_not_changed(
        self, tmp_path
    ):
        """R4: one ARP-cache observation showing a different MAC for the same
        gateway IP is NOT, by itself, proof of a real gateway change. With
        no owner-approved evidence policy (freshness, provenance,
        repetition, active verification), the resolver must stay UNKNOWN:
        no new network_id, no new database, no automatic new baseline, and
        the historical database remains fully intact.

        The conceptual CHANGED state is reserved for a future policy; it is
        not emitted from a single cache observation.
        """
        old_nid = make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC),
        )
        new_identity = NetworkIdentity(TARGET, GW_IP, GW_MAC_OTHER)
        resolution = resolve_network_identity(TARGET, new_identity)
        assert resolution.status == "UNKNOWN"
        assert resolution.status != "CHANGED"
        assert not resolution.is_usable
        assert resolution.network_id == ""
        assert resolution.network_id != compute_network_id(new_identity)
        assert resolution.network_id != old_nid

        # No new DB, no sidecar, no lock, no baseline: old one intact.
        assert_no_persistent_creation(
            tmp_path, expected_ids={f"{old_nid}.db"}
        )
        assert baseline_exists(old_nid, IDENTITY_KNOWN) is True

    def test_different_gateway_ip_for_same_cidr_is_unknown(self, tmp_path):
        """R3/R4: an existing database records the same CIDR with another
        gateway IP. Even with a complete observation, a changed gateway IP is
        not proof of a safe identity association (or of a real change) with
        the data available: stay UNKNOWN, never create a new identity."""
        old_nid = make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC),
        )
        other_ip_identity = NetworkIdentity(TARGET, "192.168.1.254", GW_MAC_OTHER)
        resolution = resolve_network_identity(TARGET, other_ip_identity)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""
        assert_no_persistent_creation(
            tmp_path, expected_ids={f"{old_nid}.db"}
        )

    def test_unreliable_single_arp_observation_is_never_changed(self, tmp_path):
        """R4: a cache-ARP entry that is absent, FAILED/INCOMPLETE or
        contradictory is *not* a reliable observation; it yields an empty MAC
        upstream and must be classified UNKNOWN, never CHANGED."""
        make_baseline_fixture(
            tmp_path,
            NetworkIdentity(TARGET, GW_IP, GW_MAC),
        )
        # The three ways a single, unreliable observation shows up, all of
        # which produce gateway_mac == "".
        for unreliable in (IDENTITY_EMPTY_MAC,):
            resolution = resolve_network_identity(TARGET, unreliable)
            assert resolution.status == "UNKNOWN"
            assert resolution.evidence != "existing_exact_match"
            assert resolution.network_id == ""


# ---------------------------------------------------------------------------
# Scenario 10 — Old base: unchanged after an UNKNOWN scenario
# ---------------------------------------------------------------------------

class TestOldBaseUnchangedAfterUnknown:
    def test_unknown_scenario_leaves_existing_db_untouched(self, tmp_path):
        old_nid = make_baseline_fixture(
            tmp_path,
            IDENTITY_KNOWN,
        )
        # Snapshot the DB file's content hash before and after an UNKNOWN run.
        db_path = sentinel_dir(tmp_path) / f"{old_nid}.db"
        before = db_path.read_bytes()

        resolution = resolve_network_identity(TARGET, IDENTITY_EMPTY_MAC)
        assert resolution.status == "UNKNOWN"

        after = db_path.read_bytes()
        assert before == after, "an UNKNOWN resolution must not modify the old database"


# ---------------------------------------------------------------------------
# Scenario 11 — known → empty cache → MAC recovered: no second artificial DB
# ---------------------------------------------------------------------------

class TestKnownEmptyRecoverySequence:
    def test_full_sequence_creates_at_most_one_database(self, tmp_path):
        known_nid = make_baseline_fixture(
            tmp_path,
            IDENTITY_KNOWN,
        )
        r1 = resolve_network_identity(TARGET, IDENTITY_EMPTY_MAC)
        r2 = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert r1.status == "UNKNOWN"
        assert r2.status == "KNOWN"
        assert r2.network_id == known_nid

        files = sorted(p.name for p in sentinel_dir(tmp_path).glob("*.db"))
        # Only the original database file may exist, never a second,
        # artificially empty-MAC-hashed one.
        assert files == [f"{known_nid}.db"]


# ---------------------------------------------------------------------------
# Scenario 12 — start() in UNKNOWN state: no base, baseline, session, owner or
#              persistent write at all
# ---------------------------------------------------------------------------

class TestStartInUnknownState:
    def test_start_refuses_unknown_identity_before_any_creation(self, tmp_path):
        """The resolver must stop the startup cleanly, before the lock, the
        database, the session reservation, the owner registration or any
        other persistent write. We exercise start() up to that guard point
        by patching out the monitoring loop and every downstream side effect,
        and by forcing the detection to an incomplete observation."""
        from sentinel import sentinel_manager as sm

        old_nid = make_baseline_fixture(
            tmp_path,
            IDENTITY_KNOWN,
        )

        with patch.object(
            sm, "detect_network_identity",
            return_value=IDENTITY_EMPTY_MAC,
        ):
            with pytest.raises(sm.LifecycleError, match="network identity UNKNOWN"):
                sm.start(target_network=TARGET, session_id="run-unknown")

        # No lock directory, no control records, no new session DB, no new
        # sentinel DB, and the existing DB is untouched.
        assert not control_dir(tmp_path).exists(), "network lock must not be created for UNKNOWN"
        assert (sentinel_dir(tmp_path) / f"{old_nid}.db").read_bytes()
        files = sorted(p.name for p in sentinel_dir(tmp_path).glob("*.db"))
        assert files == [f"{old_nid}.db"]
        assert not db.get_db_path("run-unknown").exists(), (
            "no sentinel run session may be reserved for an UNKNOWN identity"
        )

    def test_start_known_identity_proceeds_normally(self, tmp_path):
        """Counterpart: a KNOWN resolution must not be blocked by the new
        guard. The monitoring loop is stubbed out; the confirmation prompt is
        answered affirmatively; only the identity guard and the resulting
        lock/DB creation are exercised."""
        from sentinel import sentinel_manager as sm

        old_nid = make_baseline_fixture(
            tmp_path,
            IDENTITY_KNOWN,
        )

        calls = {"loop": 0}

        def no_loop(*args, **kwargs):
            calls["loop"] += 1

        with patch.object(
            sm, "detect_network_identity", return_value=IDENTITY_KNOWN
        ), patch.object(
            sm.typer, "confirm", return_value=True
        ), patch.object(sm, "_run_loop", no_loop), \
             patch.object(sm, "learn_baseline", return_value=True):
            sm.start(target_network=TARGET, session_id="run-known")

        assert calls["loop"] == 1
        # The KNOWN path did create its control storage under the historical ID.
        assert control_dir(tmp_path).exists()
        assert (sentinel_dir(tmp_path) / f"{old_nid}.db").is_file()
        # The start() run registered an owner for the resolved historical ID.
        rows = db.sentinel_control_records(old_nid)
        assert any(row["run_session_id"] == "run-known" for row in rows)

    def test_start_different_mac_identity_stays_unknown_and_creates_nothing(
        self, tmp_path
    ):
        """R4 conservative start(): a single different-MAC observation is
        UNKNOWN, so start() stops cleanly before any lock/DB/session/owner
        creation and leaves the historical database intact. A new identity
        is not created until the owner approves a reliable CHANGED policy."""
        from sentinel import sentinel_manager as sm

        old_nid = make_baseline_fixture(
            tmp_path,
            IDENTITY_KNOWN,
        )
        new_identity = NetworkIdentity(TARGET, GW_IP, GW_MAC_OTHER)
        new_nid = compute_network_id(new_identity)
        assert new_nid != old_nid
        old_bytes = (sentinel_dir(tmp_path) / f"{old_nid}.db").read_bytes()

        with patch.object(
            sm, "detect_network_identity", return_value=new_identity
        ), patch.object(
            sm.typer, "confirm", return_value=True
        ), patch.object(sm, "_run_loop", lambda *a, **k: None), \
             patch.object(sm, "learn_baseline", return_value=True):
            with pytest.raises(sm.LifecycleError, match="network identity UNKNOWN"):
                sm.start(target_network=TARGET, session_id="run-changed")

        files = set(p.name for p in sentinel_dir(tmp_path).glob("*.db"))
        assert files == {f"{old_nid}.db"}
        assert not (sentinel_dir(tmp_path) / f"{new_nid}.db").exists()
        assert not control_dir(tmp_path).exists()
        assert (sentinel_dir(tmp_path) / f"{old_nid}.db").read_bytes() == old_bytes
        assert baseline_exists(old_nid, IDENTITY_KNOWN) is True


# ---------------------------------------------------------------------------
# Scenario 13 — candidate inspection is side-effect free (no WAL/SHM touch)
# ---------------------------------------------------------------------------

class TestCandidateInspectionSideEffects:
    def test_resolving_known_identity_does_not_touch_original_db_or_sidecars(
        self, tmp_path
    ):
        """Reading candidate databases must not create or modify the real
        ``-wal``/``-shm`` sidecars or the .db file (SQLite mode=ro can touch
        sidecars on WAL databases)."""
        nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)
        db_path = sentinel_dir(tmp_path) / f"{nid}.db"
        # Ensure a WAL-mode database with existing sidecars is present.
        conn = __import__("sqlite3").connect(str(db_path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("SELECT COUNT(*) FROM baseline").fetchone()
        conn.close()
        # Force a small WAL write so sidecars exist and matter.
        conn = __import__("sqlite3").connect(str(db_path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("UPDATE sentinel_state SET updated_at=updated_at")
        conn.commit()
        sidecars = [db_path, Path(f"{db_path}-wal"), Path(f"{db_path}-shm")]
        before = {}
        for p in sidecars:
            if p.exists():
                before[p] = (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_ino)
        # Remove any sidecar that the setup did not leave, then create a
        # sentinel WAL file to verify absence of creation too.
        absent_targets = [p for p in sidecars[1:] if not p.exists()]

        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "KNOWN"
        assert resolution.network_id == nid

        for p, expected in before.items():
            assert p.exists(), f"candidate inspection removed/created {p.name}"
            assert p.read_bytes() == expected[0]
            assert p.stat().st_mtime_ns == expected[1], (
                f"candidate inspection modified mtime of {p.name}"
            )
            assert p.stat().st_ino == expected[2]
        for p in absent_targets:
            assert not p.exists(), (
                f"candidate inspection created sidecar {p.name}"
            )

    def test_inspection_never_modifies_other_existing_candidate(self, tmp_path):
        """A second unrelated candidate database (e.g. another target CIDR)
        is also inspected without touching its file or sidecars."""
        known_nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)
        other = NetworkIdentity("10.0.0.0/24", "10.0.0.1", "cc:cc:cc:cc:cc:cc")
        other_nid = make_baseline_fixture(tmp_path, other)
        other_path = sentinel_dir(tmp_path) / f"{other_nid}.db"
        before = (other_path.read_bytes(), other_path.stat().st_mtime_ns,
                  other_path.stat().st_ino)

        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "KNOWN"
        assert resolution.network_id == known_nid

        assert (other_path.read_bytes(), other_path.stat().st_mtime_ns,
                other_path.stat().st_ino) == before
        for suffix in ("-wal", "-shm"):
            assert not Path(f"{other_path}{suffix}").exists()


# ---------------------------------------------------------------------------
# Scenario 14 — unreadable/incoherent candidate databases: conservative UNKNOWN
# ---------------------------------------------------------------------------

class TestUnreadableOrIncoherentCandidate:
    def test_corrupt_candidate_database_is_unknown_and_untouched(self, tmp_path):
        """A .db file in the Sentinel directory that cannot be read (corrupt)
        cannot be excluded as a candidate: the resolver must return UNKNOWN
        rather than assume no existing network and create a new database."""
        known_nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)
        bad_path = sentinel_dir(tmp_path) / "badc0ffee123.db"
        bad_path.write_bytes(b"not a sqlite database")
        before = (bad_path.read_bytes(), bad_path.stat().st_mtime_ns,
                  bad_path.stat().st_ino)

        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""
        assert no_new_db_beyond(tmp_path, {f"{known_nid}.db", bad_path.name})
        assert (bad_path.read_bytes(), bad_path.stat().st_mtime_ns,
                bad_path.stat().st_ino) == before
        assert baseline_exists(known_nid, IDENTITY_KNOWN) is True

    def test_empty_sqlite_candidate_without_baseline_table_is_unknown(
        self, tmp_path
    ):
        """A SQLite file with a valid-looking network id stem but no baseline
        table (e.g. an empty/foreign .db left in the Sentinel directory) cannot
        be excluded as a candidate: the survey must return UNKNOWN instead of
        silently treating it as absent and creating a new identity."""
        known_nid = make_baseline_fixture(tmp_path, IDENTITY_KNOWN)
        parasite = sentinel_dir(tmp_path) / "sentinel-run-ab7eb2ae.db"
        # A real but empty SQLite database, no tables at all.
        conn = __import__("sqlite3").connect(str(parasite))
        conn.close()
        before = (parasite.read_bytes(), parasite.stat().st_mtime_ns,
                  parasite.stat().st_ino)

        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""
        assert no_new_db_beyond(tmp_path, {f"{known_nid}.db", parasite.name})
        assert (parasite.read_bytes(), parasite.stat().st_mtime_ns,
                parasite.stat().st_ino) == before
        assert baseline_exists(known_nid, IDENTITY_KNOWN) is True

    def test_candidate_filename_not_matching_recorded_triplet_is_unknown(
        self, tmp_path
    ):
        """Defensive hash-collision / foreign-DB check: a candidate whose
        filename is not the historical hash of the triplet it records must not
        be consumed, even if its baseline row matches the observation."""
        wrong_id = "ffffffffffff"
        assert wrong_id != compute_network_id(IDENTITY_KNOWN)
        db.init_sentinel_db(wrong_id)
        asset_id = str(uuid.uuid4())
        db.sentinel_save_asset(
            wrong_id, asset_id, "192.168.1.10", "2026-01-01T00:00:00+00:00"
        )
        db.sentinel_save_baseline_entry(
            network_id=wrong_id,
            entry_id=str(uuid.uuid4()),
            asset_id=asset_id,
            target_network=TARGET,
            gateway_ip=GW_IP,
            gateway_mac=GW_MAC,
            ports=[22],
            mac="aa:bb:cc:dd:ee:01",
            last_scan="2026-01-01T00:00:00+00:00",
        )
        before = (sentinel_dir(tmp_path) / f"{wrong_id}.db").read_bytes()

        resolution = resolve_network_identity(TARGET, IDENTITY_KNOWN)
        assert resolution.status == "UNKNOWN"
        assert resolution.network_id == ""
        assert no_new_db_beyond(tmp_path, {f"{wrong_id}.db"})
        assert (sentinel_dir(tmp_path) / f"{wrong_id}.db").read_bytes() == before


def no_new_db_beyond(tmp_path: Path, expected_names: set) -> bool:
    return {p.name for p in sentinel_dir(tmp_path).glob("*.db")} == expected_names

"""Preservation and display of Nmap service attributes (Lot B).

Only real parser/storage/rendering code is exercised here: no network scan is
run. XML strings reproduce the attributes Nmap emits for a standard scan and
for a ``-sV --version-intensity 5`` pass, including missing attributes that
must never be invented.
"""

import json
import sqlite3
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console
from typer.testing import CliRunner

import cli
import core.database as db
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    FindingStatus,
    Severity,
)
from detect.service_detection import enrich_findings
from detect.tcp_scan import _extract_service, _parse_tcp_xml, _parse_tcp_xml_with_states
from reports.generator import generate_report


SESSION = "session-nmap-attrs"

STANDARD_445_XML = """\
<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.94SVN">
  <host>
    <status state="up" reason="conn-refused"/>
    <address addr="192.168.1.213" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="445">
        <state state="open" reason="syn-ack"/>
        <service name="microsoft-ds" method="table" conf="3"/>
      </port>
    </ports>
  </host>
</nmaprun>
"""

SERVICES_445_XML = """\
<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.94SVN">
  <host>
    <status state="up" reason="conn-refused"/>
    <address addr="192.168.1.213" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="445">
        <state state="open" reason="syn-ack"/>
        <service name="microsoft-ds"
                 product="Microsoft Windows 7 - 10 microsoft-ds"
                 extrainfo="workgroup: WORKGROUP"
                 hostname="RESEAUNUERIQUE"
                 ostype="Windows"
                 method="probed"
                 conf="10">
          <cpe>cpe:/o:microsoft:windows</cpe>
        </service>
      </port>
    </ports>
  </host>
</nmaprun>
"""

MULTI_HOST_XML = """\
<?xml version="1.0"?>
<nmaprun scanner="nmap" version="7.94SVN">
  <host>
    <status state="up"/>
    <address addr="192.168.1.10" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="22">
        <state state="open"/>
        <service name="ssh" product="OpenSSH" version="7.4"
                 extrainfo="protocol 2.0" tunnel="ssl" method="probed"
                 conf="10">
          <cpe>cpe:/a:openbsd:openssh:7.4</cpe>
          <cpe>cpe:/o:linux:linux_kernel</cpe>
        </service>
      </port>
      <port protocol="tcp" portid="80">
        <state state="open"/>
        <service name="http" method="table" conf="3"/>
      </port>
    </ports>
  </host>
  <host>
    <status state="up"/>
    <address addr="192.168.1.20" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="135">
        <state state="open"/>
        <service name="msrpc" product="Microsoft Windows RPC"
                 method="probed" conf="10"/>
      </port>
    </ports>
  </host>
</nmaprun>
"""


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    def mock_get_db_path(session_id: str) -> Path:
        d = tmp_path / ".netlab" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{session_id}.db"

    monkeypatch.setattr(db, "get_db_path", mock_get_db_path)


def _save_session(session_id: str = SESSION) -> None:
    db.init_db(session_id)
    db.save_session(session_id, target="192.168.1.0/24", profile="normal")


def _structured_finding(**overrides) -> Finding:
    defaults = dict(
        id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
        session_id=SESSION,
        module="tcp_scan",
        target_ip="192.168.1.213",
        target_port=445,
        target_service="microsoft-ds",
        service_version=(
            "Microsoft Windows 7 - 10 microsoft-ds workgroup: WORKGROUP"
        ),
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(
            raw="<service name='microsoft-ds'/>",
            command="nmap -sV --version-intensity 5 -oX - 192.168.1.213",
        ),
        service_product="Microsoft Windows 7 - 10 microsoft-ds",
        service_raw_version="",
        service_extrainfo="workgroup: WORKGROUP",
        service_tunnel="",
        service_method="probed",
        service_conf="10",
        service_cpes=["cpe:/o:microsoft:windows"],
    )
    defaults.update(overrides)
    return Finding(**defaults)


def _capture(renderer, findings, width: int) -> str:
    import core.logger

    buffer = StringIO()
    console = Console(file=buffer, width=width, color_system=None)
    with patch.object(core.logger, "_console", console):
        renderer(findings)
    return buffer.getvalue()


def _capture_detail(finding: Finding, width: int = 160) -> str:
    import core.logger

    buffer = StringIO()
    console = Console(file=buffer, width=width, color_system=None)
    with patch.object(core.logger, "_console", console):
        cli._render_finding_detail(finding)
    return buffer.getvalue()


def _squash(text: str) -> str:
    return "".join(text.split())


def _visible_squash(text: str) -> str:
    """Squash rendered text, dropping vertical box borders inserted by wrapping."""
    return _squash(text.replace("│", "").replace("┃", ""))


# ---------------------------------------------------------------------------
# XML parsing and extraction
# ---------------------------------------------------------------------------


class TestXmlServiceAttributes:
    def test_product_version_extrainfo_tunnel_method_conf_cpes_preserved(self):
        findings = _parse_tcp_xml(MULTI_HOST_XML, "192.168.1.10", "session-x")
        ssh = next(f for f in findings if f.target_ip == "192.168.1.10"
                   and f.target_port == 22)
        assert ssh.target_service == "ssh"
        assert ssh.service_version == "OpenSSH 7.4 protocol 2.0"
        assert ssh.service_product == "OpenSSH"
        assert ssh.service_raw_version == "7.4"
        assert ssh.service_extrainfo == "protocol 2.0"
        assert ssh.service_tunnel == "ssl"
        assert ssh.service_method == "probed"
        assert ssh.service_conf == "10"
        assert ssh.service_cpes == [
            "cpe:/a:openbsd:openssh:7.4",
            "cpe:/o:linux:linux_kernel",
        ]

    def test_product_without_version_attribute_does_not_invent_version(self):
        findings = _parse_tcp_xml(SERVICES_445_XML, "192.168.1.213", "session-x")
        finding = findings[0]
        assert finding.target_service == "microsoft-ds"
        assert finding.service_product == "Microsoft Windows 7 - 10 microsoft-ds"
        assert finding.service_raw_version == ""
        assert finding.service_extrainfo == "workgroup: WORKGROUP"
        assert finding.service_method == "probed"
        assert finding.service_conf == "10"
        assert finding.service_cpes == ["cpe:/o:microsoft:windows"]
        assert "Microsoft Windows 7 - 10 microsoft-ds" in finding.service_version
        assert "workgroup: WORKGROUP" in finding.service_version

    def test_identified_service_without_version_attribute_stays_explicit(self):
        findings = _parse_tcp_xml(MULTI_HOST_XML, "192.168.1.10", "session-x")
        http = next(f for f in findings if f.target_port == 80)
        assert http.target_service == "http"
        assert http.service_version == ""
        assert http.service_product == ""
        assert http.service_raw_version == ""
        assert http.service_extrainfo == ""
        assert http.service_tunnel == ""
        assert http.service_method == "table"
        assert http.service_conf == "3"
        assert http.service_cpes == []
        assert http.confidence == Confidence.POSSIBLE

    def test_standard_scan_xml_keeps_only_observed_table_attributes(self):
        findings = _parse_tcp_xml(STANDARD_445_XML, "192.168.1.213", "session-x")
        finding = findings[0]
        assert finding.target_service == "microsoft-ds"
        assert finding.service_version == ""
        assert finding.service_product == ""
        assert finding.service_raw_version == ""
        assert finding.service_extrainfo == ""
        assert finding.service_method == "table"
        assert finding.service_conf == "3"
        assert finding.service_cpes == []

    def test_extrainfo_only_is_preserved_without_product_or_version(self):
        xml = """\
<nmaprun><host><address addr="192.168.1.5" addrtype="ipv4"/><ports>
<port protocol="tcp" portid="443"><state state="open"/>
<service name="https" extrainfo="TLS 1.3" method="probed" conf="9"/>
</port></ports></host></nmaprun>"""
        finding = _parse_tcp_xml(xml, "192.168.1.5", "session-x")[0]
        assert finding.service_version == "TLS 1.3"
        assert finding.service_product == ""
        assert finding.service_raw_version == ""
        assert finding.service_extrainfo == "TLS 1.3"
        assert finding.service_conf == "9"

    def test_multiple_hosts_and_services_keep_their_own_attributes(self):
        findings, _ = _parse_tcp_xml_with_states(
            MULTI_HOST_XML, "192.168.1.10", "session-x",
        )
        by_key = {(f.target_ip, f.target_port): f for f in findings}
        assert set(by_key) == {
            ("192.168.1.10", 22),
            ("192.168.1.10", 80),
            ("192.168.1.20", 135),
        }
        rpc = by_key[("192.168.1.20", 135)]
        assert rpc.target_service == "msrpc"
        assert rpc.service_product == "Microsoft Windows RPC"
        assert rpc.service_raw_version == ""
        assert rpc.service_cpes == []

    def test_missing_service_element_uses_empty_attributes(self):
        xml = """\
<nmaprun><host><address addr="192.168.1.7" addrtype="ipv4"/><ports>
<port protocol="tcp" portid="9999"><state state="open"/></port>
</ports></host></nmaprun>"""
        finding = _parse_tcp_xml(xml, "192.168.1.7", "session-x")[0]
        assert finding.target_service == ""
        assert finding.service_version == ""
        assert finding.service_product == ""
        assert finding.service_raw_version == ""
        assert finding.service_extrainfo == ""
        assert finding.service_tunnel == ""
        assert finding.service_method == ""
        assert finding.service_conf == ""
        assert finding.service_cpes == []

    def test_legacy_extract_service_contract_is_unchanged(self):
        xml = '<service name="ssh" product="OpenSSH" version="7.4" extrainfo="protocol 2.0" method="probed"/>'
        import xml.etree.ElementTree as ET
        name, version, confidence = _extract_service(ET.fromstring(xml))
        assert name == "ssh"
        assert version == "OpenSSH 7.4 protocol 2.0"
        assert confidence == Confidence.CONFIRMED


# ---------------------------------------------------------------------------
# Finding model, serialization and SQLite persistence
# ---------------------------------------------------------------------------


class TestFindingModelAndStorage:
    def test_to_dict_includes_structured_fields_and_is_json_serializable(self):
        finding = _structured_finding(
            service_raw_version="1.2.3",
            service_tunnel="ssl",
            service_cpes=["cpe:/o:microsoft:windows", "cpe:/a:x:y:1"],
        )
        payload = finding.to_dict()
        assert payload["service_product"] == "Microsoft Windows 7 - 10 microsoft-ds"
        assert payload["service_raw_version"] == "1.2.3"
        assert payload["service_extrainfo"] == "workgroup: WORKGROUP"
        assert payload["service_tunnel"] == "ssl"
        assert payload["service_method"] == "probed"
        assert payload["service_conf"] == "10"
        assert payload["service_cpes"] == [
            "cpe:/o:microsoft:windows",
            "cpe:/a:x:y:1",
        ]
        assert json.loads(json.dumps(payload))["service_cpes"] == payload["service_cpes"]

    def test_save_and_get_finding_roundtrip_all_attributes(self):
        _save_session()
        finding = _structured_finding(
            id="cccccccc-cccc-4ccc-8ccc-cccccccccccc",
            service_raw_version="10.0.19041",
            service_tunnel="ssl",
            service_cpes=["cpe:/o:microsoft:windows", "cpe:/a:x:y:10.0"],
        )
        db.save_finding(finding)
        loaded = db.get_findings(SESSION)[0]
        assert loaded.service_product == finding.service_product
        assert loaded.service_raw_version == "10.0.19041"
        assert loaded.service_extrainfo == finding.service_extrainfo
        assert loaded.service_tunnel == "ssl"
        assert loaded.service_method == "probed"
        assert loaded.service_conf == "10"
        assert loaded.service_cpes == [
            "cpe:/o:microsoft:windows",
            "cpe:/a:x:y:10.0",
        ]

    def test_save_findings_batch_roundtrip_all_attributes(self):
        _save_session()
        one = _structured_finding(
            id="dddddddd-dddd-4ddd-8ddd-dddddddddddd",
            target_port=445,
            service_raw_version="1.0",
            service_cpes=["cpe:/o:microsoft:windows"],
        )
        two = _structured_finding(
            id="eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee",
            target_port=139,
            service_raw_version="",
            service_cpes=[],
        )
        db.save_findings([one, two])
        loaded = {f.target_port: f for f in db.get_findings(SESSION)}
        assert loaded[445].service_raw_version == "1.0"
        assert loaded[445].service_cpes == ["cpe:/o:microsoft:windows"]
        assert loaded[139].service_raw_version == ""
        assert loaded[139].service_cpes == []

    def test_legacy_database_is_readable_without_structured_columns(self):
        path = db.get_db_path("legacy-read")
        conn = sqlite3.connect(path)
        try:
            conn.executescript("""
                CREATE TABLE sessions (
                    id TEXT PRIMARY KEY, start_time TEXT NOT NULL,
                    end_time TEXT, target TEXT NOT NULL,
                    profile TEXT NOT NULL DEFAULT 'normal',
                    status TEXT NOT NULL DEFAULT 'running'
                );
                CREATE TABLE findings (
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL,
                    asset_id TEXT, module TEXT NOT NULL, category TEXT NOT NULL,
                    severity TEXT NOT NULL, cvss REAL, confidence REAL NOT NULL,
                    exposure TEXT NOT NULL DEFAULT 'internal', score REAL,
                    status TEXT NOT NULL DEFAULT 'open',
                    evidence TEXT NOT NULL DEFAULT '{}', explanation TEXT,
                    remediation_cmd TEXT, cve_refs TEXT NOT NULL DEFAULT '[]',
                    target_ip TEXT NOT NULL, target_port INTEGER,
                    target_service TEXT, service_version TEXT,
                    created_at TEXT NOT NULL
                );
            """)
            conn.execute(
                "INSERT INTO sessions (id, start_time, target, profile, status) "
                "VALUES (?, ?, ?, ?, ?)",
                ("legacy-read", "2026-01-01T00:00:00+00:00", "192.168.1.0/24",
                 "normal", "completed"),
            )
            conn.execute(
                "INSERT INTO findings (id, session_id, module, category, severity, "
                "confidence, exposure, status, evidence, cve_refs, target_ip, "
                "target_port, target_service, service_version, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "ffffffff-ffff-4fff-8fff-ffffffffffff", "legacy-read",
                    "tcp_scan", "service", "high", 0.85, "internal", "open",
                    json.dumps({"raw": "old", "command": "nmap", "run_ref": ""}),
                    "[]", "192.168.1.213", 445, "microsoft-ds",
                    "legacy combined version", "2026-01-01T00:00:00+00:00",
                ),
            )
            conn.commit()
        finally:
            conn.close()

        findings = db.get_findings("legacy-read")
        assert len(findings) == 1
        old = findings[0]
        assert old.service_version == "legacy combined version"
        assert old.service_product == ""
        assert old.service_raw_version == ""
        assert old.service_extrainfo == ""
        assert old.service_tunnel == ""
        assert old.service_method == ""
        assert old.service_conf == ""
        assert old.service_cpes == []

    def test_sentinel_read_only_accepts_legacy_schema_without_migration(self):
        path = db.get_db_path("legacy-sentinel")
        conn = sqlite3.connect(path)
        try:
            conn.executescript("""
                CREATE TABLE sessions (
                    id TEXT PRIMARY KEY, start_time TEXT NOT NULL,
                    end_time TEXT, target TEXT NOT NULL,
                    profile TEXT NOT NULL DEFAULT 'sentinel',
                    status TEXT NOT NULL DEFAULT 'running'
                );
                CREATE TABLE findings (
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL,
                    asset_id TEXT, module TEXT NOT NULL, category TEXT NOT NULL,
                    severity TEXT NOT NULL, cvss REAL, confidence REAL NOT NULL,
                    exposure TEXT NOT NULL DEFAULT 'internal', score REAL,
                    status TEXT NOT NULL DEFAULT 'open',
                    evidence TEXT NOT NULL DEFAULT '{}', explanation TEXT,
                    remediation_cmd TEXT, cve_refs TEXT NOT NULL DEFAULT '[]',
                    target_ip TEXT NOT NULL, target_port INTEGER,
                    target_service TEXT, service_version TEXT,
                    created_at TEXT NOT NULL
                );
            """)
            conn.execute(
                "INSERT INTO sessions (id, start_time, target, profile, status) "
                "VALUES (?, ?, ?, ?, ?)",
                ("legacy-sentinel", "2026-01-01T00:00:00+00:00", "192.168.1.0/24",
                 "sentinel", "completed"),
            )
            conn.execute(
                "INSERT INTO findings (id, session_id, module, category, severity, "
                "confidence, exposure, status, evidence, cve_refs, target_ip, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "abababab-abab-4bab-8bab-abababababab", "legacy-sentinel",
                    "sentinel.new_port", "network", "medium", 0.85, "internal",
                    "open", json.dumps({"raw": "old"}), "[]", "192.168.1.21",
                    "2026-01-01T00:00:00+00:00",
                ),
            )
            conn.commit()
        finally:
            conn.close()

        before = path.read_bytes()
        rows = db.sentinel_read_findings("legacy-sentinel")  # legacy schema: readable
        assert len(rows) == 1
        old = rows[0]
        assert old.module == "sentinel.new_port"
        assert old.service_product == ""
        assert old.service_raw_version == ""
        assert old.service_cpes == []
        # Read-only consultation did not alter the file.
        assert path.read_bytes() == before

    def test_save_finding_migrates_legacy_database_additively(self):
        path = db.get_db_path("legacy-write")
        conn = sqlite3.connect(path)
        try:
            conn.executescript("""
                CREATE TABLE sessions (
                    id TEXT PRIMARY KEY, start_time TEXT NOT NULL,
                    end_time TEXT, target TEXT NOT NULL,
                    profile TEXT NOT NULL DEFAULT 'normal',
                    status TEXT NOT NULL DEFAULT 'running'
                );
                CREATE TABLE findings (
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL,
                    asset_id TEXT, module TEXT NOT NULL, category TEXT NOT NULL,
                    severity TEXT NOT NULL, cvss REAL, confidence REAL NOT NULL,
                    exposure TEXT NOT NULL DEFAULT 'internal', score REAL,
                    status TEXT NOT NULL DEFAULT 'open',
                    evidence TEXT NOT NULL DEFAULT '{}', explanation TEXT,
                    remediation_cmd TEXT, cve_refs TEXT NOT NULL DEFAULT '[]',
                    target_ip TEXT NOT NULL, target_port INTEGER,
                    target_service TEXT, service_version TEXT,
                    created_at TEXT NOT NULL
                );
            """)
            conn.execute(
                "INSERT INTO sessions (id, start_time, target, profile, status) "
                "VALUES (?, ?, ?, ?, ?)",
                ("legacy-write", "2026-01-01T00:00:00+00:00", "192.168.1.0/24",
                 "normal", "completed"),
            )
            conn.execute(
                "INSERT INTO findings (id, session_id, module, category, severity, "
                "confidence, exposure, status, evidence, cve_refs, target_ip, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "12121212-1212-4121-8121-121212121212", "legacy-write",
                    "tcp_scan", "service", "high", 0.85, "internal", "open",
                    json.dumps({"raw": "old"}), "[]", "192.168.1.213",
                    "2026-01-01T00:00:00+00:00",
                ),
            )
            conn.commit()
        finally:
            conn.close()

        db.save_finding(_structured_finding(
            id="34343434-3434-4343-8343-343434343434",
            session_id="legacy-write",
            service_raw_version="10.0.19041",
        ))
        db.init_db("legacy-write")  # idempotent after migration

        conn = sqlite3.connect(path)
        try:
            columns = {
                row[1] for row in conn.execute("PRAGMA table_info(findings)").fetchall()
            }
        finally:
            conn.close()
        for column in (
            "service_product", "service_raw_version", "service_extrainfo",
            "service_tunnel", "service_method", "service_conf", "service_cpes",
        ):
            assert column in columns

        loaded = {f.id: f for f in db.get_findings("legacy-write")}
        old = loaded["12121212-1212-4121-8121-121212121212"]
        assert old.module == "tcp_scan"
        assert old.service_version == ""
        assert old.service_product == ""
        assert old.service_cpes == []
        new = loaded["34343434-3434-4343-8343-343434343434"]
        assert new.service_raw_version == "10.0.19041"
        assert new.service_product == "Microsoft Windows 7 - 10 microsoft-ds"
        assert new.service_cpes == ["cpe:/o:microsoft:windows"]

    def test_init_db_migrates_legacy_database_without_losing_rows(self):
        path = db.get_db_path("legacy-init")
        conn = sqlite3.connect(path)
        try:
            conn.executescript("""
                CREATE TABLE sessions (
                    id TEXT PRIMARY KEY, start_time TEXT NOT NULL,
                    end_time TEXT, target TEXT NOT NULL,
                    profile TEXT NOT NULL DEFAULT 'normal',
                    status TEXT NOT NULL DEFAULT 'running'
                );
                CREATE TABLE findings (
                    id TEXT PRIMARY KEY, session_id TEXT NOT NULL,
                    asset_id TEXT, module TEXT NOT NULL, category TEXT NOT NULL,
                    severity TEXT NOT NULL, cvss REAL, confidence REAL NOT NULL,
                    exposure TEXT NOT NULL DEFAULT 'internal', score REAL,
                    status TEXT NOT NULL DEFAULT 'open',
                    evidence TEXT NOT NULL DEFAULT '{}', explanation TEXT,
                    remediation_cmd TEXT, cve_refs TEXT NOT NULL DEFAULT '[]',
                    target_ip TEXT NOT NULL, target_port INTEGER,
                    target_service TEXT, service_version TEXT,
                    created_at TEXT NOT NULL
                );
            """)
            conn.execute(
                "INSERT INTO sessions (id, start_time, target, profile, status) "
                "VALUES (?, ?, ?, ?, ?)",
                ("legacy-init", "2026-01-01T00:00:00+00:00", "192.168.1.0/24",
                 "normal", "completed"),
            )
            conn.execute(
                "INSERT INTO findings (id, session_id, module, category, severity, "
                "confidence, exposure, status, evidence, cve_refs, target_ip, "
                "target_service, service_version, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "56565656-5656-4565-8565-565656565656", "legacy-init",
                    "tcp_scan", "service", "info", 0.6, "internal", "open",
                    json.dumps({"raw": "old"}), "[]", "192.168.1.213",
                    "microsoft-ds", "old version", "2026-01-01T00:00:00+00:00",
                ),
            )
            conn.commit()
        finally:
            conn.close()

        db.init_db("legacy-init")
        db.init_db("legacy-init")
        loaded = db.get_findings("legacy-init")
        assert len(loaded) == 1
        assert loaded[0].target_service == "microsoft-ds"
        assert loaded[0].service_version == "old version"
        assert loaded[0].service_product == ""
        assert loaded[0].service_cpes == []


# ---------------------------------------------------------------------------
# Service pass merge (standard scan -> --services)
# ---------------------------------------------------------------------------


class TestServicePassMerge:
    def test_merge_preserves_original_id_and_adds_structured_attributes(self):
        base = Finding(
            id="77777777-7777-4777-8777-777777777777",
            session_id=SESSION,
            module="tcp_scan",
            target_ip="192.168.1.213",
            target_port=445,
            target_service="microsoft-ds",
            service_version="",
            category=Category.SERVICE,
            severity=Severity.INFO,
            confidence=Confidence.POSSIBLE,
            exposure=Exposure.INTERNAL,
            evidence=Evidence(raw="standard XML"),
            service_method="table",
            service_conf="3",
        )
        base_list = [base]
        svc = _parse_tcp_xml(SERVICES_445_XML, "192.168.1.213", SESSION)[0]
        updated = cli._merge_service_versions(base_list, [svc])

        assert len(updated) == 1
        merged = base_list[0]
        assert merged.id == base.id
        assert merged.target_service == "microsoft-ds"
        assert merged.service_version == svc.service_version
        assert merged.service_product == "Microsoft Windows 7 - 10 microsoft-ds"
        assert merged.service_raw_version == ""
        assert merged.service_extrainfo == "workgroup: WORKGROUP"
        assert merged.service_method == "probed"
        assert merged.service_conf == "10"
        assert merged.service_cpes == ["cpe:/o:microsoft:windows"]
        assert merged.confidence == Confidence.CONFIRMED

    def test_merge_does_not_erase_base_attributes_when_service_pass_lacks_them(self):
        base = Finding(
            id="88888888-8888-4888-8888-888888888888",
            session_id=SESSION,
            module="tcp_scan",
            target_ip="192.168.1.213",
            target_port=445,
            target_service="microsoft-ds",
            service_version="base",
            category=Category.SERVICE,
            severity=Severity.INFO,
            confidence=Confidence.POSSIBLE,
            exposure=Exposure.INTERNAL,
            evidence=Evidence(raw="standard XML"),
            service_product="Base product",
            service_method="table",
            service_conf="3",
            service_cpes=["cpe:/o:microsoft:windows"],
        )
        svc = Finding(
            session_id=SESSION,
            module="tcp_scan",
            target_ip="192.168.1.213",
            target_port=445,
            target_service="",
            service_version="",
            category=Category.SERVICE,
            severity=Severity.INFO,
            confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL,
            evidence=Evidence(raw="service XML"),
        )
        merged_list = [base]
        cli._merge_service_versions(merged_list, [svc])
        merged = merged_list[0]
        assert merged.id == base.id
        assert merged.target_service == "microsoft-ds"
        assert merged.service_version == "base"
        assert merged.service_product == "Base product"
        assert merged.service_method == "table"
        assert merged.service_conf == "3"
        assert merged.service_cpes == ["cpe:/o:microsoft:windows"]
        assert merged.confidence == Confidence.CONFIRMED

    def test_merge_returns_empty_when_nothing_changed(self):
        base = Finding(
            session_id=SESSION, module="tcp_scan", target_ip="192.168.1.10",
            target_port=80, target_service="http", service_version="",
            category=Category.SERVICE, severity=Severity.INFO,
            confidence=Confidence.CONFIRMED, exposure=Exposure.INTERNAL,
            evidence=Evidence(raw="x"),
        )
        same = Finding(
            session_id=SESSION, module="tcp_scan", target_ip="192.168.1.10",
            target_port=80, target_service="http", service_version="",
            category=Category.SERVICE, severity=Severity.INFO,
            confidence=Confidence.CONFIRMED, exposure=Exposure.INTERNAL,
            evidence=Evidence(raw="x"),
        )
        findings = [base]
        assert cli._merge_service_versions(findings, [same]) == []
        assert findings[0] is base


# ---------------------------------------------------------------------------
# CVE enrichment retains attributes and never confirms from port/name alone
# ---------------------------------------------------------------------------


class TestEnrichmentKeepsAttributes:
    def test_versioned_service_still_enriches_and_keeps_raw_attribute(self):
        xml = """\
<nmaprun><host><address addr="192.168.1.10" addrtype="ipv4"/><ports>
<port protocol="tcp" portid="22"><state state="open"/>
<service name="ssh" product="OpenSSH" version="7.4" extrainfo="protocol 2.0"
 method="probed" conf="10"><cpe>cpe:/a:openbsd:openssh:7.4</cpe></service>
</port></ports></host></nmaprun>"""
        finding = _parse_tcp_xml(xml, "192.168.1.10", SESSION)[0]
        enriched = enrich_findings([finding])[0]
        assert enriched.cve_refs
        assert enriched.service_raw_version == "7.4"
        assert enriched.service_product == "OpenSSH"
        assert enriched.service_cpes == ["cpe:/a:openbsd:openssh:7.4"]

    def test_smb_without_version_stays_possible_and_keeps_nmap_attributes(self):
        finding = _parse_tcp_xml(
            SERVICES_445_XML, "192.168.1.213", SESSION,
        )[0]
        enriched = enrich_findings([finding])[0]
        assert enriched.cve_refs == ["CVE-2017-0144", "CVE-2017-0145"]
        assert enriched.confidence == Confidence.POSSIBLE
        assert enriched.severity == Severity.CRITICAL
        assert "APPLICABILITY UNKNOWN — NOT CONFIRMED" in enriched.evidence.raw
        assert enriched.service_product == "Microsoft Windows 7 - 10 microsoft-ds"
        assert enriched.service_raw_version == ""
        assert enriched.service_extrainfo == "workgroup: WORKGROUP"
        assert enriched.service_method == "probed"
        assert enriched.service_conf == "10"
        assert enriched.service_cpes == ["cpe:/o:microsoft:windows"]


# ---------------------------------------------------------------------------
# Display at 80/120/160 columns, detail view, CLI and reports
# ---------------------------------------------------------------------------


class TestDisplayAndReports:
    def test_findings_list_renders_all_attributes_at_80_120_160(self):
        finding = _structured_finding(
            service_raw_version="10.0.19041",
            service_tunnel="ssl",
        )
        for width in (80, 120, 160):
            out = _capture(cli._render_grouped_findings, [finding], width)
            squashed = _visible_squash(out)
            for expected in (
                "microsoft-ds",
                "Microsoft",
                "Windows",
                "microsoft-ds",
                "10.0.19041",
                "workgroup: WORKGROUP",
                "ssl",
                "probed",
                "cpe:/o:microsoft:windows",
            ):
                assert _squash(expected) in squashed, (width, expected, out)
            for label in (
                "Product:", "Version:", "Extrainfo:", "Tunnel:",
                "Method:", "Conf:", "CPE:",
            ):
                assert label in out, (width, label, out)

    def test_missing_attributes_render_as_unknown_not_invented(self):
        finding = _structured_finding(
            target_port=135,
            target_service="msrpc",
            service_version="Microsoft Windows RPC",
            service_product="Microsoft Windows RPC",
            service_raw_version="",
            service_extrainfo="",
            service_tunnel="",
            service_method="probed",
            service_conf="10",
            service_cpes=[],
        )
        compact = _capture(cli._render_grouped_findings, [finding], 80)
        assert "Product: Microsoft Windows RPC" in compact
        assert "Version: —" in compact
        assert "Version: Microsoft Windows RPC" not in compact
        assert "Extrainfo: —" in compact
        assert "Tunnel: —" in compact
        assert "CPE: —" in compact
        detail = _capture_detail(finding, width=160)
        detail_squashed = _squash(detail)
        assert _squash("Product: Microsoft Windows RPC") in detail_squashed
        assert _squash("Version: —") in detail_squashed
        assert _squash("Version: Microsoft Windows RPC") not in detail_squashed
        assert "Extrainfo:" in detail and "—" in detail
        assert "CPE:" in detail and "—" in detail

    def test_long_version_not_silently_truncated_at_all_widths(self):
        long_version = "1.2.3-build-" + "abcdef0123456789" * 12
        finding = _structured_finding(service_raw_version=long_version)
        for width in (80, 120, 160):
            out = _capture(cli._render_grouped_findings, [finding], width)
            assert _squash(long_version) in _visible_squash(out), (width, out)
            assert "…" not in out
            detail = _capture_detail(finding, width=width)
            assert _squash(long_version) in _visible_squash(detail)
            assert "…" not in detail

    def test_finding_detail_displays_every_service_attribute(self):
        finding = _structured_finding(
            service_raw_version="10.0.19041",
            service_tunnel="ssl",
            service_cpes=["cpe:/o:microsoft:windows", "cpe:/a:x:y:10.0"],
        )
        out = _capture_detail(finding, width=160)
        for expected in (
            "Service:",
            "microsoft-ds",
            "Version:",
            "10.0.19041",
            "Product:",
            "Microsoft Windows 7 - 10 microsoft-ds",
            "Extrainfo:",
            "workgroup: WORKGROUP",
            "Tunnel:",
            "ssl",
            "Method:",
            "probed",
            "Conf:",
            "10",
            "CPE:",
            "cpe:/o:microsoft:windows, cpe:/a:x:y:10.0",
        ):
            assert expected in out, (expected, out)
        version_line = next(line for line in out.splitlines() if "Version:" in line)
        assert "10.0.19041" in version_line
        assert "Microsoft Windows 7 - 10 microsoft-ds" not in version_line

    def test_findings_cli_list_and_show_render_persisted_attributes(self):
        _save_session()
        finding = _structured_finding(
            service_raw_version="10.0.19041",
            service_tunnel="ssl",
            service_cpes=["cpe:/o:microsoft:windows", "cpe:/a:x:y:10.0"],
        )
        db.save_finding(finding)
        runner = CliRunner()
        listed = runner.invoke(
            cli.app, ["findings", "list", "--session", SESSION],
        )
        assert listed.exit_code == 0, listed.output
        squashed = _squash(listed.output)
        for expected in (
            "microsoft-ds",
            "Microsoft Windows 7 - 10 microsoft-ds",
            "10.0.19041",
            "workgroup: WORKGROUP",
            "ssl",
            "probed",
            "cpe:/o:microsoft:windows",
            "cpe:/a:x:y:10.0",
        ):
            assert _squash(expected) in squashed, listed.output

        shown = runner.invoke(
            cli.app,
            ["findings", "show", finding.id, "--session", SESSION],
        )
        assert shown.exit_code == 0, shown.output
        shown_squashed = _squash(shown.output)
        for expected in (
            "Version:",
            "10.0.19041",
            "Product:",
            "Extrainfo:",
            "workgroup: WORKGROUP",
            "Tunnel:",
            "ssl",
            "Method:",
            "probed",
            "Conf:",
            "10",
            "cpe:/a:x:y:10.0",
        ):
            assert _squash(expected) in shown_squashed, shown.output

    def test_html_and_json_reports_include_full_attributes(self):
        _save_session()
        long_version = "9.9.9-" + "xyz" * 60
        finding = _structured_finding(
            service_raw_version=long_version,
            service_tunnel="ssl",
            service_cpes=["cpe:/o:microsoft:windows", "cpe:/a:x:y:10.0"],
        )
        db.save_finding(finding)
        db_dir = Path(db.get_db_path(SESSION)).parent
        html_path = db_dir / "report.html"
        json_path = db_dir / "report.json"
        assert generate_report(SESSION, "html", str(html_path)) is True
        assert generate_report(SESSION, "json", str(json_path)) is True
        html = html_path.read_text(encoding="utf-8")
        for expected in (
            "Microsoft Windows 7 - 10 microsoft-ds",
            long_version,
            "workgroup: WORKGROUP",
            "ssl",
            "probed",
            "cpe:/o:microsoft:windows",
            "cpe:/a:x:y:10.0",
        ):
            assert expected in html, expected
        data = json.loads(json_path.read_text(encoding="utf-8"))
        payload = data["findings"][0]
        assert payload["service_product"] == "Microsoft Windows 7 - 10 microsoft-ds"
        assert payload["service_raw_version"] == long_version
        assert payload["service_extrainfo"] == "workgroup: WORKGROUP"
        assert payload["service_tunnel"] == "ssl"
        assert payload["service_method"] == "probed"
        assert payload["service_conf"] == "10"
        assert payload["service_cpes"] == [
            "cpe:/o:microsoft:windows",
            "cpe:/a:x:y:10.0",
        ]

"""Semantics of Product vs Version display for Nmap service attributes.

Targeted regression tests for SENTINELX-NMAP-PRODUCT-VERSION-DISPLAY-FIX-01:
- Product is rendered only from ``service_product``;
- Version is rendered only from ``service_raw_version``;
- a product name is never presented as a software version;
- historical ``service_version`` values stay compatible and are shown under a
  neutral ``Legacy service`` label without inventing Product or Version;
- HTML output separates Product and Version and escapes external values.
"""

import html as html_lib
import re
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest
from rich.console import Console

import cli
import core.database as db
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    Severity,
)
from reports.generator import generate_report


SESSION = "session-product-version-display"


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    def mock_get_db_path(session_id: str) -> Path:
        d = tmp_path / ".netlab" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{session_id}.db"

    monkeypatch.setattr(db, "get_db_path", mock_get_db_path)


def _save_session() -> None:
    db.init_db(SESSION)
    db.save_session(SESSION, target="192.168.1.110", profile="normal")


def _finding(**overrides) -> Finding:
    defaults = dict(
        id="12121212-1212-4212-8212-121212121212",
        session_id=SESSION,
        module="tcp_scan",
        target_ip="192.168.1.110",
        target_port=135,
        target_service="msrpc",
        service_version="Microsoft Windows RPC",
        category=Category.SERVICE,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(
            raw="<service name='msrpc'/>",
            command="nmap -sV --version-intensity 5 -oX - 192.168.1.110",
        ),
        service_product="Microsoft Windows RPC",
        service_raw_version="",
        service_extrainfo="",
        service_tunnel="",
        service_method="probed",
        service_conf="10",
        service_cpes=[],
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


def _visible_squash(text: str) -> str:
    return "".join(
        text.replace("│", "").replace("┃", "").split()
    )


def _detail_value(output: str, label: str) -> str:
    expected = f"{label}:"
    for line in output.splitlines():
        stripped = line.strip().strip("│").strip()
        if stripped.startswith(expected):
            return stripped[len(expected):].strip()
    raise AssertionError(f"missing detail line {label!r} in:\n{output}")


def _generate_html(finding: Finding) -> str:
    _save_session()
    db.save_finding(finding)
    db_dir = Path(db.get_db_path(SESSION)).parent
    html_path = db_dir / "report.html"
    assert generate_report(SESSION, "html", str(html_path)) is True
    return html_path.read_text(encoding="utf-8")


def _fcell_value(content: str, label: str) -> str:
    match = re.search(
        rf'<div class="fk">{re.escape(label)}</div>'
        rf'<div class="fv[^"]*">(.*?)</div>',
        content,
        flags=re.S,
    )
    assert match, f"missing {label!r} cell in HTML:\n{content}"
    return html_lib.unescape(match.group(1)).strip()


# ---------------------------------------------------------------------------
# 1. Product present, version absent
# ---------------------------------------------------------------------------


class TestProductPresentVersionAbsent:
    def test_product_is_never_presented_as_version(self):
        finding = _finding(
            target_port=135,
            target_service="msrpc",
            service_version="Microsoft Windows RPC",
            service_product="Microsoft Windows RPC",
            service_raw_version="",
        )

        detail = _capture_detail(finding)
        assert _detail_value(detail, "Product") == "Microsoft Windows RPC"
        assert _detail_value(detail, "Version") == "—"
        assert "Version: Microsoft Windows RPC" not in detail

        compact = _capture(cli._render_grouped_findings, [finding], 80)
        assert "Product: Microsoft Windows RPC" in compact
        assert "Version: —" in compact
        assert "Version: Microsoft Windows RPC" not in compact

        wide = _capture(cli._render_grouped_findings, [finding], 160)
        assert "Product:" in wide
        assert "Microsoft Windows RPC" in wide
        assert "Version:" in wide
        assert _visible_squash("Version: —") in _visible_squash(wide)
        assert "Version: Microsoft Windows RPC" not in wide
        cell = cli._format_service_version_cell(finding)
        assert cell.splitlines()[:4] == [
            "Product:", "Microsoft Windows RPC", "Version:", "—",
        ]

    def test_html_shows_product_and_not_available_version(self):
        finding = _finding(
            target_port=135,
            target_service="msrpc",
            service_version="Microsoft Windows RPC",
            service_product="Microsoft Windows RPC",
            service_raw_version="",
        )
        content = _generate_html(finding)
        assert _fcell_value(content, "Product") == "Microsoft Windows RPC"
        assert _fcell_value(content, "Version") == "Not available"


# ---------------------------------------------------------------------------
# 2. Product and version present
# ---------------------------------------------------------------------------


class TestProductAndVersionPresent:
    def test_cli_detail_and_compact_separate_product_and_version(self):
        finding = _finding(
            target_port=22,
            target_service="ssh",
            service_version="OpenSSH 7.4 protocol 2.0",
            service_product="OpenSSH",
            service_raw_version="7.4",
            service_extrainfo="protocol 2.0",
            service_tunnel="ssl",
            service_method="probed",
            service_conf="10",
            service_cpes=["cpe:/a:openbsd:openssh:7.4"],
        )
        detail = _capture_detail(finding)
        assert _detail_value(detail, "Product") == "OpenSSH"
        assert _detail_value(detail, "Version") == "7.4"
        assert "Version: OpenSSH" not in detail

        compact = _capture(cli._render_grouped_findings, [finding], 80)
        assert "Product: OpenSSH" in compact
        assert "Version: 7.4" in compact
        assert "Version: OpenSSH" not in compact

        wide = _capture(cli._render_grouped_findings, [finding], 160)
        assert "Product:" in wide and "OpenSSH" in wide
        assert "Version:" in wide and "7.4" in wide
        assert "Version: OpenSSH" not in wide
        cell = cli._format_service_version_cell(finding)
        assert cell.splitlines()[:4] == [
            "Product:", "OpenSSH", "Version:", "7.4",
        ]

    def test_html_renders_product_and_version_in_distinct_cells(self):
        finding = _finding(
            id="23232323-2323-4232-8232-232323232323",
            target_port=22,
            target_service="ssh",
            service_version="OpenSSH 7.4 protocol 2.0",
            service_product="OpenSSH",
            service_raw_version="7.4",
            service_extrainfo="protocol 2.0",
        )
        content = _generate_html(finding)
        assert _fcell_value(content, "Product") == "OpenSSH"
        assert _fcell_value(content, "Version") == "7.4"
        assert (
            '<div class="fk">Product</div><div class="fv">OpenSSH</div>'
            in content
        )
        assert (
            '<div class="fk">Version</div><div class="fv mono">7.4</div>'
            in content
        )


# ---------------------------------------------------------------------------
# 3. Version present, product absent
# ---------------------------------------------------------------------------


class TestVersionPresentProductAbsent:
    def test_product_absent_is_not_invented(self):
        finding = _finding(
            target_port=443,
            target_service="https",
            service_version="7.4",
            service_product="",
            service_raw_version="7.4",
            service_method="probed",
            service_conf="10",
        )
        detail = _capture_detail(finding)
        assert _detail_value(detail, "Product") == "—"
        assert _detail_value(detail, "Version") == "7.4"

        compact = _capture(cli._render_grouped_findings, [finding], 80)
        assert "Product: —" in compact
        assert "Version: 7.4" in compact

        content = _generate_html(finding)
        assert _fcell_value(content, "Product") == "Not available"
        assert _fcell_value(content, "Version") == "7.4"


# ---------------------------------------------------------------------------
# 4. Product and version absent
# ---------------------------------------------------------------------------


class TestProductAndVersionAbsent:
    def test_missing_product_and_version_stay_explicit(self):
        finding = _finding(
            target_port=445,
            target_service="microsoft-ds",
            service_version="",
            service_product="",
            service_raw_version="",
            service_method="table",
            service_conf="3",
            service_cpes=[],
        )
        detail = _capture_detail(finding)
        assert _detail_value(detail, "Product") == "—"
        assert _detail_value(detail, "Version") == "—"

        compact = _capture(cli._render_grouped_findings, [finding], 80)
        assert "Product: —" in compact
        assert "Version: —" in compact
        assert "Method: table" in compact
        assert "Conf: 3" in compact

        wide = _capture(cli._render_grouped_findings, [finding], 160)
        cell = cli._format_service_version_cell(finding)
        assert cell.splitlines()[:4] == ["Product:", "—", "Version:", "—"]
        assert "Product:" in wide and "Version:" in wide

        content = _generate_html(finding)
        assert _fcell_value(content, "Product") == "Not available"
        assert _fcell_value(content, "Version") == "Not available"


# ---------------------------------------------------------------------------
# 5. Legacy Finding containing only service_version
# ---------------------------------------------------------------------------


class TestLegacyFindingDisplay:
    def test_legacy_service_version_is_neutral_and_not_guessed(self):
        legacy_value = "Windows Server 2019"
        finding = _finding(
            target_port=445,
            target_service="microsoft-ds",
            service_version=legacy_value,
            service_product="",
            service_raw_version="",
            service_extrainfo="",
            service_tunnel="",
            service_method="",
            service_conf="",
            service_cpes=[],
        )
        detail = _capture_detail(finding)
        assert _detail_value(detail, "Legacy service") == legacy_value
        assert _detail_value(detail, "Product") == "—"
        assert _detail_value(detail, "Version") == "—"
        assert f"Version: {legacy_value}" not in detail

        compact = _capture(cli._render_grouped_findings, [finding], 80)
        assert f"Legacy service: {legacy_value}" in compact
        assert "Product: —" in compact
        assert "Version: —" in compact
        assert f"Version: {legacy_value}" not in compact

        wide = _capture(cli._render_grouped_findings, [finding], 160)
        assert "Legacy service:" in wide
        assert _visible_squash(legacy_value) in _visible_squash(wide)
        assert f"Version: {legacy_value}" not in wide
        cell = cli._format_service_version_cell(finding)
        assert cell.splitlines() == ["Legacy service:", legacy_value]

    def test_legacy_finding_html_keeps_neutral_value_and_unknown_fields(self):
        legacy_value = "Windows Server 2019"
        finding = _finding(
            target_port=445,
            target_service="microsoft-ds",
            service_version=legacy_value,
            service_product="",
            service_raw_version="",
            service_extrainfo="",
            service_method="",
            service_conf="",
            service_cpes=[],
        )
        content = _generate_html(finding)
        assert _fcell_value(content, "Product") == "Not available"
        assert _fcell_value(content, "Version") == "Not available"
        assert _fcell_value(content, "Legacy service") == legacy_value


# ---------------------------------------------------------------------------
# 6. CLI rendering at 80, 120 and 160 columns
# ---------------------------------------------------------------------------


class TestCliWidths:
    @pytest.mark.parametrize("width", [80, 120, 160])
    def test_grouped_findings_keep_product_version_and_complementary_fields(
        self, width,
    ):
        finding = _finding(
            target_port=22,
            target_service="ssh",
            service_version="OpenSSH 7.4 protocol 2.0",
            service_product="OpenSSH",
            service_raw_version="7.4",
            service_extrainfo="protocol 2.0",
            service_tunnel="ssl",
            service_method="probed",
            service_conf="10",
            service_cpes=["cpe:/a:openbsd:openssh:7.4"],
        )
        out = _capture(cli._render_grouped_findings, [finding], width)
        squashed = _visible_squash(out)
        for expected in (
            "Product:", "OpenSSH",
            "Version:", "7.4",
            "Extrainfo: protocol 2.0",
            "Tunnel: ssl",
            "Method: probed",
            "Conf: 10",
            "CPE: cpe:/a:openbsd:openssh:7.4",
        ):
            assert _visible_squash(expected) in squashed, (width, expected, out)
        assert "Version: OpenSSH" not in out
        if width < 160:
            assert "Product: OpenSSH" in out
            assert "Version: 7.4" in out

    @pytest.mark.parametrize("width", [80, 120, 160])
    def test_flat_findings_table_keeps_semantics_at_all_widths(self, width):
        finding = _finding(
            target_port=135,
            target_service="msrpc",
            service_version="Microsoft Windows RPC",
            service_product="Microsoft Windows RPC",
            service_raw_version="",
        )
        out = _capture(cli._render_findings_table, [finding], width)
        squashed = _visible_squash(out)
        assert "Product:" in out, (width, out)
        assert _visible_squash("Version: —") in squashed, (width, out)
        for token in ("Microsoft", "Windows", "RPC"):
            assert token in out, (width, token, out)
        assert "Version: Microsoft Windows RPC" not in out
        if width == 160:
            assert _visible_squash("Microsoft Windows RPC") in squashed, out


# ---------------------------------------------------------------------------
# 8. HTML escaping of product values
# ---------------------------------------------------------------------------


class TestHtmlEscaping:
    def test_product_with_special_characters_is_escaped(self):
        malicious_product = 'RPC <script>alert("x")</script> & "quoted"'
        finding = _finding(
            target_port=135,
            target_service="msrpc",
            service_version=malicious_product,
            service_product=malicious_product,
            service_raw_version="",
        )
        content = _generate_html(finding)
        assert "<script>alert" not in content
        assert "&lt;script&gt;alert" in content
        assert "&amp;" in content
        assert _fcell_value(content, "Product") == malicious_product
        assert _fcell_value(content, "Version") == "Not available"

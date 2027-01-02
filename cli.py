"""
cli.py — Typer entry point for SentinelX NetLab V1

Rules enforced here:
- Typer only — never argparse, never click
- ZERO business logic — orchestrates calls, formats output, exits
- ZERO import sqlite3
- ZERO print() — display via core/logger.py
- All scan actions require explicit (y/n) confirmation before execution
  (or --yes/-y to confirm the entire pipeline at once)
"""

from __future__ import annotations

import dataclasses
import datetime
import hashlib
import ipaddress
import json
import shlex
import uuid
from copy import copy
from dataclasses import dataclass, field
from datetime import timezone
from typing import TYPE_CHECKING, Dict, List, Optional

import typer
from typer.core import TyperCommand, TyperGroup
from rich import box
from rich.markup import escape
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from core.dependencies import (
    ENUM4LINUX_NG_TOOL_NAME,
    STATUS_AVAILABLE,
    STATUS_DEPENDENCIES_MISSING,
    STATUS_INVALID,
    STATUS_NOT_EXECUTABLE,
    STATUS_NOT_FOUND,
    DependencyCheck,
    FunctionCheck,
    check_environment,
    check_functions,
    check_optional_tools,
    check_status,
    environment_ready,
    inspect_enum4linux_ng,
    save_enum4linux_ng_user_path,
    validate_enum4linux_ng_user_path,
)
from core.finding import (
    Category,
    Confidence,
    Evidence,
    Exposure,
    Finding,
    FindingStatus,
    Severity,
    format_finding_id,
)
from core.logger import display
from core.nmap_privileges import PRIVILEGED_NMAP_NOTICE, privilege_notice_required
from core.scan_context import (
    Attribution,
    Completeness,
    ObservedPortState,
    PortProtocol,
    StateOrigin,
    is_valid_port,
)
from core.scan_phase import (
    ScanPhaseResult,
    closure_proven,
    defect_summary,
    expand_scope,
)
from core.session_lock import SessionBusyError, acquire_session_lock
from core.target_validation import TargetValidationError, validate_target
from core.user_paths import (
    CredentialHomeError,
    CredentialPrivilegeError,
    require_unprivileged_credentials,
)

if TYPE_CHECKING:
    from contextlib import AbstractContextManager
    from core.credential_vault import CredentialVault
    from detect.default_creds import CheckReport

# ---------------------------------------------------------------------------
# Version
# ---------------------------------------------------------------------------

from importlib.metadata import PackageNotFoundError as _PackageNotFoundError
from importlib.metadata import version as _pkg_version

try:
    VERSION: str = _pkg_version("sentinelx")
except _PackageNotFoundError:
    VERSION = "0.1.0-dev"

# ---------------------------------------------------------------------------
# Pipeline result — in-memory scan status (no new DB table needed)
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    name: str
    status: str                         # "ok" | "partial" | "failed"
    detail: str = ""
    failed_hosts: List[str] = field(default_factory=list)

    def icon(self) -> str:
        return {
            "ok": "✓",
            "empty": "○",
            "cancelled": "–",
            "partial": "⚠",
            "failed": "✗",
        }.get(self.status, "?")

    def color(self) -> str:
        return {
            "ok": "green",
            "empty": "yellow",
            "cancelled": "yellow",
            "partial": "yellow",
            "failed": "red",
        }.get(self.status, "white")


@dataclass
class PipelineResult:
    steps: List[StepResult] = field(default_factory=list)
    session_id: str = ""
    findings_count: int = 0
    global_score: Optional[float] = None
    current_findings: List[Finding] = field(default_factory=list)
    session_findings: Optional[List[Finding]] = None
    phase_results: List[ScanPhaseResult] = field(default_factory=list)
    active_ips: List[str] = field(default_factory=list)

    def add(self, name: str, status: str, detail: str = "", failed_hosts=None) -> StepResult:
        sr = StepResult(name, status, detail, failed_hosts or [])
        self.steps.append(sr)
        return sr

    @property
    def overall_status(self) -> str:
        critical_failed = any(
            s.status == "failed"
            for s in self.steps
            if s.name in ("session", "discover")
        )
        if critical_failed:
            return "FAILED"
        if any(s.status in ("partial", "failed", "cancelled") for s in self.steps):
            return "PARTIAL"
        return "SUCCESS"

    @property
    def failure_count(self) -> int:
        return sum(
            1 for s in self.steps
            if s.status in ("partial", "failed")
        )

    def exit_code(self, strict: bool = False) -> int:
        """Return the process exit code for this pipeline result.

        Default behaviour is unchanged for automation compatibility: only a
        failure exits non-zero. --strict-exit opts into distinct codes:
        2 for an empty discovery, 3 for a partial pipeline (SCAN-01 D-9).
        """
        if self.overall_status == "FAILED":
            return 1
        if not strict:
            return 0
        if any(s.name == "discover" and s.status == "empty" for s in self.steps):
            return 2
        if self.overall_status == "PARTIAL":
            return 3
        return 0


def _persist_scan_run_detail(
    session_id: str,
    result: PipelineResult,
    ip: str,
    phase: str,
    phase_result,
) -> None:
    """Persist the honest proof row of one real scanner execution (D-8).

    No row is written when no phase result exists: an absent execution stays
    UNKNOWN instead of being replaced by a fabricated proof.
    """
    if phase_result is None:
        return
    result.phase_results.append(phase_result)
    try:
        from core.database import save_scan_run_detail

        save_scan_run_detail(
            session_id,
            target_ip=ip,
            phase=phase,
            protocol=phase_result.protocol.value,
            run_ref=phase_result.run_ref,
            completeness=phase_result.completeness.value,
            argv_redacted=shlex.join(phase_result.invoked_argv),
            returncode=phase_result.process_rc,
            scope_signature=phase_result.scope_signature,
            defect_reasons=",".join(defect_summary(phase_result.defects)),
            timed_out=phase_result.timed_out,
            cancelled=phase_result.cancelled,
            launch_error=phase_result.launch_error,
        )
    except Exception as exc:
        # Proof persistence must not turn a completed scan into a failure,
        # but it must stay observable.
        display(f"[yellow]Warning: scan proof could not be stored for "
                f"{escape(ip)} ({phase}): {escape(str(exc))}[/yellow]")


# ---------------------------------------------------------------------------
# App + sub-apps
# ---------------------------------------------------------------------------

def _sentinel_help_view(command, prefix):
    """Return a rendering-only copy; never mutate the shared command or epilog."""
    view = copy(command)
    if view.epilog:
        view.epilog = view.epilog.replace("netlab sentinel", prefix)
    return view


class SentinelHelpGroup(TyperGroup):
    def format_help(self, ctx, formatter):
        view = _sentinel_help_view(self, ctx.command_path)
        TyperGroup.format_help(view, ctx, formatter)


class SentinelHelpCommand(TyperCommand):
    def format_help(self, ctx, formatter):
        view = _sentinel_help_view(self, ctx.parent.command_path)
        TyperCommand.format_help(view, ctx, formatter)


SCAN_EXAMPLES = """Afficher l’aide et scanner une machine autorisée (confirmations interactives) :
netlab scan --help
netlab scan --target 192.168.1.10
Approfondir un scan : détection des versions de services puis du système :
netlab scan --target 192.168.1.10 --services
netlab scan --target 192.168.1.10 --os
netlab scan --target 192.168.1.10 --services --os
Scan progressif interactif (scan standard, puis -sV et -O proposés) :
netlab auto_scan --target 192.168.1.10
"""

FINDINGS_EXAMPLES = """Remplacer SESSION_ID par l’identifiant affiché dans le bilan du scan :
netlab findings list --session SESSION_ID
"""

START_EXAMPLES = """Surveiller un réseau autorisé dans le terminal courant, puis le garder ouvert :
netlab sentinel start --target 192.168.1.0/24
"""

STATUS_EXAMPLES = """Dans un second terminal, remplacer NETWORK_ID par le Network ID affiché au démarrage.
Ce n’est ni le CIDR surveillé, ni le SESSION_ID des Findings :
netlab sentinel status --network NETWORK_ID
"""

STOP_EXAMPLES = """Dans un second terminal, demander l’arrêt du réseau désigné par son Network ID :
netlab sentinel stop --network NETWORK_ID --timeout 30
"""

SENTINEL_EXAMPLES = (
    "Exemples d’utilisation\n\n"
    "Utilisez le point d’entrée indiqué dans ces exemples.\n"
    "Utilisez uniquement un réseau autorisé et adaptez le CIDR à votre laboratoire.\n\n"
    + START_EXAMPLES + "\n" + STATUS_EXAMPLES + "\n" + STOP_EXAMPLES
)

CLI_EXAMPLES = (
    "Exemples d’utilisation\n\n"
    "Interface officielle : netlab. Ces exemples ne vérifient pas son installation.\n"
    "Scannez uniquement une cible autorisée ; adaptez ce réseau privé à votre laboratoire.\n\n"
    + SCAN_EXAMPLES + "\n" + FINDINGS_EXAMPLES + "\n"
    + START_EXAMPLES + "\n" + STATUS_EXAMPLES + "\n" + STOP_EXAMPLES
)

app = typer.Typer(
    name="netlab",
    help="SentinelX NetLab V1 — audit réseau pédagogique.",
    epilog=CLI_EXAMPLES,
    no_args_is_help=True,
)

findings_app = typer.Typer(help="Consulter les Findings d’une session explicite.")
sentinel_app = typer.Typer(
    cls=SentinelHelpGroup,
    help="Apprendre une baseline et surveiller les changements du réseau.",
    epilog=SENTINEL_EXAMPLES,
)
report_app   = typer.Typer(help="Generate reports from a session.")
cleanup_app  = typer.Typer(help="Clean up lab artifacts and old sessions.")
config_app   = typer.Typer(help="Read and write NetLab configuration.")
tools_app    = typer.Typer(help="Manage external tool locations (user configuration).")
update_app   = typer.Typer(help="Check and apply Git repository updates (fast-forward only).")
schedule_app = typer.Typer(help="Manage the weekly read-only repository update check (systemd --user timer).")

app.add_typer(findings_app, name="findings")
app.add_typer(sentinel_app, name="sentinel")
app.add_typer(report_app,   name="report")
app.add_typer(cleanup_app,  name="cleanup")
app.add_typer(config_app,   name="config")
app.add_typer(tools_app,    name="tools")
app.add_typer(update_app,   name="update")
update_app.add_typer(schedule_app, name="schedule")


# ---------------------------------------------------------------------------
# Version callback
# ---------------------------------------------------------------------------

def version_callback(value: bool) -> None:
    if value:
        display(f"NetLab version [bold]{VERSION}[/bold]")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", "-v",
        callback=version_callback, is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    """SentinelX NetLab — audit réseau pédagogique. Voir les exemples ci-dessous."""


# ---------------------------------------------------------------------------
# netlab doctor
# ---------------------------------------------------------------------------

@app.command()
def doctor() -> None:
    """Verify that Python, nmap, and ~/.netlab/ are ready for a scan."""
    checks = check_environment()
    _render_doctor_report(checks)
    _render_function_report(check_functions())
    _render_managed_external_tools(inspect_enum4linux_ng())
    _render_optional_tools(check_optional_tools())
    if not environment_ready(checks):
        display(
            "[red]Environment is not ready.[/red] "
            "Install missing tools and ensure Python >= 3.11 before running a scan."
        )
        raise typer.Exit(code=1)
    display("[green]Environment is ready.[/green]")


def _render_doctor_report(checks: List[DependencyCheck]) -> None:
    table = Table(title="NetLab environment check", box=box.ROUNDED)
    table.add_column("Name", style="bold")
    table.add_column("Present")
    table.add_column("Version")
    table.add_column("Status")
    for check in checks:
        table.add_row(
            check.name,
            "yes" if check.present else "no",
            check.version if check.version else "—",
            _status_markup(check_status(check)),
        )
    display(table)


def _render_function_report(function_checks: List[FunctionCheck]) -> None:
    """Render the per-function diagnostic table used by ``netlab doctor``."""
    table = Table(title="Fonctionnalités (diagnostic par fonction)", box=box.ROUNDED)
    table.add_column("Fonction", style="bold")
    table.add_column("Statut", style="bold")
    table.add_column("Raison")
    table.add_column("Détails")
    for check in function_checks:
        table.add_row(
            check.name,
            _function_status_markup(check.status),
            check.reason,
            "; ".join(check.details) if check.details else "—",
        )
    display(table)


def _function_status_markup(status: str) -> str:
    mapping = {
        "DISPONIBLE": "[green]DISPONIBLE[/green]",
        "LIMITÉ": "[yellow]LIMITÉ[/yellow]",
        "INDISPONIBLE": "[red]INDISPONIBLE[/red]",
        "INDÉTERMINÉ": "[cyan]INDÉTERMINÉ[/cyan]",
    }
    return mapping.get(status, "[red]INDISPONIBLE[/red]")


def _managed_tool_example_path(resolution) -> str:
    """Return a safe example launcher path for the guidance message."""
    default = "~/enum4linux-ng/enum4linux-ng.py"
    effective = resolution.effective_path or resolution.configured_path or ""
    if effective.endswith(".py"):
        # Never suggest a Python file that the diagnostic already rejected.
        return "/chemin/vers/enum4linux-ng.py"
    return default


def _render_tool_guidance(resolution) -> None:
    """Show a short, status-specific remediation message (no auto-install)."""
    if resolution.status == STATUS_AVAILABLE:
        return
    example = _managed_tool_example_path(resolution)
    if resolution.status == STATUS_NOT_FOUND:
        lines = [
            "",
            "Pour indiquer à SentinelX où se trouve cet outil déjà installé :",
            "",
            "  netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py",
            "",
            "Cette commande déclare un outil déjà installé ; elle ne l'installe pas.",
            "",
            "Exemple :",
            f"  netlab tools set-path enum4linux-ng {example}",
            "",
            "Puis relance :",
            "  netlab doctor",
        ]
    elif resolution.status == STATUS_NOT_EXECUTABLE:
        lines = [
            "",
            "Le fichier trouvé n'est pas exécutable ; SentinelX ne modifie pas les permissions.",
            "",
            "Déclarez un autre launcher exécutable, par exemple le script Python .py :",
            "",
            f"  netlab tools set-path enum4linux-ng {example}",
            "",
            "Puis relance :",
            "  netlab doctor",
        ]
    elif resolution.status == STATUS_INVALID:
        lines = [
            "",
            "Chemin configuré invalide. Indiquez un chemin valide vers l'outil :",
            "",
            "  netlab tools set-path enum4linux-ng /chemin/vers/enum4linux-ng.py",
            "",
            "Cette commande déclare un outil déjà installé ; elle ne l'installe pas.",
            "",
            "Puis relance :",
            "  netlab doctor",
        ]
    elif resolution.status == STATUS_DEPENDENCIES_MISSING:
        detail = resolution.detail or "module Python requis introuvable"
        lines = [
            "",
            f"Dépendances Python manquantes : {detail}.",
            "",
            "netlab tools set-path ne télécharge ni n'installe aucune dépendance.",
            "",
            "Installez ces dépendances dans l'environnement de l'outil, puis relance :",
            "  netlab doctor",
        ]
    else:
        lines = []
    for line in lines:
        display(Text(line))


def _render_managed_external_tools(resolution) -> None:
    """Render the enum4linux-ng resolution state used by doctor and smb_enum."""
    if resolution.available:
        display(Text(f"[OK] {ENUM4LINUX_NG_TOOL_NAME}"))
    else:
        display(Text(f"[KO] {ENUM4LINUX_NG_TOOL_NAME} — {resolution.status_label}"))
    if resolution.configured_path:
        display(Text(f"    Configured Path : {resolution.configured_path}"))
    display(Text(f"    Source : {resolution.source_label}"))
    display(Text(f"    Path   : {resolution.effective_path or '—'}"))
    if resolution.interpreter:
        display(Text(f"    Interpreter : {resolution.interpreter}"))
    display(Text(f"    Status : {resolution.status_label}"))
    if resolution.detail:
        display(Text(f"    Detail : {resolution.detail}"))
    _render_tool_guidance(resolution)


def _render_optional_tools(items) -> None:
    """Optional tools never fail the check; a missing one shows its effect."""
    table = Table(title="Outils optionnels (reconnaissance passive)", box=box.ROUNDED)
    table.add_column("Name", style="bold")
    table.add_column("Present")
    table.add_column("Si absent")
    for check, effect in items:
        table.add_row(
            check.name,
            "yes" if check.present else "no",
            "—" if check.present else escape(effect),
        )
    display(table)


def _status_markup(status: str) -> str:
    mapping = {
        "ok":            "[green]ok[/green]",
        "python_too_old":"[red]python < 3.11[/red]",
        "failed":        "[red]failed[/red]",
        "missing":       "[red]missing[/red]",
        "broken":        "[red]broken[/red]",
    }
    return mapping.get(status, "[red]unknown[/red]")


# ---------------------------------------------------------------------------
# Standalone specialized commands (not called by netlab scan)
# ---------------------------------------------------------------------------

def _standalone_session_id() -> str:
    """Ephemeral session id for standalone commands — findings are not persisted."""
    return f"standalone-{uuid.uuid4().hex[:8]}"


@app.command()
def whois(
    target: str = typer.Argument(..., help="Domaine ou IPv4 : enregistrements DNS, PTR et données d'enregistrement (RDAP + WHOIS)."),
) -> None:
    """Passive DNS and registration lookup. Findings are displayed, not saved."""
    from recon.dns_enum import dns_report, target_kind

    try:
        target_kind(target)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="TARGET") from None
    try:
        report = dns_report(target, _standalone_session_id())
    except KeyboardInterrupt:
        display("[yellow]whois: interrompu.[/yellow]")
        raise typer.Exit(code=130) from None
    _render_domain_report(report)


def _render_domain_report(report) -> None:
    """Render a DomainReport. Domain/IP are always visible; no raw data is printed."""
    from recon.dns_enum import DNS_OK, DNS_STATUS_LABELS
    from recon.registration import (
        SOURCE_RDAP,
        contact_sections,
        domain_rows,
        expiry_notice,
        nameserver_gap,
    )

    max_values = 6
    display(f"[bold]Cible :[/bold] {escape(report.target)} ({report.kind})")

    dns_table = Table(title="Enregistrements DNS", box=box.ROUNDED)
    dns_table.add_column("Type", style="bold")
    dns_table.add_column("Statut")
    dns_table.add_column("Valeurs")
    for outcome in report.outcomes:
        status = DNS_STATUS_LABELS.get(outcome.status, outcome.status)
        if outcome.status == DNS_OK:
            status += " — autoritative (AA)" if outcome.authoritative else " — non autoritative"
        values = [escape(v) for v in outcome.values[:max_values]]
        if len(outcome.values) > max_values:
            values.append(f"… +{len(outcome.values) - max_values} autres")
        dns_table.add_row(outcome.record_type, escape(status), "\n".join(values) or "—")
    display(dns_table)

    if report.kind == "ip":
        if report.ptr:
            ptr_table = Table(title="PTR", box=box.ROUNDED)
            ptr_table.add_column("Adresse")
            ptr_table.add_column("Nom")
            for ip, host in report.ptr:
                ptr_table.add_row(escape(ip), escape(host))
            display(ptr_table)
    else:
        if report.ptr:
            ptr_table = Table(title="PTR des adresses A", box=box.ROUNDED)
            ptr_table.add_column("Adresse")
            ptr_table.add_column("Nom")
            for ip, host in report.ptr:
                ptr_table.add_row(escape(ip), escape(host))
            display(ptr_table)
        else:
            display("PTR des adresses A : aucun nom obtenu (pas de réponse, timeout ou absence de donnée).")

    if report.registration is None:
        return

    summary = report.registration
    reg_table = Table(title=f"Enregistrement de {escape(summary.domain)}", box=box.ROUNDED)
    reg_table.add_column("Champ", style="bold")
    reg_table.add_column("Valeur")
    reg_table.add_column("Source")
    for label, value, source in domain_rows(summary):
        reg_table.add_row(escape(label), escape(value), escape(source))
    display(reg_table)

    dns_ns = [
        value
        for outcome in report.outcomes
        if outcome.record_type == "NS" and outcome.status == DNS_OK
        for value in outcome.values
    ]
    gap = nameserver_gap(summary, dns_ns)
    if gap:
        display(f"[yellow]{escape(gap)}[/yellow]")
    notice = expiry_notice(summary)
    if notice:
        display(f"[yellow]{escape(notice)}[/yellow]")

    for title, rows in contact_sections(summary):
        contact_table = Table(title=escape(title), box=box.ROUNDED)
        contact_table.add_column("Champ", style="bold")
        contact_table.add_column("Valeur")
        contact_table.add_column("Source")
        for label, value, source in rows:
            contact_table.add_row(escape(label), escape(value), escape(source))
        display(contact_table)

    sources_line = " ; ".join(f"{src.name} : {src.label}" for src in summary.sources)
    display(f"Sources : {escape(sources_line)}")
    for divergence in summary.divergences:
        display(f"[yellow]Divergence : {escape(divergence)}[/yellow]")
    if summary.primary_source is None:
        display("[yellow]Aucune source n'a répondu avec des données : l'absence de réponse ne prouve pas que le domaine n'existe pas.[/yellow]")
    elif summary.primary_source != SOURCE_RDAP:
        display("[yellow]Données issues de WHOIS seul (RDAP non exploitable) : à confirmer.[/yellow]")


@app.command("passive-recon")
def passive_recon_cmd(
    network: str = typer.Option("", "--network", "-n", help="Filtre IPv4 : CIDR (192.168.1.0/24), adresse, ou préfixe (192.168.1). Vide = tout."),
) -> None:
    """Local passive reconnaissance: ARP cache, /etc/hosts, optional mDNS (asks first).

    No active scan is performed. mDNS sends multicast queries on the local
    network and runs only after explicit confirmation.
    """
    from recon.passive_recon import collect_passive, parse_network_filter

    try:
        parse_network_filter(network)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--network") from None

    mdns_allowed = _confirm_mdns()
    try:
        report = collect_passive(network, _standalone_session_id(), mdns_allowed=mdns_allowed)
    except KeyboardInterrupt:
        display("[yellow]passive-recon: interrompu.[/yellow]")
        raise typer.Exit(code=130) from None
    _render_passive_report(report)


def _confirm_mdns() -> bool:
    """Warn, then ask. Refusal is the default; no terminal means no mDNS."""
    import sys
    from recon.passive_recon import MDNS_WARNING

    display(f"[yellow]{escape(MDNS_WARNING)}[/yellow]")
    if not sys.stdin.isatty():
        display("[yellow]Pas de terminal interactif : mDNS non lancé.[/yellow]")
        return False
    try:
        return typer.confirm("Lancer l'interrogation mDNS maintenant ?", default=False)
    except (KeyboardInterrupt, typer.Abort):
        display("[yellow]passive-recon: interrompu.[/yellow]")
        raise typer.Exit(code=130) from None


def _render_passive_report(report) -> None:
    from recon.passive_recon import SOURCE_MDNS, STATUS_OK

    display(f"[bold]Filtre réseau :[/bold] {escape(report.network)}")
    table = Table(title="Sources passives", box=box.ROUNDED)
    table.add_column("Source", style="bold")
    table.add_column("Statut")
    table.add_column("Entrées", justify="right")
    table.add_column("Détail")
    for source in report.sources:
        detail = source.detail
        if source.name == SOURCE_MDNS and source.status == "skipped":
            detail = "interrogation mDNS non lancée (refus ou confirmation absente)"
        table.add_row(
            escape(source.label),
            escape(source.status_label),
            str(source.count) if source.status == STATUS_OK else "—",
            escape(detail or "—"),
        )
    display(table)

    if report.ignored_ipv6:
        display(f"IPv6 ignorées (non ciblées) : {report.ignored_ipv6}")
    if report.findings:
        findings_table = Table(title=f"Entrées locales ({len(report.findings)})", box=box.ROUNDED)
        findings_table.add_column("Adresse", no_wrap=True)
        findings_table.add_column("Source")
        findings_table.add_column("Détail", overflow="fold")
        for finding in report.findings:
            findings_table.add_row(
                escape(finding.target_ip or "—"),
                escape(finding.target_service or "—"),
                escape(f"{finding.service_version or '—'}\n{finding.evidence.raw}"),
            )
        display(findings_table)
    elif any(s.status != STATUS_OK and s.status != "skipped" for s in report.sources):
        display("[yellow]Aucune entrée exploitable : certaines sources n'ont pas pu être lues (voir statuts).[/yellow]")
    else:
        display("Aucune entrée locale pour ce filtre.")


@app.command("smb_enum")
def smb_enum_cmd(
    target: str = typer.Option(..., "--target", "-t", help="IPv4 address of the Windows host."),
) -> None:
    """Enumerate SMB shares/domain via enum4linux. Findings are persisted and displayed."""
    import datetime
    from datetime import timezone
    from detect.smb_enum import run_smb_enum
    from core.database import close_session, init_db, save_findings, save_session
    from core.finding import format_finding_id
    from core.risk_scorer import score_findings

    session_id = f"session-{uuid.uuid4().hex[:8]}"
    try:
        init_db(session_id)
        save_session(
            session_id,
            target=target,
            profile="normal",
            start_time=datetime.datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        display(f"[red]Could not create session: {escape(str(exc))}[/red]")
        return

    # Confirmation belongs to the CLI boundary, not to the detection module.
    confirmed = typer.confirm(
        f"[smb_enum] Enumerate SMB shares, users and domain on {target}?"
    )
    if not confirmed:
        display("[yellow]SMB enumeration cancelled.[/yellow]")
        try:
            close_session(session_id, status="cancelled")
        except Exception:
            pass
        return

    findings = run_smb_enum(target, session_id)

    if findings is None:
        try:
            close_session(session_id, status="failed")
        except Exception:
            pass
        return

    if findings:
        # score_findings returns NEW objects (uses dataclasses.replace);
        # the return value must be used for all subsequent operations.
        findings = score_findings(findings)
        try:
            save_findings(findings)
        except Exception as exc:
            display(f"[yellow]Warning: could not persist findings: {escape(str(exc))}[/yellow]")
    try:
        close_session(session_id, status="completed")
    except Exception:
        pass

    _render_smb_results(target, findings, session_id)


_SMB_POLICY_SERVICE = "smb_weak_password_policy"


def _smb_inventory_detail(finding: Finding) -> str:
    """Return the useful detail of one SMB inventory observation.

    The values come from the Finding's analysed evidence, so the unified
    section keeps domain, users and share access information once.
    """
    raw = finding.evidence.raw if finding.evidence else ""
    try:
        evidence = json.loads(raw) if raw else {}
    except Exception:
        evidence = {}
    if not isinstance(evidence, dict):
        evidence = {}
    service = finding.target_service or ""
    if service == "smb_users_enumerated":
        usernames = evidence.get("users")
        if isinstance(usernames, (list, tuple)):
            count = evidence.get("count", len(usernames))
            if usernames:
                return f"{count} utilisateur(s) : {', '.join(str(u) for u in usernames)}"
            return f"{count} utilisateur(s)"
        return finding.service_version or "—"
    if service == "smb_access_refused":
        return "Session anonyme refusée"
    if "domain" in evidence:
        return "Workgroup/Domain"
    accessible = evidence.get("accessible")
    if accessible is True:
        return "Accessible"
    if accessible is False:
        return "Accès refusé"
    return finding.service_version or "—"


def _smb_policy_summary(findings: list) -> Optional[str]:
    """Return the password policy summary from the SMB policy Finding, if any."""
    for finding in findings:
        if finding.target_service != _SMB_POLICY_SERVICE:
            continue
        try:
            evidence = json.loads(finding.evidence.raw)
        except Exception:
            return None
        if not isinstance(evidence, dict):
            return None
        parts = []
        if "min_password_length" in evidence:
            parts.append(f"min_len={evidence['min_password_length']}")
        if "lockout_threshold" in evidence:
            parts.append(f"lockout={evidence['lockout_threshold']}")
        return ", ".join(parts) if parts else None
    return None


def _render_smb_inventory_section(
    target: str, inventory: list,
) -> None:
    """Render the single unified SMB inventory section for one target.

    The section keeps the ``SMB Inventory — {target}`` heading and renders
    every inventory observation once inside the ``Inventory Observations (M)``
    block. The password policy is a security Finding, so it is rendered under
    Security Findings, not here.
    """
    from rich.console import Group as RenderGroup

    body: list = []
    body.append(Text.from_markup(
        f"[bold]Inventory Observations ({len(inventory)})[/bold]"
    ))
    if not inventory:
        body.append(Text.from_markup(
            "[dim]  No inventory observation recorded for this machine.[/dim]"
        ))
    else:
        table = Table(box=box.ROUNDED)
        table.add_column("ID", style="dim", max_width=12)
        table.add_column("Observation")
        table.add_column("Detail")
        table.add_column("Confidence")
        for f in inventory:
            table.add_row(
                format_finding_id(f.id),
                escape(f.target_service or "—"),
                escape(_smb_inventory_detail(f)),
                f.confidence.name,
            )
        body.append(table)
    display(Panel(
        RenderGroup(*body),
        title=f"[bold]SMB Inventory — {target}[/bold]",
        border_style="dim",
    ))


def _render_smb_results(target: str, findings: list, session_id: str) -> None:
    """Render SMB results: unified inventory section, security findings, session."""
    if not findings:
        display(f"[yellow]No SMB findings for {target}.[/yellow]")
        display(f"[bold green]Session :[/bold green] {session_id}")
        return

    security = [f for f in findings if not _is_inventory_observation(f)]
    inventory = [f for f in findings if _is_inventory_observation(f)]
    security.sort(key=lambda f: _SEVERITY_RANK.get(f.severity, len(_SEVERITY_RANK)))

    # ── A. Unified SMB inventory section ────────────────────────────────
    _render_smb_inventory_section(target, inventory)

    # ── B. Security Findings ─────────────────────────────────────────────
    # The password policy is a security Finding: keep its historical summary
    # once, inside the Security Findings block, with its severity and service.
    policy_notes = []
    policy_summary = _smb_policy_summary(findings)
    if policy_summary:
        policy_finding = next(
            (f for f in security if f.target_service == _SMB_POLICY_SERVICE),
            None,
        )
        severity = (
            f" (gravité : {policy_finding.severity.value}, {_SMB_POLICY_SERVICE})"
            if policy_finding is not None else f" ({_SMB_POLICY_SERVICE})"
        )
        policy_notes.append(
            f"  [bold]Password policy :[/bold] {escape(policy_summary)}"
            f"{escape(severity)}"
        )
    _render_security_block(security, notes=policy_notes)

    # ── C. Session info ──────────────────────────────────────────────────
    display(f"[bold green]Session :[/bold green] {session_id}")
    first = findings[0]
    display(
        f"[dim]netlab findings show {format_finding_id(first.id)} --session {session_id}[/dim]"
    )


def _require_unprivileged_credentials() -> None:
    """Enforce DEC-05 before any credential-specific filesystem or network work."""
    try:
        require_unprivileged_credentials()
    except CredentialPrivilegeError as exc:
        _credential_error(str(exc))


def _credential_error(message: str) -> None:
    """Never let a diagnostic failure expose secret-bearing stack locals."""
    try:
        display(Text(message, style="red"))
    except Exception:
        pass
    raise typer.Exit(code=1) from None


def _open_credential_vault(writable: bool = False) -> AbstractContextManager[CredentialVault]:
    """Interactive preparation only; keys never enter CLI arguments or config."""
    require_unprivileged_credentials()
    import sys
    from core.credential_vault import VaultError, default_vault_path, open_vault, validate_vault_location
    # Fail before requesting secrets if a required backend cannot be loaded.
    try:
        import cryptography  # noqa: F401
        import portalocker  # noqa: F401
        if sys.platform == "win32":
            import win32security  # noqa: F401
    except ImportError:
        raise VaultError("Credential vault dependencies are unavailable") from None
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise VaultError("An interactive private terminal is required")
    try:
        path = default_vault_path()
    except CredentialHomeError as exc:
        raise VaultError(str(exc)) from None
    absent = validate_vault_location(path)
    if absent:
        if not writable:
            raise VaultError("Vault absent; initialize through creds_check")
        display("[yellow]No valid vault was found in this user's credential location. "
                "An older vault may exist under /root/.netlab; this is only a possibility "
                "and has not been inspected. SentinelX will not inspect, migrate, copy, or "
                "delete it. A local encrypted vault will be created. Losing its passphrase "
                "makes its contents unrecoverable. Back up only the encrypted vault.[/yellow]")
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise VaultError("Interactive confirmation is required to initialize the credential vault")
        if not typer.confirm("Create the encrypted credential vault?", default=False):
            raise typer.Abort()
    if absent:
        display("[bold]Vault master passphrase[/bold] — policy: 4 to 1024 characters. "
                "No uppercase, digit, symbol, or character-diversity requirement.")
        display("Losing this passphrase makes the vault contents unrecoverable. "
                "Back up only the encrypted vault; never store the passphrase in the vault.")
    phrase = typer.prompt("Vault master passphrase", hide_input=True, confirmation_prompt=absent)
    if absent and 4 <= len(phrase) < 12:
        display("[yellow]Security warning: this passphrase is shorter than 12 characters. "
                "If the vault file is stolen, offline guessing attacks are easier. "
                "This warning is informational only and does not block vault use.[/yellow]")
    return open_vault(path, phrase, create=absent, writable=writable)


def _credential_service_status(item: object) -> str:
    """Classify one service from safe counters only; zero attempts is never a success."""
    if getattr(item, 'state', '') == 'cancelled' or getattr(item, 'reason', '') == 'USER_REFUSED':
        return '[DECLINED BY USER]'
    if getattr(item, 'attempts', 0) == 0:
        return '[NOT TESTED]'
    if getattr(item, 'state', '') == 'partial':
        return '[PARTIAL/ERROR]'
    return '[TESTED]'


def _render_credential_summary(report: CheckReport) -> None:
    """Only safe counters and fixed reason codes, never candidate values."""
    display("Credential verification — no result proves that a service is safe.")
    for item in report.services:
        status = _credential_service_status(item)
        display(Text(f"{status} {item.service}: {item.state}; candidates={item.candidates}; "
                     f"tested={item.candidates_tested}; attempts={item.attempts}; confirmed={item.outcomes['SUCCESS']}; "
                     f"stored={item.created + item.updated} (created={item.created}, updated={item.updated}); "
                     f"save_failures={item.save_failures}; save_uncertain={item.save_uncertain}; reason={item.reason or '—'}"))
        display(Text("Outcomes (attempts): " + str(dict(item.outcomes))))
        display(Text("Protocol evidence (attempts): " + str(dict(item.details))))
        display(Text("Not tested (candidates): " + str(dict(item.skipped))))
        display(Text("Repetitions not performed (budget or deadline; observed timeouts are in Outcomes): " + str(dict(item.retry_stopped))))
        if item.service == "ssh":
            display(Text(f"SSH host keys accepted on first contact and saved: {item.host_keys_learned} "
                         "(TOFU: not a proof of the server's identity)"))
    if sum(item.attempts for item in report.services) == 0:
        display("No credential attempt was made (all services declined or not testable).")
    if any(item.save_uncertain for item in report.services):
        display("[yellow]Vault write outcome uncertain: testing stopped. "
                "Inspect the vault before retrying; the last record may already exist.[/yellow]")
    if report.interrupted:
        display("[yellow]Verification interrupted; previously saved credentials remain in the vault.[/yellow]")
    display("netlab creds list")
    display("netlab creds show <id>")


@app.command("creds_check")
def creds_check_cmd(
    target: str = typer.Option(..., "--target", "-t", help="Single authorized IPv4 address."),
    dictionary: Optional[str] = typer.Option(None, "--dict", help="UTF-8 JSON Lines candidate file; replaces the built-in catalog."),
    service: Optional[List[str]] = typer.Option(None, "--service", help="Repeatable: ftp, snmp, ssh (password only) or smb (--dict only; session authentication only). Default: ftp and snmp."),
    profile: Optional[str] = typer.Option(None, "--profile", help="Applicable built-in product profile; incompatible with --dict."),
) -> None:
    """Check FTP and SNMP (default), SSH (--service ssh, password only) or SMB (--service smb with --dict). Accepted secrets go only to the encrypted vault."""
    _require_unprivileged_credentials()
    from pathlib import Path
    from core.credential_vault import VaultError
    from detect.credential_dictionary import DictionaryError, prepare_candidates
    from detect.default_creds import CheckReport, check_default_creds
    report = CheckReport()
    try:
        try:
            address = str(ipaddress.IPv4Address(target))
        except ValueError:
            raise DictionaryError("A single IPv4 address is required") from None
        candidates, selected = prepare_candidates(Path(dictionary) if dictionary is not None else None,
                                                  service or (), profile)
        with _open_credential_vault(writable=True) as vault:
            display("Confirmed authentications will be saved in the encrypted vault only. "
                    "No identities or secrets enter Findings or reports. "
                    "Budgets: 3/service, 2/account, 10 total; lockout risk remains.")
            if not service:
                display("No --service given: FTP and SNMP are checked. SSH runs only with --service ssh.")
            if "ssh" in selected:
                display("SSH: password only; no command, terminal or session channel is opened. "
                        "On first contact the server host key is accepted and saved in ~/.netlab/ssh_known_hosts "
                        "(this does not verify the server's identity); a changed key blocks the check.")
            if "smb" in selected:
                display("SMB: session authentication only (SMB2/SMB3, NTLM, port 445). No share, file, command or "
                        "enumeration. Candidates come only from --dict; the domain field is optional. "
                        "Each attempt is bounded by 10 seconds.")
            if profile:
                display("The selected catalog profile must match this authorized product; "
                        "its applicability is not automatically detected.")
            findings = check_default_creds(address, _standalone_session_id(), candidates=candidates,
                                          services=selected, recorder=vault, report=report)
            if findings:
                _render_findings_table(findings)
    except typer.Abort:
        raise
    except (CredentialPrivilegeError, DictionaryError, VaultError) as exc:
        _credential_error(str(exc))
    except Exception:
        _credential_error("Credential operation failed; no diagnostic containing authentication data is emitted")
    finally:
        if report.services:
            try:
                _render_credential_summary(report)
            except Exception:
                _credential_error("Credential summary could not be displayed")
    if any(item.save_failures or item.save_uncertain or any(item.outcomes[k] for k in ("ERROR", "TIMEOUT", "INACCESSIBLE", "INCONCLUSIVE", "READ_UNPROVEN", "LOCKED", "ANONYMOUS_ACCESS"))
           for item in report.services):
        raise typer.Exit(code=1)


creds_app = typer.Typer(help="Explicit consultation of the encrypted local vault.")
app.add_typer(creds_app, name="creds")


@creds_app.command("list")
def creds_list() -> None:
    """List safe metadata only; never identities, passwords or communities."""
    _require_unprivileged_credentials()
    from core.credential_vault import VaultError
    try:
        with _open_credential_vault() as vault:
            for row in vault.list_metadata():
                display(Text(json.dumps(row, ensure_ascii=True)))
    except (CredentialPrivilegeError, VaultError) as exc:
        _credential_error(str(exc))
    except Exception:
        _credential_error("Credential operation failed; no diagnostic containing authentication data is emitted")


@creds_app.command("show")
def creds_show(record_id: str = typer.Argument(..., help="Opaque vault record ID.")) -> None:
    """Reveal exactly one record after explicit confirmation in a private terminal."""
    _require_unprivileged_credentials()
    from core.credential_vault import VaultError
    try:
        with _open_credential_vault() as vault:
            record = vault.reveal(record_id)
            if record is None:
                raise VaultError("Credential record not found")
            if not typer.confirm("Reveal this secret? Terminal scrollback and recordings may retain it"):
                return
            # JSON escapes control characters; Text disables Rich markup interpretation.
            display(Text(json.dumps(record, ensure_ascii=True)))
    except (CredentialPrivilegeError, VaultError) as exc:
        _credential_error(str(exc))
    except Exception:
        _credential_error("Credential operation failed; no diagnostic containing authentication data is emitted")


# ---------------------------------------------------------------------------
# netlab scan — full pipeline
# ---------------------------------------------------------------------------

_VALID_PROFILES = ("normal", "stealth", "aggressive")


@app.command(epilog=SCAN_EXAMPLES)
def scan(
    target:  str           = typer.Option(..., "--target",  "-t", help="Cible obligatoire : adresse IP ou réseau CIDR autorisé."),
    profile: str           = typer.Option("normal", "--profile", "-p", help="Profil : normal (défaut), stealth ou aggressive."),
    session: Optional[str] = typer.Option(None, "--session", "-s", help="SESSION_ID du scan ; généré automatiquement si omis, affiché dans le bilan."),
    yes:     bool          = typer.Option(False, "--yes", "-y", help="Confirmer automatiquement les demandes du scan (sinon mode interactif)."),
    strict_exit: bool      = typer.Option(False, "--strict-exit", help="Codes de sortie stricts : découverte vide = 2, pipeline partiel = 3 (défaut : 0)."),
    services: bool         = typer.Option(False, "--services", help="Activer la détection des versions de services (-sV) après le scan standard."),
    os_detect: bool        = typer.Option(False, "--os", help="Activer la détection du système d'exploitation (-O) après le scan standard."),
) -> None:
    """Scanner une cible autorisée, donnée avec --target (pas en argument positionnel)."""
    if profile not in _VALID_PROFILES:
        display(f"[red]Invalid profile:[/red] '{profile}'. Choose from: {', '.join(_VALID_PROFILES)}")
        raise typer.Exit(code=1)

    # D-12: validate the target grammar before any argv can be built. A target
    # beginning with "-" is nmap option injection, never a host specification.
    try:
        target = validate_target(target)
    except TargetValidationError as exc:
        display(f"[red]Invalid target:[/red] {escape(str(exc))}")
        raise typer.Exit(code=1) from None

    # Refuse a persistent operation before consent, discovery or any network
    # traffic when the effective UID is root (TOOL-01 L0 policy).
    from core import storage_paths
    try:
        storage_paths.require_persistent_operation("scan et persistance de session")
    except storage_paths.RootOperationRefused as exc:
        display(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from None

    # Linux, non-root: explain that only the Nmap processes that need raw
    # packets will go through sudo. SentinelX itself stays under the user.
    if privilege_notice_required():
        display(f"[yellow]{escape(PRIVILEGED_NMAP_NOTICE)}[/yellow]")

    display(Panel(
        f"[bold]Target:[/bold]  {target}\n"
        f"[bold]Profile:[/bold] {profile}\n"
        f"[bold]Auto:[/bold]    {'yes (--yes)' if yes else 'interactive'}",
        title="NetLab Scan", border_style="cyan",
    ))

    if not yes:
        # DISCOVER-specific consent. It authorizes host discovery only; TCP and
        # UDP keep their own per-module consents. Collected before session
        # creation so a refusal leaves no session and no traffic (T25).
        from recon.device_fingerprint import confirm_discovery
        try:
            confirmed = confirm_discovery(target)
        except (KeyboardInterrupt, typer.Abort):
            display("[yellow]Découverte interrompue avant tout trafic : aucune session créée.[/yellow]")
            raise typer.Exit(code=130) from None
        if not confirmed:
            display("[yellow]Découverte des hôtes annulée.[/yellow]")
            raise typer.Exit(code=0)

    result = PipelineResult()
    try:
        findings = _run_pipeline(
            target, profile, session, yes, result,
            enable_service_detection=services,
            enable_os_detection=os_detect,
        )
    except (KeyboardInterrupt, typer.Abort):
        try:
            _render_scan_summary(result, result.current_findings)
        except Exception:
            # Display errors must not replace the original interruption.
            pass
        # Ctrl+C is 130 on the scan path, including interrupted prompts (T25).
        raise typer.Exit(code=130) from None
    except Exception:
        try:
            if result.overall_status == "FAILED":
                _render_scan_summary(result, result.current_findings)
            else:
                # An exception can precede registration of its step result.
                # Do not infer SUCCESS from the previously completed steps.
                display(
                    "[red]Erreur inattendue du pipeline.[/red] "
                    f"Session : {escape(result.session_id or 'non créée')}"
                )
        except Exception:
            # Preserve the original exception and traceback even if rendering
            # or the output stream fails while reporting the failure.
            pass
        raise
    _render_scan_summary(result, findings)

    exit_code = result.exit_code(strict_exit)
    if exit_code:
        raise typer.Exit(code=exit_code)


@app.command("auto_scan")
def auto_scan(
    target:      str           = typer.Option(..., "--target", "-t", help="Cible obligatoire : adresse IP ou réseau CIDR autorisé."),
    profile:     str           = typer.Option("normal", "--profile", "-p", help="Profil : normal (défaut), stealth ou aggressive."),
    session:     Optional[str] = typer.Option(None, "--session", "-s", help="SESSION_ID du scan ; généré automatiquement si omis."),
    yes:         bool          = typer.Option(False, "--yes", "-y", help="Exécuter toutes les étapes sans prompt interactif (requis en mode non interactif)."),
    strict_exit: bool          = typer.Option(False, "--strict-exit", help="Codes de sortie stricts : découverte vide = 2, pipeline partiel = 3 (défaut : 0)."),
) -> None:
    """Scanner de façon progressive : scan standard, puis proposer -sV et -O interactivement.

    Workflow (D-SCAN-MODES-03) :
    1. Scan standard (sans -sV, sans -O), résultats persistés.
    2. Présentation des résultats de découverte.
    3. Proposition interactive : identification des services (-sV).
    4. Proposition indépendante : identification du système (-O).

    Un refus ou un échec de l'étape -sV n'empêche jamais la proposition -O,
    et aucun échec d'étape approfondie n'efface les résultats du scan standard.
    Sans --yes et sans TTY, les prompts interrompent la commande (exit 130) :
    utiliser --yes pour le mode non interactif.
    """
    if profile not in _VALID_PROFILES:
        display(f"[red]Invalid profile:[/red] '{profile}'. Choose from: {', '.join(_VALID_PROFILES)}")
        raise typer.Exit(code=1)
    try:
        target = validate_target(target)
    except TargetValidationError as exc:
        display(f"[red]Invalid target:[/red] {escape(str(exc))}")
        raise typer.Exit(code=1) from None
    from core import storage_paths
    try:
        storage_paths.require_persistent_operation("scan et persistance de session")
    except storage_paths.RootOperationRefused as exc:
        display(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from None
    if privilege_notice_required():
        display(f"[yellow]{escape(PRIVILEGED_NMAP_NOTICE)}[/yellow]")
    display(Panel(
        f"[bold]Target:[/bold]  {target}\n"
        f"[bold]Profile:[/bold] {profile}\n"
        f"[bold]Mode:[/bold]    auto scan ({'yes (--yes)' if yes else 'interactif'})",
        title="NetLab Auto Scan", border_style="cyan",
    ))
    if not yes:
        from recon.device_fingerprint import confirm_discovery
        try:
            confirmed = confirm_discovery(target)
        except (KeyboardInterrupt, typer.Abort):
            display("[yellow]Découverte interrompue avant tout trafic : aucune session créée.[/yellow]")
            raise typer.Exit(code=130) from None
        if not confirmed:
            display("[yellow]Découverte des hôtes annulée.[/yellow]")
            raise typer.Exit(code=0)
    result = PipelineResult()
    try:
        # Step 1 — standard pipeline: no -sV, no -O, results persisted first.
        findings = _run_pipeline(
            target, profile, session, yes, result,
            enable_service_detection=False,
            enable_os_detection=False,
        )
    except (KeyboardInterrupt, typer.Abort):
        try:
            _render_scan_summary(result, result.current_findings)
        except Exception:
            pass
        raise typer.Exit(code=130) from None
    except Exception:
        try:
            if result.overall_status == "FAILED":
                _render_scan_summary(result, result.current_findings)
            else:
                display(
                    "[red]Erreur inattendue du pipeline.[/red] "
                    f"Session : {escape(result.session_id or 'non créée')}"
                )
        except Exception:
            pass
        raise
    # Step 2 — present the standard scan results.
    _render_scan_summary(result, findings)
    active_ips = result.active_ips
    if not active_ips:
        # No active host: no deep pass is proposed, nothing can be enriched.
        exit_code = result.exit_code(strict_exit)
        if exit_code:
            raise typer.Exit(code=exit_code)
        return
    all_findings = list(findings)

    # Deep-pass helpers. The standard scan results are already persisted by
    # _run_pipeline(); each deep pass persists only what it changed, always
    # under the original Finding ids, so nothing already saved can be lost.
    from core.database import (
        SCAN_OUTCOME_CANCELLED as _OC_CANCELLED,
        SCAN_OUTCOME_COMPLETED as _OC_COMPLETED,
        SCAN_OUTCOME_EMPTY as _OC_EMPTY,
        SCAN_OUTCOME_FAILED as _OC_FAILED,
        save_findings as _save_deep,
        save_scan_outcome as _save_outcome,
        update_finding_risk_score as _update_deep,
    )

    def _record_deep(ip: str, phase: str, outcome: str) -> None:
        try:
            _save_outcome(result.session_id, ip, phase, outcome)
        except Exception:
            pass

    def _persist_deep(items: List[Finding]) -> None:
        if not items:
            return
        _save_deep(items)
        for f in items:
            if f.risk_score is not None:
                _update_deep(result.session_id, f.id, f.risk_score)

    def _merge_back_updated(updated: List[Finding]) -> None:
        by_id = {f.id: f for f in updated}
        for i, f in enumerate(all_findings):
            if f.id in by_id:
                all_findings[i] = by_id[f.id]
        for f in updated:
            if all(getattr(g, "id", None) != f.id for g in all_findings):
                all_findings.append(f)

    # Hosts without open TCP ports have nothing to rescan: CL-08 records an
    # explicit EMPTY outcome independently of the consent given for other hosts.
    open_ports_by_ip = _extract_open_ports(all_findings)
    svc_targets = [ip for ip in active_ips if open_ports_by_ip.get(ip)]
    for ip in active_ips:
        if not open_ports_by_ip.get(ip):
            _record_deep(ip, "services_detection", _OC_EMPTY)

    # Step 3 — propose service detection (-sV). typer.confirm() raises
    # typer.Abort on Ctrl-C and when stdin is not a TTY: the non-interactive
    # mode therefore stops here with exit 130 unless --yes was given.
    try:
        svc_accepted = yes or typer.confirm(
            "Voulez-vous identifier les services (-sV) sur les ports ouverts ?",
            default=False,
        )
    except (KeyboardInterrupt, typer.Abort):
        display("[yellow]Auto scan interrompu au prompt -sV.[/yellow]")
        for ip in svc_targets:
            _record_deep(ip, "services_detection", _OC_CANCELLED)
        result.add("services_detection", "cancelled", "interrupted at -sV prompt")
        _render_scan_summary(result, all_findings)
        raise typer.Exit(code=130) from None

    if svc_accepted and not svc_targets:
        result.add("services_detection", "empty", "no open TCP ports to rescan")
    elif svc_accepted:
        from detect.tcp_scan import TcpScanFailed as _SvcFailed
        from detect.tcp_scan import run_service_detection_pass

        svc_ok, svc_fail, svc_failed_hosts = 0, 0, []
        svc_findings: List[Finding] = []
        for ip in svc_targets:
            try:
                svc_host_findings = run_service_detection_pass(
                    ip, result.session_id,
                    open_ports=open_ports_by_ip[ip],
                    profile=profile,
                    auto_confirm=True,
                )
                svc_findings.extend(svc_host_findings)
                _persist_scan_run_detail(
                    result.session_id, result, ip, "services_detection",
                    getattr(svc_host_findings, "phase_result", None),
                )
                svc_ok += 1
                _record_deep(ip, "services_detection", _OC_COMPLETED)
            except _SvcFailed:
                svc_fail += 1
                svc_failed_hosts.append(ip)
                _record_deep(ip, "services_detection", _OC_FAILED)
                display(
                    "[yellow]Identification des services échouée pour "
                    f"{escape(ip)} — résultats précédents conservés.[/yellow]"
                )
            except (KeyboardInterrupt, typer.Abort):
                _record_deep(ip, "services_detection", _OC_CANCELLED)
                result.add("services_detection", "cancelled", "interrupted during -sV pass")
                _render_scan_summary(result, all_findings)
                raise typer.Exit(code=130) from None
        # Same rule as the pipeline: svc_findings (fresh UUIDs) are never
        # persisted; the original TCP Findings are enriched in memory and
        # re-persisted under their original ids after re-scoring.
        svc_updated = (
            _merge_service_versions(all_findings, svc_findings) if svc_findings else []
        )
        if svc_updated:
            try:
                from detect.service_detection import enrich_findings as _enrich_svc
                from core.risk_scorer import score_findings as _score_svc
                scored_svc = _score_svc(_enrich_svc(svc_updated))
            except (KeyboardInterrupt, typer.Abort):
                raise
            except Exception:
                scored_svc = svc_updated
            _persist_deep(scored_svc)
            _merge_back_updated(scored_svc)
        result.add(
            "services_detection",
            "ok" if svc_fail == 0 else "partial",
            f"{svc_ok}/{len(svc_targets)} hosts enriched"
            + (f" — {svc_fail} failed" if svc_fail else ""),
            failed_hosts=svc_failed_hosts,
        )
        # CVE matches, severities and confidence may have changed: the
        # definitive score must be rebuilt from the enriched Findings.
        _refresh_scan_state(result, all_findings)
    else:
        for ip in svc_targets:
            _record_deep(ip, "services_detection", _OC_CANCELLED)
        result.add("services_detection", "cancelled", "user declined")

    # Step 4 — propose OS detection (-O), always independently of step 3.
    try:
        os_accepted = yes or typer.confirm(
            "Voulez-vous identifier les systèmes d'exploitation (-O) ?",
            default=False,
        )
    except (KeyboardInterrupt, typer.Abort):
        display("[yellow]Auto scan interrompu au prompt -O.[/yellow]")
        for ip in active_ips:
            _record_deep(ip, "os_detection", _OC_CANCELLED)
        result.add("os_detection", "cancelled", "interrupted at -O prompt")
        _render_scan_summary(result, all_findings)
        raise typer.Exit(code=130) from None

    if os_accepted:
        from recon.device_fingerprint import run_os_detection

        os_ok, os_fail, os_failed_hosts = 0, 0, []
        for ip in active_ips:
            try:
                os_xml = run_os_detection(ip)
            except (KeyboardInterrupt, typer.Abort):
                _record_deep(ip, "os_detection", _OC_CANCELLED)
                result.add("os_detection", "cancelled", "interrupted during -O pass")
                _render_scan_summary(result, all_findings)
                raise typer.Exit(code=130) from None
            if os_xml is None:
                os_fail += 1
                os_failed_hosts.append(ip)
                _record_deep(ip, "os_detection", _OC_FAILED)
                continue
            _persist_deep(_update_os_findings(all_findings, ip, os_xml, result.session_id))
            os_ok += 1
            _record_deep(ip, "os_detection", _OC_COMPLETED)
        result.add(
            "os_detection",
            "ok" if os_fail == 0 else ("failed" if os_ok == 0 else "partial"),
            f"{os_ok}/{len(active_ips)} OS detected"
            + (f" — {os_fail} failed" if os_fail else ""),
            failed_hosts=os_failed_hosts,
        )
        # -O only updates inventory observations, which never contribute to
        # the score; refresh anyway so session totals reflect the final state.
        _refresh_scan_state(result, all_findings)
    else:
        for ip in active_ips:
            _record_deep(ip, "os_detection", _OC_CANCELLED)
        result.add("os_detection", "cancelled", "user declined")

    # Step 5 — final summary over the merged, re-scored Finding collection:
    # standard scan results plus the enriched service/OS Findings.
    _refresh_scan_state(result, all_findings)
    _render_scan_summary(result, all_findings)
    exit_code = result.exit_code(strict_exit)
    if exit_code:
        raise typer.Exit(code=exit_code)


def _host_sort_key(value: str):
    """Numeric IP order (192.0.2.9 before 192.0.2.10); non-IP values last."""
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return (9, 0, str(value))
    return (address.version, int(address), "")


_SCAN_CONFIRM_LABELS = {
    "tcp_scan": "Analyse TCP",
    "udp_scan": "Analyse UDP",
    "services_detection": "Identification des services",
}


def _confirm_batch_scan(module: str, ips: List[str], ports: str, profile: str) -> bool:
    """One consent for every active host of one scanner module (T25).

    Aborts raised by Ctrl+C propagate to the pipeline, which records the
    interrupted operations and stops. The prompt uses a product label, not
    the internal module name.
    """
    label = _SCAN_CONFIRM_LABELS.get(module, module)
    display(
        f"[bold]{label}[/bold] — {len(ips)} hôte(s) concerné(s) : "
        f"{escape(', '.join(ips))}"
    )
    return typer.confirm(
        f"[{label}] Lancer le scan sur ces hôtes (ports : {ports} ; profil : {profile}) ?"
    )


def _extract_open_ports(findings: List[Finding]) -> Dict[str, List[int]]:
    """Group open TCP port numbers by IP from a list of scan findings.

    Only tcp_scan Findings carry open TCP ports: UDP and discovery Findings
    are ignored so the -sV pass never receives a foreign port list.

    Returns:
        Dict[str, List[int]]: Maps each IP to its open TCP port numbers.
    """
    open_ports_by_ip: Dict[str, List[int]] = {}
    for f in findings:
        if f.module == "tcp_scan" and f.target_ip and f.target_port is not None:
            open_ports_by_ip.setdefault(f.target_ip, []).append(f.target_port)
    return open_ports_by_ip


def _merge_service_versions(
    base_findings: List[Finding],
    svc_findings: List[Finding],
) -> List[Finding]:
    """Update service_version and confidence in base_findings from svc_findings.

    Matches by (target_ip, target_port) on tcp_scan Findings only. Uses
    dataclasses.replace() — object fields are never mutated; matching elements
    of base_findings are replaced with new Finding instances.

    Confidence handling: the service pass may confirm that the port responds,
    but it never proves CVE applicability. When the base Finding carries the
    CVE "applicability unknown" caveat (confidence POSSIBLE, 0.60), the merge
    must not raise its confidence: that would contradict the evidence and make
    the Finding eligible for the global score without new proof.

    Args:
        base_findings: Findings from the standard TCP scan (list updated in place).
        svc_findings:  Findings from the -sV service detection pass.

    Returns:
        List[Finding]: The new Finding instances that replaced their originals.
    """
    from detect.service_detection import applicability_unknown, is_non_microsoft_smb

    svc_map = {
        (f.target_ip, f.target_port): f
        for f in svc_findings
        if f.target_ip and f.target_port is not None
    }
    updated: List[Finding] = []
    for i, f in enumerate(base_findings):
        if f.module != "tcp_scan":
            continue
        svc = svc_map.get((f.target_ip, f.target_port))
        if svc is None:
            continue
        new_version = svc.service_version or f.service_version
        new_name = svc.target_service or f.target_service
        # A service banner confirms the port, not a CVE's applicability.
        # Never upgrade a Finding whose confidence was lowered by the CVE
        # applicability caveat — the evidence would then contradict the score.
        if applicability_unknown(f):
            new_confidence = f.confidence
        else:
            new_confidence = max(f.confidence, svc.confidence)
        new_evidence = f.evidence
        if applicability_unknown(f) and is_non_microsoft_smb(svc):
            # Keep evidence, structured confidence and the SMB candidate status
            # coherent: a Samba banner never confirms a Windows-only SMBv1 CVE.
            new_evidence = Evidence(
                raw=f.evidence.raw + (
                    "\n[service_detection] Detected SMB implementation is not "
                    "Microsoft SMBv1 (e.g. Samba): the Windows-only CVE refs "
                    "remain candidates for investigation and are not confirmed "
                    "vulnerabilities."
                ),
                command=f.evidence.command,
            )
        merged_attrs = {
            "service_product": svc.service_product or f.service_product,
            "service_raw_version": svc.service_raw_version or f.service_raw_version,
            "service_extrainfo": svc.service_extrainfo or f.service_extrainfo,
            "service_tunnel": svc.service_tunnel or f.service_tunnel,
            "service_method": svc.service_method or f.service_method,
            "service_conf": svc.service_conf or f.service_conf,
            "service_cpes": (
                list(svc.service_cpes) if svc.service_cpes else list(f.service_cpes)
            ),
        }
        if (
            new_version == f.service_version
            and new_name == f.target_service
            and new_confidence == f.confidence
            and new_evidence == f.evidence
            and all(getattr(f, key) == value for key, value in merged_attrs.items())
        ):
            continue
        replacement = dataclasses.replace(
            f,
            target_service=new_name,
            service_version=new_version,
            confidence=new_confidence,
            evidence=new_evidence,
            **merged_attrs,
        )
        base_findings[i] = replacement
        updated.append(replacement)
    return updated


def _update_os_findings(
    host_findings: List[Finding],
    ip: str,
    os_xml: str,
    session_id: str,
) -> List[Finding]:
    """Update or create the device_fingerprint Finding for ip from OS XML.

    Calls _detect_os() (imported from recon.device_fingerprint) to extract the
    OS name and its nmap accuracy confidence. The first device_fingerprint
    Finding for ip is replaced with an enriched copy (dataclasses.replace());
    when none exists, one is created. The list is updated in place.

    Args:
        host_findings: Findings list holding the device_fingerprint entries.
        ip:            IP whose OS Finding must be updated.
        os_xml:        Raw XML returned by run_os_detection() — never truncated.
        session_id:    Current audit session ID, stamped on created Findings.

    Returns:
        List[Finding]: The updated or created Finding instances.
    """
    from recon.device_fingerprint import _detect_os

    os_name, os_confidence = _detect_os(os_xml)
    if not os_name:
        return []
    os_command = f"nmap -O --osscan-guess -oX - {ip}"
    for i, f in enumerate(host_findings):
        if f.module != "device_fingerprint" or f.target_ip != ip:
            continue
        replacement = dataclasses.replace(
            f,
            service_version=os_name,
            evidence=Evidence(
                raw=(f.evidence.raw or "") + f"\n[os]\n{os_xml}",
                command=f.evidence.command or os_command,
            ),
        )
        host_findings[i] = replacement
        return [replacement]
    created = Finding(
        session_id=session_id,
        module="device_fingerprint",
        target_ip=ip,
        target_service="host",
        service_version=os_name,
        category=Category.NETWORK,
        severity=Severity.INFO,
        confidence=Confidence.CONFIRMED,
        exposure=Exposure.INTERNAL,
        evidence=Evidence(raw=f"[os]\n{os_xml}", command=os_command),
    )
    host_findings.append(created)
    return [created]


def _format_port_summary(
    open_ports_by_ip: Dict[str, List[int]],
    targets: List[str],
) -> str:
    """Build a human-readable port summary for the batch consent prompt.

    Args:
        open_ports_by_ip: Mapping from _extract_open_ports().
        targets:          Target IPs to include in the summary.

    Returns:
        str: e.g. "22,80,443 (3 port(s) on 2 host(s))".
    """
    all_ports = sorted(
        {port for ip in targets for port in open_ports_by_ip.get(ip, [])}
    )
    if not all_ports:
        return "(no open ports)"
    preview = ",".join(str(port) for port in all_ports[:8])
    if len(all_ports) > 8:
        preview += f",... (+{len(all_ports) - 8} more)"
    return f"{preview} ({len(all_ports)} port(s) on {len(targets)} host(s))"


def _run_pipeline(
    target: str,
    profile: str,
    session: Optional[str],
    auto_confirm: bool,
    result: PipelineResult,
    enable_service_detection: bool = False,
    enable_os_detection: bool = False,
) -> List[Finding]:
    """Execute the full scan pipeline and return produced findings."""
    # Defence in depth: direct callers must not bypass the CLI boundary check.
    target = validate_target(target)

    from core.database import (
        SCAN_OUTCOME_CANCELLED, SCAN_OUTCOME_COMPLETED, SCAN_OUTCOME_EMPTY,
        SCAN_OUTCOME_FAILED,
        close_session, init_db, save_findings, save_scan_outcome, save_session,
        update_finding_risk_score, get_findings,
    )

    # Track successful persistence operations by internal Finding identity.
    # Several pipeline stages save the same session, so counting only the final
    # scored collection would omit Findings saved by earlier stages.
    persisted_by_id = {}

    def persist_findings(items: List[Finding]) -> None:
        save_findings(items)
        for item in items:
            persisted_by_id[item.id] = item

    # ── Step 1 — Session ──────────────────────────────────────────────────
    # D-13: when the caller chose the session ID (the only case where another
    # process can know it), take the advisory lock before any session write.
    # Auto-generated IDs are unique and cannot be targeted concurrently.
    session_id = session or f"session-{uuid.uuid4().hex[:8]}"
    session_lock = None
    if session is not None:
        try:
            session_lock = acquire_session_lock(session_id)
        except SessionBusyError as exc:
            result.add("session", "failed", f"SESSION_BUSY: {exc}")
            return []
        except Exception as exc:
            result.add("session", "failed", f"LOCK_ERROR: {exc}")
            return []

    try:
        init_db(session_id)
        save_session(
            session_id, target=target, profile=profile,
            start_time=datetime.datetime.now(timezone.utc).isoformat(),
        )
        result.session_id = session_id
    except Exception as exc:
        if session_lock is not None:
            session_lock.release()
        result.add("session", "failed", str(exc))
        return []  # cannot continue without a session

    result.add("session", "ok", f"Session {session_id}")

    def record_run_detail(ip: str, phase: str, phase_result) -> None:
        """Persist one real scanner execution proof for this session."""
        _persist_scan_run_detail(session_id, result, ip, phase, phase_result)

    def record_outcome(ip: str, module: str, outcome: str, open_ports: int = 0) -> None:
        """Persist how one scan module ended for one machine (T20)."""
        save_scan_outcome(session_id, ip, module, outcome, open_ports=open_ports)

    session_close_status = "completed"
    discover_status = None
    active_step = "discover"
    try:
        # ── Step 2 — DISCOVER ─────────────────────────────────────────────────
        active_ips: List[str] = []
        try:
            from recon.device_fingerprint import (
                DiscoveryCancelled,
                DiscoveryFailed,
                fingerprint,
            )
            # The DISCOVER-specific consent was collected by scan() before
            # session creation (or skipped by --yes): fingerprint must not ask again.
            host_findings = fingerprint(target, session_id, auto_confirm=True)
            if host_findings:
                discover_status = "OK"
                persist_findings(host_findings)
                active_ips = sorted(
                    {f.target_ip for f in host_findings if f.target_ip},
                    key=_host_sort_key,
                )
                result.active_ips = active_ips
                result.add("discover", "ok", f"{len(active_ips)} host(s) found")
            else:
                discover_status = "EMPTY"
                result.add("discover", "empty", "EMPTY: discovery succeeded with 0 hosts")
                return []
        except DiscoveryCancelled as exc:
            discover_status = "CANCELLED"
            result.add("discover", "cancelled", f"CANCELLED: {exc}")
            return []
        except DiscoveryFailed as exc:
            discover_status = "FAILED"
            result.add("discover", "failed", f"FAILED: {exc}")
            session_close_status = "failed"
            return []
        except (KeyboardInterrupt, typer.Abort):
            raise
        except Exception as exc:
            discover_status = "FAILED"
            result.add("discover", "failed", f"FAILED: {exc}")
            session_close_status = "failed"
            raise

        # ── Step 3 — TCP scan ─────────────────────────────────────────────────
        tcp_ok, tcp_fail, tcp_cancelled = 0, 0, 0
        tcp_failed_hosts = []
        active_step = "tcp_scan"
        all_tcp_findings = []
        if active_ips:
            from detect.tcp_scan import (
                DEFAULT_PORTS as TCP_PORTS,
                TcpScanCancelled,
                TcpScanFailed,
                tcp_scan,
            )
            try:
                tcp_accepted = auto_confirm or _confirm_batch_scan(
                    "tcp_scan", active_ips, TCP_PORTS, profile,
                )
            except (KeyboardInterrupt, typer.Abort):
                # Interrupted at the prompt: no TCP host was scanned, and the
                # scan stops before UDP, which is therefore not executed either.
                for ip in active_ips:
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_CANCELLED)
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_CANCELLED)
                raise
            if not tcp_accepted:
                tcp_cancelled = len(active_ips)
                for ip in active_ips:
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_CANCELLED)
            tcp_targets = active_ips if tcp_accepted else []
            for ip in tcp_targets:
                try:
                    # The batch consent above covers every host: no per-host prompt.
                    findings = tcp_scan(ip, session_id, profile=profile, auto_confirm=True)
                except TcpScanFailed:
                    tcp_fail += 1
                    tcp_failed_hosts.append(ip)
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_FAILED)
                except TcpScanCancelled:
                    tcp_cancelled += 1
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_CANCELLED)
                except (KeyboardInterrupt, typer.Abort):
                    # Interrupted on this host: record it, then stop the pipeline.
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_CANCELLED)
                    raise
                except Exception:
                    # Unexpected error: record it, then propagate (no masking).
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_FAILED)
                    raise
                else:
                    # Persist this host's open ports now, so the stored open_ports
                    # count always matches the stored findings (T20).
                    if findings:
                        persist_findings(findings)
                    record_run_detail(ip, "tcp_scan", getattr(findings, "phase_result", None))
                    all_tcp_findings.extend(findings)
                    tcp_ok += 1
                    record_outcome(ip, "tcp_scan", SCAN_OUTCOME_COMPLETED,
                                   open_ports=len(findings))
            tcp_detail = (
                f"{tcp_ok}/{len(active_ips)} hosts scanned"
                + (f" — {tcp_fail} failed" if tcp_fail else "")
                + (f" — {tcp_cancelled} cancelled" if tcp_cancelled else "")
            )
            if tcp_ok == len(active_ips):
                tcp_status = "ok"
            elif tcp_ok == 0 and tcp_fail == 0:
                tcp_status = "cancelled"
            elif tcp_ok == 0 and tcp_fail > 0:
                tcp_status = "failed"
            else:
                tcp_status = "partial"
            result.add("tcp_scan", tcp_status, tcp_detail, failed_hosts=tcp_failed_hosts)

        # ── Step 4 — UDP scan ─────────────────────────────────────────────────
        udp_ok, udp_fail, udp_cancelled = 0, 0, 0
        udp_failed_hosts = []
        active_step = "udp_scan"
        all_udp_findings = []
        if active_ips:
            from detect.udp_scan import (
                DEFAULT_UDP_PORTS as UDP_PORTS,
                UdpScanCancelled,
                UdpScanFailed,
                udp_scan,
            )
            # Separate consent: a refused TCP batch does not decide for UDP.
            try:
                udp_accepted = auto_confirm or _confirm_batch_scan(
                    "udp_scan", active_ips, UDP_PORTS, profile,
                )
            except (KeyboardInterrupt, typer.Abort):
                # Interrupted at the prompt: no UDP probe was sent.
                for ip in active_ips:
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_CANCELLED)
                raise
            if not udp_accepted:
                udp_cancelled = len(active_ips)
                for ip in active_ips:
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_CANCELLED)
            udp_targets = active_ips if udp_accepted else []
            for ip in udp_targets:
                try:
                    # The batch consent above covers every host: no per-host prompt.
                    findings = udp_scan(ip, session_id, profile=profile, auto_confirm=True)
                except UdpScanFailed:
                    udp_fail += 1
                    udp_failed_hosts.append(ip)
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_FAILED)
                except UdpScanCancelled:
                    udp_cancelled += 1
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_CANCELLED)
                except (KeyboardInterrupt, typer.Abort):
                    # Interrupted on this host: record it, then stop the pipeline.
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_CANCELLED)
                    raise
                except Exception:
                    # Unexpected error: record it, then propagate (no masking).
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_FAILED)
                    raise
                else:
                    if findings:  # same rule as TCP (T20)
                        persist_findings(findings)
                    record_run_detail(ip, "udp_scan", getattr(findings, "phase_result", None))
                    all_udp_findings.extend(findings)
                    udp_ok += 1
                    record_outcome(ip, "udp_scan", SCAN_OUTCOME_COMPLETED,
                                   open_ports=len(findings))
            udp_detail = (
                f"{udp_ok}/{len(active_ips)} hosts scanned"
                + (f" — {udp_fail} failed" if udp_fail else "")
                + (f" — {udp_cancelled} cancelled" if udp_cancelled else "")
            )
            if udp_ok == len(active_ips):
                udp_status = "ok"
            elif udp_ok == 0 and udp_fail == 0:
                udp_status = "cancelled"
            elif udp_ok == 0 and udp_fail > 0:
                udp_status = "failed"
            else:
                udp_status = "partial"
            result.add("udp_scan", udp_status, udp_detail, failed_hosts=udp_failed_hosts)

        # ── Step 4b — Service detection (optional, D-SCAN-MODES-01) ─────────
        if enable_service_detection and active_ips:
            active_step = "services_detection"
            from detect.tcp_scan import (
                TcpScanCancelled as _TcpScanCancelled,
                TcpScanFailed as _TcpScanFailed,
                run_service_detection_pass,
            )
            svc_ok, svc_fail, svc_failed_hosts = 0, 0, []
            open_ports_by_ip = _extract_open_ports(all_tcp_findings)
            svc_targets = [ip for ip in active_ips if open_ports_by_ip.get(ip)]
            # CL-08: a host with no open TCP port has nothing to rescan and is
            # recorded as EMPTY, whether or not other hosts are probed.
            for ip in active_ips:
                if not open_ports_by_ip.get(ip):
                    record_outcome(ip, "services_detection", SCAN_OUTCOME_EMPTY)
            if not svc_targets:
                result.add("services_detection", "empty", "no open TCP ports to rescan")
            else:
                try:
                    svc_accepted = auto_confirm or _confirm_batch_scan(
                        "services_detection",
                        svc_targets,
                        _format_port_summary(open_ports_by_ip, svc_targets),
                        profile,
                    )
                except (KeyboardInterrupt, typer.Abort):
                    for ip in svc_targets:
                        record_outcome(ip, "services_detection", SCAN_OUTCOME_CANCELLED)
                    raise
                if not svc_accepted:
                    for ip in svc_targets:
                        record_outcome(ip, "services_detection", SCAN_OUTCOME_CANCELLED)
                    result.add("services_detection", "cancelled", "user cancelled")
                else:
                    svc_findings: List[Finding] = []
                    for ip in svc_targets:
                        try:
                            svc_host_findings = run_service_detection_pass(
                                ip, session_id,
                                open_ports=open_ports_by_ip[ip],
                                profile=profile,
                                auto_confirm=True,
                            )
                            svc_findings.extend(svc_host_findings)
                            record_run_detail(
                                ip, "services_detection",
                                getattr(svc_host_findings, "phase_result", None),
                            )
                            svc_ok += 1
                            record_outcome(ip, "services_detection", SCAN_OUTCOME_COMPLETED)
                        except _TcpScanFailed:
                            svc_fail += 1
                            svc_failed_hosts.append(ip)
                            record_outcome(ip, "services_detection", SCAN_OUTCOME_FAILED)
                        except _TcpScanCancelled:
                            record_outcome(ip, "services_detection", SCAN_OUTCOME_CANCELLED)
                        except (KeyboardInterrupt, typer.Abort):
                            record_outcome(ip, "services_detection", SCAN_OUTCOME_CANCELLED)
                            raise
                    # NF-01: svc_findings carry fresh UUIDs distinct from the
                    # original TCP Finding ids. They are never persisted as
                    # rows: _merge_service_versions enriches all_tcp_findings in
                    # memory, and step 9 persists the original ids with the
                    # enriched service_version. No orphan records are created.
                    _merge_service_versions(all_tcp_findings, svc_findings)
                    svc_detail = (
                        f"{svc_ok}/{len(svc_targets)} hosts enriched"
                        + (f" — {svc_fail} failed" if svc_fail else "")
                    )
                    result.add(
                        "services_detection",
                        "ok" if svc_fail == 0 else "partial",
                        svc_detail,
                        failed_hosts=svc_failed_hosts,
                    )
        # ── Step 4c — OS detection (optional, D-SCAN-MODES-01) ──────────────
        if enable_os_detection and active_ips:
            active_step = "os_detection"
            from recon.device_fingerprint import run_os_detection
            os_ok, os_fail, os_failed_hosts = 0, 0, []
            # --os was provided explicitly on the command line: the user has
            # already consented to this pass, so no extra prompt is shown.
            os_updated: List[Finding] = []
            for ip in active_ips:
                try:
                    # Never raises: timeout, missing sudo and nmap errors all
                    # produce None (D-SCAN-MODES-04), so truncated XML is never
                    # parsed and previous results stay valid.
                    os_xml = run_os_detection(ip)
                except (KeyboardInterrupt, typer.Abort):
                    record_outcome(ip, "os_detection", SCAN_OUTCOME_CANCELLED)
                    raise
                if os_xml is None:
                    os_fail += 1
                    os_failed_hosts.append(ip)
                    record_outcome(ip, "os_detection", SCAN_OUTCOME_FAILED)
                    continue
                os_updated.extend(
                    _update_os_findings(host_findings, ip, os_xml, session_id)
                )
                os_ok += 1
                record_outcome(ip, "os_detection", SCAN_OUTCOME_COMPLETED)
            if os_updated:
                # Persist the enriched device_fingerprint Findings under their
                # original ids; an OS failure never erases prior results.
                persist_findings(os_updated)
                for f in os_updated:
                    if f.risk_score is not None:
                        update_finding_risk_score(session_id, f.id, f.risk_score)
            os_detail = (
                f"{os_ok}/{len(active_ips)} OS detected"
                + (f" — {os_fail} failed" if os_fail else "")
            )
            result.add(
                "os_detection",
                "ok" if os_fail == 0 else ("failed" if os_ok == 0 else "partial"),
                os_detail,
                failed_hosts=os_failed_hosts,
            )
        # ── Step 5 — CVE enrichment ───────────────────────────────────────────
        active_step = "cve_enrichment"
        all_port_findings = all_tcp_findings + all_udp_findings
        enriched = all_port_findings
        if all_port_findings:
            try:
                from detect.service_detection import enrich_findings
                # Build OS context from device_fingerprint findings so that
                # CVE entries requiring version confirmation (e.g. EternalBlue)
                # can be qualified against the detected OS instead of relying
                # solely on the (often ambiguous) nmap banner.
                _asset_context = {
                    f.target_ip: f.service_version
                    for f in host_findings
                    if f.module == "device_fingerprint" and f.service_version
                }
                enriched = enrich_findings(all_port_findings, asset_context=_asset_context or None)
                result.add("cve_enrichment", "ok", f"{len(enriched)} finding(s) processed")
            except (KeyboardInterrupt, typer.Abort):
                raise
            except Exception as exc:
                result.add("cve_enrichment", "failed", str(exc))

        try:
            from detect.service_detection import get_cve_kb_status
            kb_status = get_cve_kb_status()
        except (KeyboardInterrupt, typer.Abort):
            raise
        except Exception:
            kb_status = None
        if kb_status is not None and kb_status != "ok":
            display(
                f"[yellow]CVE enrichment degraded: knowledge base {kb_status}. "
                "Findings may lack CVE references.[/yellow]"
            )

        # ── Step 6 — Misconfiguration detection ───────────────────────────────
        active_step = "misconfig_detection"
        misconfig_findings = []
        if active_ips and enriched:
            mc_ok, mc_fail, mc_failed_hosts = 0, 0, []
            from detect.misconfig_detection import detect_misconfigs
            for ip in active_ips:
                try:
                    ip_findings = [f for f in enriched if f.target_ip == ip]
                    mc = detect_misconfigs(ip_findings, session_id)
                    misconfig_findings.extend(mc)
                    mc_ok += 1
                except (KeyboardInterrupt, typer.Abort):
                    raise
                except Exception as exc:
                    mc_fail += 1
                    mc_failed_hosts.append(ip)
            if mc_fail == 0:
                result.add("misconfig_detection", "ok",
                           f"{len(misconfig_findings)} misconfiguration(s) found")
            else:
                result.add("misconfig_detection", "failed" if mc_ok == 0 else "partial",
                           f"{mc_ok}/{len(active_ips)} réussis",
                           failed_hosts=mc_failed_hosts)

        # ── Step 8 — Explanation enrichment ───────────────────────────────────
        # Explanation failures are non-critical for the Findings themselves, but
        # remain observable so the session can be marked partial.
        active_step = "explanation"
        all_findings = enriched + misconfig_findings
        explained = []
        explanation_failures = 0
        try:
            from knowledge.knowledge_base import get_explanation_for_finding
        except (KeyboardInterrupt, typer.Abort):
            raise
        except Exception:
            get_explanation_for_finding = None
            if all_findings:
                explanation_failures = 1

        for f in all_findings:
            if get_explanation_for_finding is not None and f.explanation is None:
                try:
                    exp = get_explanation_for_finding(
                        f.module, f.target_service, cve_refs=f.cve_refs
                    )
                    if exp:
                        f = dataclasses.replace(f, explanation=exp)
                except (KeyboardInterrupt, typer.Abort):
                    raise
                except Exception:
                    explanation_failures += 1
            explained.append(f)

        if explanation_failures:
            result.add(
                "explanation",
                "partial",
                f"{len(explained)} finding(s) processed — "
                f"{explanation_failures} explanation failure(s)",
            )
        else:
            result.add("explanation", "ok", f"{len(explained)} finding(s) processed")

        # ── Step 9 — Risk scoring ─────────────────────────────────────────────
        active_step = "risk_scoring"
        scored = explained
        try:
            from core.risk_scorer import score_findings, get_global_score
            scored = score_findings(explained)
            result.global_score = get_global_score(scored)
            result.add("risk_scoring", "ok",
                       f"worst current threat: {result.global_score:.1f}" if result.global_score else "no qualifying findings")
        except (KeyboardInterrupt, typer.Abort):
            raise
        except Exception as exc:
            result.add("risk_scoring", "failed", str(exc))

        active_step = "persist"
        # ── Step 9 — Persist final findings ───────────────────────────────────
        try:
            persist_findings(scored)
            for f in scored:
                if f.risk_score is not None:
                    update_finding_risk_score(session_id, f.id, f.risk_score)
            result.findings_count = len(persisted_by_id)
            result.add("persist", "ok", f"{result.findings_count} résultat(s) enregistré(s) pendant le scan actuel")
        except (KeyboardInterrupt, typer.Abort):
            raise
        except Exception as exc:
            result.findings_count = len(persisted_by_id)
            result.add("persist", "failed", str(exc))

        return list(persisted_by_id.values())

    except (KeyboardInterrupt, typer.Abort):
        session_close_status = "partial"
        if active_step == "discover":
            discover_status = "CANCELLED"
        detail = "Interrupted by user"
        failed_hosts = []
        if active_step == "tcp_scan":
            detail += f" — {tcp_ok}/{len(active_ips)} hosts scanned — {tcp_fail} failed"
            failed_hosts = tcp_failed_hosts
        elif active_step == "udp_scan":
            detail += f" — {udp_ok}/{len(active_ips)} hosts scanned — {udp_fail} failed"
            failed_hosts = udp_failed_hosts
        result.add(active_step, "cancelled", detail, failed_hosts=failed_hosts)
        raise
    except Exception:
        session_close_status = "failed"
        raise

    finally:
        result.current_findings = list(persisted_by_id.values())
        result.findings_count = len(persisted_by_id)
        if session_close_status not in ("failed", "partial"):
            session_close_status = {
                "SUCCESS": "completed",
                "PARTIAL": "partial",
                "FAILED": "failed",
            }[result.overall_status]
        try:
            close_session(
                session_id,
                status=session_close_status,
                discover_status=discover_status,
            )
        except Exception as exc:
            display(
                "[yellow]Warning: session could not be closed cleanly: "
                f"{exc}[/yellow]"
            )

        try:
            result.session_findings = get_findings(session_id)
        except Exception:
            # A failed read is unknown, never a fabricated zero count.
            result.session_findings = None
            display("[yellow]Warning: session totals unavailable.[/yellow]")

        if session_lock is not None:
            session_lock.release()


def _refresh_scan_state(
    result: PipelineResult,
    findings: List[Finding],
) -> None:
    """Recompute the current risk state from the final Finding collection.

    Deep passes (-sV, -O) run after the standard pipeline's risk_scoring step.
    Reusing that earlier score would make the definitive CLI summary disagree
    with the persisted JSON/HTML reports. The global score is therefore
    recomputed from the final Findings, using the same rule as the scorer:
    worst OPEN, non-inventory Finding with confidence >= 0.7.

    A failure here is never allowed to invalidate a completed scan.
    """
    try:
        from core.risk_scorer import get_global_score
        result.global_score = get_global_score(list(findings))
    except (KeyboardInterrupt, typer.Abort):
        raise
    except Exception:
        pass
    # Keep the rendered step line consistent with the definitive summary:
    # the final summary reuses the same steps as the intermediate one.
    for step in result.steps:
        if step.name == "risk_scoring" and step.status == "ok":
            step.detail = (
                f"worst current threat: {result.global_score:.1f}"
                if result.global_score is not None
                else "no qualifying findings"
            )
    result.session_findings = list(findings)


def _render_scan_summary(
    result: PipelineResult,
    findings: List[Finding],
) -> None:
    """Display pipeline steps, findings by severity, and final status."""
    from core.finding import Severity
    severity_counts = {severity.value: 0 for severity in Severity}
    for finding in findings:
        if _is_inventory_observation(finding):
            continue
        severity = getattr(finding, "severity", None)
        severity_value = getattr(severity, "value", severity)
        if severity_value in severity_counts:
            severity_counts[severity_value] += 1

    display("")
    for step in result.steps:
        color = step.color()
        display(f"[{color}]{step.icon()} {step.name} [{step.status.upper()}][/{color}]"
                + (f"  [dim]{step.detail}[/dim]" if step.detail else ""))
        for host in step.failed_hosts:
            display(f"  [dim]└─ {host}[/dim]")

    # SCAN-01: show non-certified scan proofs instead of implying completeness.
    for phase in result.phase_results:
        if phase.completeness.value != "complete":
            label = phase.phase or phase.protocol.value
            display(
                f"  [dim]Preuve {escape(label)} {escape(phase.target)} : "
                f"non certifiée ({phase.completeness.value})[/dim]"
            )

    severity_table = Table(title="Security Findings — scan actuel", box=box.ROUNDED)
    severity_table.add_column("Severity", style="bold")
    severity_table.add_column("Count", justify="right")
    for severity in Severity:
        severity_table.add_row(severity.name, str(severity_counts[severity.value]))
    display(severity_table)

    display("\n" + "─" * 40)
    status = result.overall_status
    status_color = {"SUCCESS": "green", "PARTIAL": "yellow", "FAILED": "red"}.get(status, "white")
    display(f"[bold {status_color}]RÉSULTAT : {status}[/bold {status_color}]")
    display("─" * 40)
    display(f"[dim]Session:[/dim] {result.session_id}")
    inventory = sum(_is_inventory_observation(f) for f in findings)
    display(f"Findings de sécurité enregistrés pendant le scan actuel : {len(findings) - inventory}")
    display(f"Observations d’inventaire enregistrées pendant le scan actuel : {inventory}")
    stored = result.session_findings
    if stored is None:
        display("Findings de sécurité présents dans la session : indisponible")
        display("Observations d’inventaire présentes dans la session : indisponible")
        display("Total des résultats présents dans la session : indisponible")
    else:
        stored_inventory = sum(_is_inventory_observation(f) for f in stored)
        stored_security = len(stored) - stored_inventory
        display(f"Findings de sécurité présents dans la session : {stored_security}")
        display(f"Observations d’inventaire présentes dans la session : {stored_inventory}")
        display(f"Total des résultats présents dans la session : {len(stored)} "
                f"(sécurité : {stored_security}, inventaire : {stored_inventory})")
    if result.global_score is not None:
        display(f"[dim]Worst Current Threat:[/dim] {result.global_score:.1f}/100")
    display(f"\n[dim]› netlab findings list --session {result.session_id}[/dim]")
    display(f"[dim]› netlab report generate --session {result.session_id} --format html[/dim]")

    if result.failure_count:
        label = ("étape en échec ou partiellement exécutée" if result.failure_count == 1
                 else "étapes en échec ou partiellement exécutées")
        display(f"\n[yellow]⚠ {result.failure_count} {label}.[/yellow]")

    _render_contextual_suggestions(findings, result)


def _render_contextual_suggestions(
    findings: List[Finding],
    result: PipelineResult,
) -> None:
    """Suggest standalone follow-up commands based on open ports (never auto-run)."""
    executed_steps = {step.name for step in result.steps}
    finding_modules = {f.module for f in findings}

    skip_smb = "smb_enum" in executed_steps or "smb_enum" in finding_modules
    skip_creds = (
        "creds_check" in executed_steps
        or "default_creds" in executed_steps
        or "default_creds" in finding_modules
    )

    suggestions: List[str] = []
    seen: set[str] = set()

    for finding in findings:
        ip = finding.target_ip
        port = finding.target_port
        if not ip or port is None:
            continue

        if port == 445 and not skip_smb:
            cmd = f"netlab smb_enum --target {ip}"
            if cmd not in seen:
                seen.add(cmd)
                suggestions.append(f"Port 445 open on {ip} → {cmd}")
        elif port in (21, 161) and not skip_creds:
            cmd = f"netlab creds_check --target {ip}"
            if cmd not in seen:
                seen.add(cmd)
                suggestions.append(f"Port {port} open on {ip} → {cmd}")

    if not suggestions:
        return

    body = "Suggested follow-up (optional — you decide):\n" + "\n".join(
        f"  • {line}" for line in suggestions
    )
    display(Panel(body, title="Contextual suggestions", border_style="cyan"))


# ---------------------------------------------------------------------------
# netlab findings
# ---------------------------------------------------------------------------

@findings_app.callback(invoke_without_command=True)
def findings_main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        display(Text("Usage: netlab findings "
                     f"[{'|'.join(ctx.command.list_commands(ctx))}] — --help pour les options",
                     style="yellow"))


@findings_app.command("list", epilog=FINDINGS_EXAMPLES)
def findings_list(
    session: str = typer.Option(..., "--session", "-s", help="SESSION_ID obligatoire : reprendre celui affiché dans le bilan du scan."),
) -> None:
    """Lister les Findings par machine pour une session explicite.

    Sépare les Findings de sécurité (plus sévères en premier) des observations
    d’inventaire. SESSION_ID n’est ni un CIDR ni le NETWORK_ID de Sentinel.
    """
    try:
        from core.database import get_findings
        findings = get_findings(session)
        if not findings:
            display(f"[yellow]No findings for session {session}.[/yellow]")
            return
        _render_grouped_findings(findings)
    except Exception as exc:
        display(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1)


def _resolve_cli_finding(session_id: str, identifier: str):
    """Resolve a Finding ID without silently accepting a short-ID collision."""
    from core.database import resolve_finding_id
    from core.finding import format_finding_id

    matches = resolve_finding_id(session_id, identifier)
    if not matches:
        raise ValueError(f"Finding '{identifier}' not found in session {session_id}.")
    if len(matches) > 1:
        candidates = ", ".join(
            f"{format_finding_id(item.id)} (internal: {item.id})" for item in matches
        )
        raise ValueError(
            f"Ambiguous Finding ID '{identifier}': {len(matches)} Findings match. "
            f"Use the full internal ID. Matches: {candidates}"
        )
    return matches[0]


@findings_app.command("show")
def findings_show(
    finding_id: str = typer.Argument(..., help="Finding ID."),
    session:    str = typer.Option(..., "--session", "-s", help="Session ID."),
) -> None:
    """Show full details of a single finding."""
    try:
        finding = _resolve_cli_finding(session, finding_id)
        _render_finding_detail(finding)
    except typer.Exit:
        raise
    except Exception as exc:
        display(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1)


@findings_app.command("explain")
def findings_explain(
    finding_id: str = typer.Argument(..., help="Finding ID."),
    session:    str = typer.Option(..., "--session", "-s", help="Session ID."),
) -> None:
    """Display the 3-angle explanation for a finding (what / attack / defense)."""
    try:
        finding = _resolve_cli_finding(session, finding_id)
        if finding.explanation is None:
            # Attempt a live KB lookup (covers findings stored before the KB
            # was enriched, and findings whose explanation was not set at scan
            # time). Pass cve_refs so CVE-specific rules take priority.
            try:
                from knowledge.knowledge_base import get_explanation_for_finding
                exp = get_explanation_for_finding(
                    finding.module, finding.target_service, cve_refs=finding.cve_refs
                )
                if exp:
                    finding = dataclasses.replace(finding, explanation=exp)
            except Exception:
                pass
        if finding.explanation is None:
            display(
                "[yellow]No explanation available for this finding.[/yellow]\n"
                "The detection rule has no matching entry in the knowledge base yet."
            )
            return
        _render_explanation(finding)
    except typer.Exit:
        raise
    except Exception as exc:
        display(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1)


@findings_app.command("rescan")
def findings_rescan(
    session: str = typer.Option(..., "--session", "-s", help="Session ID."),
    finding: Optional[str] = typer.Option(None, "--finding", help="Only verify one Finding."),
) -> None:
    """Verify Findings in the original session without creating a new session."""
    if not typer.confirm(f"Verify Findings for session {session}?", default=False):
        display("[yellow]VERIFY cancelled.[/yellow]")
        raise typer.Exit(code=0)

    try:
        outcome = _run_verify(session, finding)
    except SessionBusyError as exc:
        display(f"[red]SESSION_BUSY:[/red] {escape(str(exc))}")
        raise typer.Exit(code=1)
    except Exception as exc:
        display(f"[red]VERIFY failed:[/red] {exc}")
        raise typer.Exit(code=1)

    _render_verify_summary(outcome)
    if outcome["status"] == "FAILED":
        raise typer.Exit(code=1)


_VERIFY_PREVIOUS_OBSERVATION = "[SCAN-01 VERIFY previous observation]"


def _finding_fingerprint(finding: Finding, session: dict) -> str:
    """Return a stable identity for a Finding inside its audit context.

    For port Findings the stable subject is the port itself (SCAN-01 D-6/B08):
    ``(session, module/protocol, target_ip, target_port)``. The service name,
    version and category are mutable observations and must not create a new
    identity when they change.

    Findings without a port keep the historic payload, including service and
    category, because their identity was not part of the B08 decision.
    """
    if finding.target_port is not None:
        payload = {
            "context": {
                "session_id": session["id"],
            },
            "finding": {
                "module": finding.module,
                "target_ip": finding.target_ip,
                "target_port": finding.target_port,
            },
        }
    else:
        payload = {
            "context": {
                "session_id": session["id"],
                "target": session["target"],
            },
            "finding": {
                "module": finding.module,
                "category": finding.category.value,
                "target_ip": finding.target_ip,
                "target_port": finding.target_port,
                "target_service": finding.target_service,
            },
        }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _merge_evidence(previous: Evidence, fresh: Evidence) -> Evidence:
    """Preserve the previous observation next to the fresh one (D-6).

    The Finding contract has a single ``Evidence`` slot. Without adding a new
    field (which would require an explicit contract change), the fresh raw
    fragment stays first and the immediately previous observation is appended
    in a clearly delimited block carrying its command and run_ref. Older
    observations remain available in the append-only ``scan_run_details``
    table through their own ``run_ref``; only the immediate predecessor is
    duplicated in the Finding itself to avoid unbounded growth.
    """
    previous_raw = previous.raw or ""
    marker = f"\n\n{_VERIFY_PREVIOUS_OBSERVATION}\n"
    if marker in previous_raw:
        # Keep one level of history only: drop the block preserved by the
        # previous VERIFY instead of nesting copies indefinitely.
        previous_raw = previous_raw.split(marker, 1)[0]
    block = (
        f"{marker}"
        f"command: {previous.command or ''}\n"
        f"run_ref: {previous.run_ref or ''}\n"
        f"raw:\n{previous_raw}"
    )
    return Evidence(
        raw=f"{fresh.raw or ''}{block}",
        command=fresh.command,
        run_ref=fresh.run_ref,
    )


def _verify_closure_authorized(outcome: dict, original: Finding) -> bool:
    """Return whether a successful control proves this Finding is closed.

    SCAN-01 D-2 is strict for port Findings: the run must be COMPLETE, the port
    must belong to the effective scanned scope, an explicit ``<port>`` element
    must carry CLOSED with ATTRIBUTED provenance, and the protocol must match.
    UDP never closes while its completeness gate is unavailable.

    Rule Findings (misconfigurations) are not port identities: their absence is
    accepted only when a COMPLETE certified TCP run observed every port in the
    control scope explicitly as OPEN or CLOSED. A UDP-backed rule can never
    close. This keeps "absence of a Finding" from becoming proof by itself.
    """
    phase_result = outcome.get("phase_result")
    if phase_result is None:
        return False
    if phase_result.protocol is PortProtocol.UDP:
        return False
    if phase_result.target != original.target_ip:
        return False

    if original.module in ("tcp_scan", "udp_scan"):
        if original.module != "tcp_scan":
            # No UDP closure is possible while the SCAN-01 gate is unavailable.
            return False
        if phase_result.protocol is not PortProtocol.TCP:
            return False
        if original.target_port is None:
            return False
        scope = expand_scope(phase_result.scope_signature)
        if scope is None or original.target_port not in scope:
            return False
        return closure_proven(phase_result, original.target_port)

    if original.module == "sentinel.new_port":
        # Sentinel new_port closure rests on one TCP port identity: require a
        # TCP certificate target/scope match and an explicit certified CLOSED
        # state, never the generic rule-Findings branch that accepts OPEN.
        if phase_result.protocol is not PortProtocol.TCP:
            return False
        target_port = original.target_port
        if target_port is None or not is_valid_port(target_port):
            return False
        scope = expand_scope(phase_result.scope_signature)
        if scope is None or target_port not in scope:
            return False
        return closure_proven(phase_result, target_port)

    # Misconfiguration / rule Findings: prove that the control observed every
    # port of its scope explicitly, on a COMPLETE certified run, then trust the
    # rule re-evaluation. UDP-backed rules were already rejected above.
    if original.target_port is None:
        return False
    scope = expand_scope(phase_result.scope_signature)
    if scope is None or not scope:
        return False
    if phase_result.completeness is not Completeness.COMPLETE:
        return False
    for port in scope:
        state = phase_result.port_states.get(port)
        if state is None:
            return False
        if state.attribution is not Attribution.ATTRIBUTED:
            return False
        if state.state_origin is not StateOrigin.EXPLICIT_PORT_ELEMENT:
            return False
        if state.state not in (ObservedPortState.OPEN, ObservedPortState.CLOSED):
            return False
    return True


def _recalculate_verified_finding(
    current: Finding,
    original: Finding,
    asset_context: Optional[dict],
) -> Finding:
    """Merge a fresh observation into an existing Finding (D-6).

    Identity and historical metadata come from the original Finding. Mutable
    observation data (service, version, category) comes from the fresh scan.
    When the service or version changed, CVEs, severity, CVSS and explanation
    are recomputed from the real local knowledge base instead of copying the
    stale values. When they did not change, the previous analysis is preserved.
    ``score_findings`` remains the only risk-score calculator.
    """
    changed = (
        current.target_service != original.target_service
        or current.service_version != original.service_version
    )
    if changed:
        from detect.service_detection import enrich_findings

        enriched = enrich_findings(
            [current], asset_context=asset_context or None,
        )[0]
        from knowledge.knowledge_base import get_explanation_for_finding

        explanation = get_explanation_for_finding(
            enriched.module,
            enriched.target_service,
            cve_refs=enriched.cve_refs,
        )
        severity = enriched.severity
        cvss_score = enriched.cvss_score
        cve_refs = list(enriched.cve_refs)
        remediation_cmd = (
            original.remediation_cmd
            if enriched.target_service == original.target_service
            else enriched.remediation_cmd
        )
        evidence = _merge_evidence(original.evidence, current.evidence)
    else:
        enriched = current
        explanation = original.explanation
        severity = original.severity
        cvss_score = original.cvss_score
        cve_refs = list(original.cve_refs)
        remediation_cmd = original.remediation_cmd
        # No observation changed: keep the same proof rather than duplicating
        # it on every identical re-observation.
        evidence = original.evidence

    return dataclasses.replace(
        enriched,
        id=original.id,
        session_id=original.session_id,
        created_at=original.created_at,
        # Port certainty and exposure are properties of the Finding/host, not
        # of the service banner observed in this run.
        confidence=original.confidence,
        exposure=original.exposure,
        severity=severity,
        cvss_score=cvss_score,
        cve_refs=cve_refs,
        evidence=evidence,
        explanation=explanation,
        remediation_cmd=remediation_cmd,
        status=FindingStatus.OPEN,
        # score_findings() recomputes this from the fields above.
        risk_score=None,
    )


def _record_verify_run_detail(session_id: str, phase_result) -> None:
    """Persist the proof row of one VERIFY scanner execution (D-6/D-8).

    The fresh Finding's ``evidence.run_ref`` must point to a real append-only
    row. Failures stay visible but never turn a completed VERIFY into a crash.
    """
    if phase_result is None:
        return
    try:
        from core.database import save_scan_run_detail

        save_scan_run_detail(
            session_id,
            target_ip=phase_result.target,
            phase=phase_result.phase or "verify",
            protocol=phase_result.protocol.value,
            run_ref=phase_result.run_ref,
            completeness=phase_result.completeness.value,
            argv_redacted=shlex.join(phase_result.invoked_argv),
            returncode=phase_result.process_rc,
            scope_signature=phase_result.scope_signature,
            defect_reasons=",".join(defect_summary(phase_result.defects)),
            timed_out=phase_result.timed_out,
            cancelled=phase_result.cancelled,
            launch_error=phase_result.launch_error,
        )
    except Exception as exc:
        display(
            "[yellow]Warning: VERIFY scan proof could not be stored for "
            f"{escape(phase_result.target)}: {escape(str(exc))}[/yellow]"
        )


def _control_technique(target_ip: str, profile: str, ports: str) -> "object":
    """Return the technique the VERIFY control's own argv states, or None.

    Read from the exact command the control will run, never from the session
    profile: a profile name is not a proof of the technique on the wire.
    """
    from core.scan_adapters import technique_from_argv
    from detect.tcp_scan import build_tcp_command

    return technique_from_argv(build_tcp_command(target_ip, profile, ports))


def _d07_refuses_automatic_closure(
    original_technique: "object",
    control_technique: "object",
) -> "tuple[bool, str]":
    """D-07 guard: a CONNECT→SYN upgrade never closes a Finding on its own.

    A historical Finding carries no recorded production technique, so
    ``original_technique is None`` leaves the direction unestablished and this
    guard stays inert: the existing VERIFY status behaviour is unchanged until a
    persisted context (L4) supplies the original observation. When both
    techniques are known and the control is the privileged SYN upgrade of a
    CONNECT observation, closure requires an explicit owner decision (D-07 /
    C28); this control must not take it.
    """
    from core.scan_context import Technique

    if original_technique is None or control_technique is None:
        return False, ""
    if (
        original_technique is Technique.TCP_CONNECT
        and control_technique is Technique.TCP_SYN
    ):
        return True, "D-07: CONNECT→SYN upgrade cannot close a Finding automatically"
    return False, ""


def _verify_control(finding: Finding, session: dict) -> dict:
    """Run the smallest real control capable of verifying one Finding."""
    from detect.tcp_scan import (
        TcpScanCancelled,
        TcpScanFailed,
        tcp_scan_port_state,
    )
    from detect.udp_scan import UdpScanCancelled, UdpScanFailed, udp_scan

    module = finding.module
    profile = session["profile"]
    target_ip = finding.target_ip
    session_id = session["id"]

    def run_tcp_control(ports: str, *, include_port_state: bool = False) -> dict:
        """Run one TCP control and preserve the target port state and proof."""
        result = tcp_scan_port_state(
            target_ip, session_id, profile=profile,
            ports=ports, auto_confirm=True,
        )
        state = result.states.get(finding.target_port, "unknown")
        refused, refusal_detail = _d07_refuses_automatic_closure(
            None,
            _control_technique(target_ip, profile, ports),
        )
        if refused:
            return {"state": "PARTIAL", "findings": [], "detail": refusal_detail}
        if state == "filtered":
            return {
                "state": "PARTIAL",
                "findings": [],
                "detail": f"TCP port {finding.target_port} is filtered",
            }
        if state not in {"open", "closed"}:
            return {
                "state": "PARTIAL",
                "findings": [],
                "detail": f"TCP port {finding.target_port} state is unknown",
            }
        outcome = {
            "state": "SUCCESS",
            "findings": result.findings,
            "detail": "TCP control completed",
            "phase_result": getattr(result, "phase_result", None),
        }
        if include_port_state:
            outcome["port_state"] = state
        return outcome

    try:
        if module == "tcp_scan":
            if finding.target_port is None:
                return {"state": "PARTIAL", "findings": [], "detail": "TCP Finding has no port"}
            return run_tcp_control(str(finding.target_port))

        if module == "udp_scan":
            if finding.target_port is None:
                return {"state": "PARTIAL", "findings": [], "detail": "UDP Finding has no port"}
            from detect.udp_scan import UDP_COMPLETENESS_UNAVAILABLE_MESSAGE

            current = udp_scan(
                target_ip, session_id, profile=profile,
                ports=str(finding.target_port), auto_confirm=True,
            )
            return {
                "state": "SUCCESS",
                "findings": current,
                "detail": UDP_COMPLETENESS_UNAVAILABLE_MESSAGE,
                "phase_result": getattr(current, "phase_result", None),
            }

        if module == "sentinel.new_port":
            if finding.target_port is None:
                return {
                    "state": "PARTIAL",
                    "findings": [],
                    "detail": "Sentinel new_port Finding has no port",
                }
            tcp_result = run_tcp_control(
                str(finding.target_port), include_port_state=True,
            )
            if tcp_result["state"] != "SUCCESS":
                return tcp_result
            port_state = tcp_result.get("port_state")
            if port_state == "closed":
                return {
                    "state": "SUCCESS",
                    "findings": [],
                    "detail": f"TCP port {finding.target_port} is closed",
                    "phase_result": tcp_result.get("phase_result"),
                }
            if port_state != "open":
                return {
                    "state": "PARTIAL",
                    "findings": [],
                    "detail": f"TCP port {finding.target_port} state is unknown",
                }
            phase_result = tcp_result.get("phase_result")
            certificate = None
            if phase_result is not None:
                certificate = phase_result.port_states.get(finding.target_port)
            if (
                certificate is not None
                and certificate.state is ObservedPortState.CLOSED
            ):
                return {
                    "state": "PARTIAL",
                    "findings": [],
                    "detail": (
                        f"TCP port {finding.target_port} is open in scanner "
                        "states but CLOSED in the certified phase result"
                    ),
                }
            observation = next(
                (
                    item
                    for item in tcp_result["findings"]
                    if item.module == "tcp_scan"
                    and item.target_ip == target_ip
                    and item.target_port == finding.target_port
                    and item.evidence.raw
                ),
                None,
            )
            if observation is None:
                return {
                    "state": "PARTIAL",
                    "findings": [],
                    "detail": (
                        f"TCP port {finding.target_port} is open but no current "
                        "TCP observation supports the sentinel Finding"
                    ),
                }
            current = dataclasses.replace(
                finding,
                evidence=Evidence(
                    raw=observation.evidence.raw,
                    command=observation.evidence.command,
                    run_ref=observation.evidence.run_ref,
                ),
                status=FindingStatus.OPEN,
                risk_score=None,
            )
            return {
                "state": "SUCCESS",
                "findings": [current],
                "detail": f"TCP port {finding.target_port} is open",
                "phase_result": phase_result,
            }

        if not module.startswith("misconfig_detection."):
            return {"state": "PARTIAL", "findings": [], "detail": f"Unsupported module: {module}"}

        rule = module.split(".", 1)[1]
        control_phase_result = None
        if rule == "snmp_exposed":
            current = udp_scan(
                target_ip, session_id, profile=profile,
                ports="161", auto_confirm=True,
            )
            control_phase_result = getattr(current, "phase_result", None)
        elif rule == "http_no_https":
            tcp_result = run_tcp_control("80,443")
            if tcp_result["state"] != "SUCCESS":
                return tcp_result
            current = tcp_result["findings"]
            control_phase_result = tcp_result.get("phase_result")
        elif rule in {
            "telnet_exposed",
            "ftp_plaintext",
            "smb_signing_missing",
            "ssh_weak_version",
            "rdp_exposed",
        }:
            if finding.target_port is None:
                return {"state": "PARTIAL", "findings": [], "detail": "Misconfiguration has no port"}
            tcp_result = run_tcp_control(str(finding.target_port))
            if tcp_result["state"] != "SUCCESS":
                return tcp_result
            current = tcp_result["findings"]
            control_phase_result = tcp_result.get("phase_result")
        else:
            return {
                "state": "PARTIAL",
                "findings": [],
                "detail": f"Unsupported misconfiguration rule: {rule}",
            }

        if rule == "smb_signing_missing" and any(
            item.target_port == 445 for item in current
        ):
            return {
                "state": "PARTIAL",
                "findings": [],
                "detail": "SMB signing cannot be verified while TCP 445 remains open",
            }

        from detect.misconfig_detection import detect_misconfigs
        current_misconfigs = detect_misconfigs(current, session_id)
        current_misconfigs = [
            item for item in current_misconfigs if item.module == module
        ]
        return {
            "state": "SUCCESS",
            "findings": current_misconfigs,
            "detail": f"{rule} control completed",
            "phase_result": control_phase_result,
        }
    except (TcpScanCancelled, TcpScanFailed, UdpScanCancelled, UdpScanFailed) as exc:
        return {"state": "FAILED", "findings": [], "detail": str(exc)}
    except Exception as exc:
        return {"state": "FAILED", "findings": [], "detail": str(exc)}


def _run_verify(session_id: str, finding_id: Optional[str] = None) -> dict:
    """Verify eligible Findings in the existing session and persist the diff.

    One advisory session lock covers the whole operation, exactly like the scan
    pipeline (SCAN-01 D-13): scan and VERIFY can never write the same session at
    the same time.
    """
    from core.database import (
        get_findings, get_session,
        save_findings, update_finding_status,
    )
    from core.risk_scorer import score_findings

    session = get_session(session_id)
    if session is None:
        raise ValueError(f"Session '{session_id}' not found")

    verify_lock = acquire_session_lock(session_id)
    try:
        all_findings = get_findings(session_id)
        if finding_id is not None:
            selected = _resolve_cli_finding(session_id, finding_id)
            findings = [selected]
        else:
            findings = all_findings

        # Inventory observations are never VERIFY controls, but they carry the
        # OS context needed by CVE entries that require version confirmation.
        inventory_observations = [
            item for item in all_findings if item.module == "device_fingerprint"
        ]
        asset_context = {
            item.target_ip: item.service_version
            for item in inventory_observations
            if item.service_version
        }
        eligible = [
            item for item in findings
            if item.module != "device_fingerprint"
            and item.status in (FindingStatus.OPEN, FindingStatus.VERIFIED)
        ]
        excluded = [
            item for item in findings
            if item not in eligible and item not in inventory_observations
        ]
        outcomes = []
        current_by_fingerprint = {}
        old_by_fingerprint = {
            _finding_fingerprint(item, session): item for item in eligible
        }

        for item in eligible:
            outcome = _verify_control(item, session)
            outcome["original"] = item
            outcomes.append(outcome)
            if outcome["state"] != "SUCCESS":
                continue
            _record_verify_run_detail(session_id, outcome.get("phase_result"))
            for current in outcome["findings"]:
                current_by_fingerprint[_finding_fingerprint(current, session)] = current

        # Recalculate merged Findings before any status write: an enrichment
        # failure must leave the session untouched rather than half-verified.
        current_to_persist = []
        original_by_current_id = {}
        for fingerprint, current in current_by_fingerprint.items():
            if current.module.startswith("sentinel."):
                # Sentinel Findings are event observations with risk_score=None
                # that are never scored or rewritten by VERIFY (T23-B). Keep
                # them in current_by_fingerprint for the presence decision, but
                # do not recalculate, score or persist their evidence.
                continue
            original = old_by_fingerprint.get(fingerprint)
            if original is not None:
                current = _recalculate_verified_finding(
                    current, original, asset_context,
                )
                original_by_current_id[current.id] = original
            current_to_persist.append(current)

        failed = sum(item["state"] == "FAILED" for item in outcomes)
        partial = sum(item["state"] == "PARTIAL" for item in outcomes)
        verified = []
        still_present = []
        inconclusive = list(excluded)
        unproven = 0

        for outcome in outcomes:
            original = outcome["original"]
            if outcome["state"] != "SUCCESS":
                inconclusive.append(original)
                continue
            fingerprint = _finding_fingerprint(original, session)
            if fingerprint in current_by_fingerprint:
                if (
                    original.module.startswith("sentinel.")
                    and original.status is FindingStatus.VERIFIED
                ):
                    # The condition is observed again: a VERIFIED sentinel
                    # Finding must not stay falsely verified. Only its status
                    # changes; its evidence and unscored risk_score are kept.
                    update_finding_status(session_id, original.id, FindingStatus.OPEN)
                still_present.append(original)
            elif _verify_closure_authorized(outcome, original):
                update_finding_status(session_id, original.id, FindingStatus.VERIFIED)
                verified.append(original)
            else:
                # Absence of a current Finding is not proof of closure (INV-1).
                # Keep the Finding unchanged and make the run explicitly partial.
                unproven += 1
                inconclusive.append(original)

        # VERIFY produces current Findings just like the scan pipeline does: all
        # persisted OPEN observations must pass through the single risk scorer.
        scored_current = score_findings(current_to_persist)
        persisted_new = []
        for current in scored_current:
            if current.id not in original_by_current_id:
                persisted_new.append(current)
            save_findings([current])

        if not outcomes:
            # Inventory-only sessions have no VERIFY control to fail. Other
            # sessions with no eligible control remain inconclusive as before.
            status = "SUCCESS" if inventory_observations and not excluded else "PARTIAL"
        elif failed == len(outcomes):
            status = "FAILED"
        elif failed or partial or excluded or unproven:
            status = "PARTIAL"
        else:
            status = "SUCCESS"

        return {
            "status": status,
            "still_present": still_present,
            "verified": verified,
            "new": persisted_new,
            "inconclusive": inconclusive,
            "excluded": excluded,
            "skipped": inventory_observations,
        }
    finally:
        verify_lock.release()



def _render_verify_summary(outcome: dict) -> None:
    """Display the VERIFY result without changing session lifecycle fields."""
    display(f"[bold]VERIFY: {outcome['status']}[/bold]")
    display(f"Findings toujours présentes: {len(outcome['still_present'])}")
    display(f"Findings VERIFIED: {len(outcome['verified'])}")
    display(f"Nouvelles Findings: {len(outcome['new'])}")
    display(f"Findings non concluantes: {len(outcome['inconclusive'])}")
    display(f"Observations hors VERIFY: {len(outcome.get('skipped', []))}")


# ---------------------------------------------------------------------------
# netlab sentinel
# ---------------------------------------------------------------------------

@sentinel_app.callback(invoke_without_command=True)
def sentinel_main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        commands = "|".join(ctx.command.list_commands(ctx))
        display(Text(
            f"Usage: {ctx.command_path} [{commands}] — --help pour les options",
            style="yellow",
        ))


sentinel_findings_app = typer.Typer(help="Consultation explicite des Findings Sentinel.")
sentinel_app.add_typer(sentinel_findings_app, name="findings")


@sentinel_findings_app.command("list")
def sentinel_findings_list(
    session: str = typer.Option(..., "--session", "-s",
        help="Session Sentinel (session_id des Findings a lister)."),
) -> None:
    """Lister les Findings Sentinel en trois groupes : EMISES / MASQUEES / INDETERMINE.

    Liaison Finding/evenement explicite via finding_id dans events.details.
    Anciens evenements sans finding_id -> INDETERMINE (aucune association supposee).
    """
    from core.database import (
        sentinel_read_findings, sentinel_network_snapshot,
        sentinel_find_network_for_session,
    )
    from core.finding import format_finding_id
    from core.logger import get_console
    from rich.table import Table
    from rich import box as rich_box

    try:
        sentinel_fs = sorted(sentinel_read_findings(session),
                             key=lambda f: f.created_at or "")
    except ValueError as exc:
        display(f"[red]Impossible de lire la session {escape(session)!r} : "
                f"{escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    except Exception as exc:
        display(f"[red]Impossible de lire la session {escape(session)!r} : "
                f"{type(exc).__name__}[/red]")
        raise typer.Exit(code=1) from None

    if not sentinel_fs:
        display(f"[yellow]Aucun Finding Sentinel dans la session {escape(session)}.[/yellow]")
        return

    notif_by_finding: dict = {}
    network_id = sentinel_find_network_for_session(session)
    if network_id:
        try:
            evts = sorted(sentinel_network_snapshot(network_id)["events"],
                          key=lambda ev: ev.get("timestamp") or "")
            for ev in evts:
                details = ev.get("details", {})
                if not isinstance(details, dict):
                    continue
                fid = details.get("finding_id")
                if not fid:
                    continue
                notif = details.get("notification", {})
                state = notif.get("state", "unknown") if isinstance(notif, dict) else "unknown"
                if state in ("confirmed", "masked"):
                    # Chronological iteration: the latest state wins.
                    notif_by_finding[fid] = state
        except Exception:
            pass

    confirmed_fs, masked_fs, unknown_fs = [], [], []
    for f in sentinel_fs:
        s = notif_by_finding.get(f.id)
        if s == "confirmed":
            confirmed_fs.append(f)
        elif s == "masked":
            masked_fs.append(f)
        else:
            unknown_fs.append(f)

    def _render_group(title, findings, style):
        # Narrow terminals: one vertical entry per Finding so the short ID and
        # the complete UUID each stay on their own line (never truncated).
        if get_console().width < 100:
            display(f"[bold {style}]{title}[/bold {style}]")
            for f in findings:
                display(Text(f"  {format_finding_id(f.id)}", style="dim"))
                display(Text(f"  {f.id}", style="dim"))
                display(Text(
                    f"  {f.target_ip or '?'}  "
                    f"{f.module.removeprefix('sentinel.')}  {f.severity.value}"
                ))
            return

        t = Table(title=title, box=rich_box.SIMPLE_HEAD, show_lines=False, border_style=style)
        t.add_column("ID court", style="dim", no_wrap=True)
        t.add_column("UUID complet", style="dim", no_wrap=True, min_width=36)
        t.add_column("Hote")
        t.add_column("Type")
        t.add_column("Severite")
        for f in findings:
            t.add_row(format_finding_id(f.id), f.id, f.target_ip or "?",
                      f.module.removeprefix("sentinel."), f.severity.value)
        display(t)

    if confirmed_fs:
        _render_group("NOTIFICATIONS EMISES", confirmed_fs, "green")
    if masked_fs:
        _render_group("NOTIFICATIONS MASQUEES (quota)", masked_fs, "yellow")
    if unknown_fs:
        _render_group("STATUT INDETERMINE", unknown_fs, "dim")

    display(
        f"[dim]{len(sentinel_fs)} Finding(s) : "
        f"{len(confirmed_fs)} emis, {len(masked_fs)} masques, "
        f"{len(unknown_fs)} indetermines[/dim]"
    )
    if not network_id:
        display("[dim](Network_id non resolu : etats de notification non disponibles)[/dim]")
    display(f"[dim]netlab sentinel findings show <UUID> --session {escape(session)}[/dim]")


@sentinel_findings_app.command("show")
def sentinel_findings_show(
    finding_id: str = typer.Argument(
        ...,
        help="UUID complet du Finding Sentinel ou ID court ``FD-XXXXXXXX`` (8 chiffres hexa). "
             "Les deux formats sont acceptés ; l'UUID complet lève toute ambiguïté.",
    ),
    session: str = typer.Option(..., "--session", "-s", help="Session Sentinel réelle."),
) -> None:
    """Read a Sentinel Finding in its explicit session, never scan Findings."""
    from core.database import sentinel_read_finding
    from sentinel.monitor_view import safe_text
    try:
        finding = sentinel_read_finding(session, finding_id)
    except ValueError as exc:
        display(Text(str(exc), style="red"))
        raise typer.Exit(code=1) from None
    except Exception as exc:
        display(Text(f"Consultation Sentinel impossible ({type(exc).__name__})", style="red"))
        raise typer.Exit(code=1) from None
    for label, value in [
        ("Session Sentinel", finding.session_id), ("UUID", finding.id),
        ("Module", finding.module), ("Cible", finding.target_ip),
        ("Port", finding.target_port), ("Service", finding.target_service),
        ("Sévérité", finding.severity.value), ("Statut", finding.status.value),
        ("Créé", finding.created_at), ("Preuve", finding.evidence.raw),
    ]:
        display(Text(f"{label} : {safe_text(value)}"))


# ---------------------------------------------------------------------------
# netlab sentinel notifications (SENTINEL-NOTIF-01)
# ---------------------------------------------------------------------------

sentinel_notifications_app = typer.Typer(
    help="Consulter les notifications Sentinel masquées par le quota d'affichage."
)
sentinel_app.add_typer(sentinel_notifications_app, name="notifications")

SENTINEL_NOTIF_TYPES = (
    "new_host", "new_port", "mac_change",
    "host_not_observed", "port_not_open", "host_recovered", "scan_degraded",
)


@sentinel_notifications_app.command("list")
def sentinel_notifications_list(
    session: str = typer.Option(..., "--session", "-s",
        help="Session Sentinel valide (résout le réseau associé)."),
    state: str = typer.Option(..., "--state",
        help="État des notifications consultées (valeur admise : masked)."),
    host: Optional[str] = typer.Option(None, "--host",
        help="Filtrer par hôte (adresse IPv4/IPv6)."),
    event_type: Optional[str] = typer.Option(None, "--type",
        help=f"Type d'événement ({', '.join(SENTINEL_NOTIF_TYPES)})."),
    since: Optional[str] = typer.Option(None, "--since",
        help="Borne inférieure inclusive (ISO 8601 avec fuseau, ex. 2026-12-01T00:00:00+01:00)."),
) -> None:
    """Lister les notifications masquées par le quota, avec ou sans Finding.

    Lecture seule : aucune écriture, aucune action réseau, aucune influence
    sur le quota ou la génération des notifications. La table events du
    réseau est la source unique ; finding_id est une annotation.
    """
    import ipaddress
    from core.database import (
        sentinel_session_profile, sentinel_find_network_for_session,
        sentinel_read_notification_events,
    )
    from core.logger import get_console
    from rich.table import Table
    from rich import box as rich_box

    # -- Filter validation, before any database is opened (CA-7).
    if state != "masked":
        display(f"[red]Valeur d'état non prise en charge : {escape(state)} "
                f"(admises : masked)[/red]")
        raise typer.Exit(code=1)
    if host is not None:
        try:
            host = str(ipaddress.ip_address(host))
        except ValueError:
            display(f"[red]Valeur d'hôte invalide : {escape(host)} "
                    f"(adresse IPv4/IPv6 attendue)[/red]")
            raise typer.Exit(code=1)
    if event_type is not None and event_type not in SENTINEL_NOTIF_TYPES:
        display(f"[red]Type d'événement inconnu : {escape(event_type)} "
                f"(admises : {escape(', '.join(SENTINEL_NOTIF_TYPES))})[/red]")
        raise typer.Exit(code=1)
    if since is not None:
        import datetime
        try:
            moment = datetime.datetime.fromisoformat(since)
            if moment.tzinfo is None:
                raise ValueError
        except (TypeError, ValueError):
            display(f"[red]Horodatage --since invalide : {escape(since)} "
                    f"(ISO 8601 avec fuseau exigé, "
                    f"ex. 2026-12-01T00:00:00+01:00)[/red]")
            raise typer.Exit(code=1)

    # -- Session gate then network resolution (read-only, no file creation).
    try:
        sentinel_session_profile(session)
    except ValueError as exc:
        display(f"[red]Session inconnue, indéterminée ou non Sentinel : "
                f"{escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    network_id = sentinel_find_network_for_session(session)
    if not network_id:
        display(f"[red]Aucun réseau Sentinel associé à la session "
                f"{escape(session)}.[/red]")
        raise typer.Exit(code=1)

    try:
        events = sentinel_read_notification_events(
            network_id, state=state, host=host, event_type=event_type, since=since)
    except ValueError as exc:
        display(f"[red]Lecture des notifications impossible : "
                f"{escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None

    if not events:
        try:
            any_masked = bool(sentinel_read_notification_events(
                network_id, state="masked"))
        except ValueError:
            any_masked = bool(events)
        if any_masked:
            display("[yellow]Aucune notification masquée ne correspond aux "
                    "filtres (host, type, since).[/yellow]")
        else:
            display("[yellow]Aucune notification masquée dans l'historique "
                    "de ce réseau.[/yellow]")
        return

    with_finding = [e for e in events if e["finding_id"]]
    without_finding = [e for e in events if not e["finding_id"]]

    def _short(event_id: str) -> str:
        from core.finding import format_finding_id
        return format_finding_id(event_id)

    def _render_group(title: str, rows: list, style: str) -> None:
        if not rows:
            return
        if get_console().width < 100:
            from sentinel.monitor_view import safe_text
            display(f"[bold {style}]{title}[/bold {style}]")
            for e in rows:
                display(Text(f"  {_short(e['event_id'])}", style="dim"))
                display(Text(f"  {e['event_id']}", style="dim"))
                display(Text(safe_text(
                    f"  {e['ip'] or '?'}  {e['type']}  {e['decided_at']}"
                    + (f"  Finding: {e['finding_id']}" if e["finding_id"] else "")
                )))
            return
        t = Table(title=title, box=rich_box.SIMPLE_HEAD, show_lines=False, border_style=style)
        t.add_column("ID court", style="dim", no_wrap=True)
        t.add_column("UUID complet", style="dim", no_wrap=True, min_width=36)
        t.add_column("Horodatage", style="dim", no_wrap=True)
        t.add_column("Hôte")
        t.add_column("Type")
        t.add_column("Décision (masquée le)")
        t.add_column("Finding")
        for e in rows:
            t.add_row(
                _short(e["event_id"]), e["event_id"], escape(e["timestamp"]),
                escape(e["ip"] or "?"), escape(e["type"]),
                escape(e["decided_at"] or "?"),
                escape(e["finding_id"] or "—"),
            )
        display(t)

    _render_group("NOTIFICATIONS MASQUEES — AVEC FINDING", with_finding, "yellow")
    _render_group("NOTIFICATIONS MASQUEES — OBSERVATIONS (sans Finding)",
                  without_finding, "cyan")

    active = [f"session={session}", f"state={state}"]
    if host:
        active.append(f"host={host}")
    if event_type:
        active.append(f"type={event_type}")
    if since:
        active.append(f"since={since}")
    display(
        f"[dim]{len(events)} notification(s) masquée(s) : "
        f"{len(with_finding)} avec Finding, {len(without_finding)} sans Finding "
        f"(filtres actifs : {escape(', '.join(active))})[/dim]"
    )
    if with_finding:
        display(f"[dim]netlab sentinel findings show <UUID> --session {escape(session)}[/dim]")
    if len(events) > 200:
        display(f"[dim]{len(events)} résultats affichés — historique volumineux[/dim]")


# ---------------------------------------------------------------------------
# netlab sentinel whitelist
# ---------------------------------------------------------------------------

sentinel_whitelist_app = typer.Typer(
    help="Administrer la whitelist Sentinel (fichier YAML local)."
)
sentinel_app.add_typer(sentinel_whitelist_app, name="whitelist")


def _sentinel_whitelist_module():
    from sentinel import whitelist as whitelist_module
    return whitelist_module


def _sentinel_whitelist_fail(message: str, exc: Optional[BaseException] = None):
    if exc is not None:
        exc_str = str(exc).strip()
        redundant_prefixes = (
            "Lecture de la whitelist impossible :",
            "Lecture de la whitelist impossible",
            "Lecture impossible :",
            "Lecture impossible",
            "Écriture de la whitelist impossible :",
            "Écriture de la whitelist impossible",
        )
        changed = True
        while changed:
            changed = False
            for prefix in redundant_prefixes:
                if exc_str.startswith(prefix):
                    exc_str = exc_str[len(prefix):].strip()
                    changed = True
        detail = f"{message} : {exc_str}" if exc_str else message
    else:
        detail = message
    display(Text(detail, style="red"))
    raise typer.Exit(code=1)


def _sentinel_whitelist_apply(action, *args, **kwargs) -> bool:
    module = _sentinel_whitelist_module()
    try:
        return action(*args, **kwargs)
    except module.WhitelistError as exc:
        _sentinel_whitelist_fail("Lecture de la whitelist impossible", exc)
    except OSError as exc:
        _sentinel_whitelist_fail("Écriture de la whitelist impossible", exc)
    except ValueError as exc:
        _sentinel_whitelist_fail("Entrée invalide", exc)


def _sentinel_whitelist_ip(value: str) -> str:
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        _sentinel_whitelist_fail(f"Adresse IP invalide : {value}")


def _sentinel_whitelist_mac(value: str) -> str:
    module = _sentinel_whitelist_module()
    normalized = module._normalize_mac(value)
    if not normalized:
        _sentinel_whitelist_fail(f"Adresse MAC invalide : {value}")
    return normalized


def _sentinel_whitelist_port(value: int) -> int:
    if not 1 <= value <= 65535:
        _sentinel_whitelist_fail(f"Port invalide (1-65535) : {value}")
    return value


@sentinel_whitelist_app.command("list")
def sentinel_whitelist_list() -> None:
    """Afficher les trois catégories autorisées et le quota configuré."""
    module = _sentinel_whitelist_module()
    try:
        path = module.whitelist_path()
        wl = module.load_whitelist(path, strict=True)
    except (module.WhitelistError, OSError) as exc:
        _sentinel_whitelist_fail("Lecture de la whitelist impossible", exc)

    table = Table(title="Whitelist Sentinel", box=box.ROUNDED)
    table.add_column("Catégorie", style="bold")
    table.add_column("Entrées")
    table.add_row(
        "Hôtes autorisés",
        "\n".join(escape(host) for host in wl.allowed_new_hosts) or "—",
    )
    table.add_row(
        "MAC autorisées",
        "\n".join(escape(mac) for mac in wl.allowed_new_macs) or "—",
    )
    port_lines = []
    for entry in wl.allowed_port_changes:
        host = escape(str(entry.get("host", "?")))
        ports = ", ".join(str(port) for port in entry.get("ports", [])) or "—"
        port_lines.append(f"{host} : {ports}")
    table.add_row("Ports autorisés", "\n".join(port_lines) or "—")
    display(table)
    display(
        f"Quota configuré : {wl.sentinel_max_alerts_per_hour} notifications/heure "
        "(lecture seule)"
    )
    display(Text(f"Fichier : {path}", style="dim"))


@sentinel_whitelist_app.command("add-host")
def sentinel_whitelist_add_host(
    ip: str = typer.Argument(..., help="Adresse IP de l'hôte à autoriser."),
) -> None:
    """Autoriser un nouvel hôte."""
    module = _sentinel_whitelist_module()
    canonical = _sentinel_whitelist_ip(ip)
    changed = _sentinel_whitelist_apply(
        module.allow_host, canonical, module.whitelist_path(), strict=True
    )
    if changed:
        display(Text(f"Hôte autorisé : {canonical}", style="green"))
    else:
        display(Text(f"Hôte déjà autorisé : {canonical} (aucun changement)", style="yellow"))


@sentinel_whitelist_app.command("remove-host")
def sentinel_whitelist_remove_host(
    ip: str = typer.Argument(..., help="Adresse IP de l'hôte à retirer."),
) -> None:
    """Retirer un hôte autorisé."""
    module = _sentinel_whitelist_module()
    canonical = _sentinel_whitelist_ip(ip)
    changed = _sentinel_whitelist_apply(
        module.unallow_host, canonical, module.whitelist_path(), strict=True
    )
    if not changed:
        _sentinel_whitelist_fail(f"Hôte absent de la whitelist : {canonical}")
    display(Text(f"Hôte retiré : {canonical}", style="green"))


@sentinel_whitelist_app.command("add-mac")
def sentinel_whitelist_add_mac(
    mac: str = typer.Argument(..., help="Adresse MAC à autoriser."),
) -> None:
    """Autoriser une adresse MAC."""
    module = _sentinel_whitelist_module()
    normalized = _sentinel_whitelist_mac(mac)
    changed = _sentinel_whitelist_apply(
        module.add_mac, normalized, module.whitelist_path(), strict=True
    )
    if changed:
        display(Text(f"MAC autorisée : {normalized}", style="green"))
    else:
        display(Text(f"MAC déjà autorisée : {normalized} (aucun changement)", style="yellow"))


@sentinel_whitelist_app.command("remove-mac")
def sentinel_whitelist_remove_mac(
    mac: str = typer.Argument(..., help="Adresse MAC à retirer."),
) -> None:
    """Retirer une adresse MAC autorisée."""
    module = _sentinel_whitelist_module()
    normalized = _sentinel_whitelist_mac(mac)
    changed = _sentinel_whitelist_apply(
        module.remove_mac, normalized, module.whitelist_path(), strict=True
    )
    if not changed:
        _sentinel_whitelist_fail(f"MAC absente de la whitelist : {normalized}")
    display(Text(f"MAC retirée : {normalized}", style="green"))


@sentinel_whitelist_app.command("add-port")
def sentinel_whitelist_add_port(
    host: str = typer.Argument(..., help="Adresse IP de l'hôte."),
    port: int = typer.Argument(..., help="Port TCP à autoriser (1-65535)."),
) -> None:
    """Autoriser un port sur un hôte."""
    module = _sentinel_whitelist_module()
    canonical = _sentinel_whitelist_ip(host)
    number = _sentinel_whitelist_port(port)
    changed = _sentinel_whitelist_apply(
        module.allow_port, canonical, number, module.whitelist_path(), strict=True
    )
    if changed:
        display(Text(f"Port autorisé : {canonical}:{number}", style="green"))
    else:
        display(Text(f"Port déjà autorisé : {canonical}:{number} (aucun changement)",
                     style="yellow"))


@sentinel_whitelist_app.command("remove-port")
def sentinel_whitelist_remove_port(
    host: str = typer.Argument(..., help="Adresse IP de l'hôte."),
    port: int = typer.Argument(..., help="Port TCP à retirer (1-65535)."),
) -> None:
    """Retirer un port autorisé sur un hôte."""
    module = _sentinel_whitelist_module()
    canonical = _sentinel_whitelist_ip(host)
    number = _sentinel_whitelist_port(port)
    changed = _sentinel_whitelist_apply(
        module.unallow_port, canonical, number, module.whitelist_path(), strict=True
    )
    if not changed:
        _sentinel_whitelist_fail(f"Port absent de la whitelist : {canonical}:{number}")
    display(Text(f"Port retiré : {canonical}:{number}", style="green"))


@sentinel_app.command("start", cls=SentinelHelpCommand, epilog=START_EXAMPLES)
def sentinel_start(
    target: str = typer.Option(
        ..., "--target", "-t",
        help="CIDR obligatoire du réseau autorisé à surveiller ; ce n’est pas le NETWORK_ID.",
    ),
    session: Optional[str] = typer.Option(
        None, "--session", "-s",
        help="SESSION_ID de surveillance ; généré si omis, distinct du NETWORK_ID.",
    ),
    relearn: bool = typer.Option(
        False, "--relearn", help="Forcer le réapprentissage de la baseline."
    ),
) -> None:
    """Apprendre la baseline si nécessaire, puis surveiller dans le processus courant.

    Garder ce terminal ouvert. Dans un second terminal, utiliser status ou stop
    avec --network et le Network ID affiché au démarrage, pas le CIDR.
    """
    from sentinel.sentinel_manager import start, LifecycleError
    from core import storage_paths
    try:
        storage_paths.require_persistent_operation("démarrage Sentinel")
    except storage_paths.RootOperationRefused as exc:
        display(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from None
    try:
        start(target_network=target, session_id=session, force_relearn=relearn)
    except KeyboardInterrupt:
        display("[yellow]Sentinel start: démarrage interrompu, aucun succès confirmé.[/yellow]")
        raise typer.Exit(code=130) from None
    except LifecycleError as exc:
        display(f"[red]Sentinel start: {exc}[/red]")
        raise typer.Exit(code=1) from None
    except Exception as exc:
        # Finalization belongs to the manager; never render arbitrary exception
        # messages/traceback locals at the CLI boundary (may contain secrets).
        display(f"[red]Sentinel start: échec inattendu ({type(exc).__name__}). Surveillance interrompue.[/red]")
        raise typer.Exit(code=1) from None


@sentinel_app.command("status", cls=SentinelHelpCommand, epilog=STATUS_EXAMPLES)
def sentinel_status(
    network: Optional[str] = typer.Option(
        None, "--network", "-n", help="NETWORK_ID Sentinel affiché au démarrage ; pas le CIDR ni le SESSION_ID."
    ),
) -> None:
    """Consulter l’état depuis un second terminal, sans démarrer de surveillance.

    Sans --network, un seul réseau Sentinel doit être connu. Sinon préciser
    le Network ID affiché au démarrage (pas le CIDR ni la session).
    """
    from sentinel.sentinel_manager import display_status
    from core import storage_paths
    try:
        display_status(network)
    except storage_paths.RootOperationRefused as exc:
        display(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from None
    except ValueError as exc:
        display(f"[yellow]Sentinel status unavailable: {exc}[/yellow]")


@sentinel_app.command("stop", cls=SentinelHelpCommand, epilog=STOP_EXAMPLES)
def sentinel_stop(
    session: Optional[str] = typer.Option(None, "--session", "-s", help="Compatibilité : session propriétaire ou identifiant réseau, résolution non ambiguë requise."),
    network: Optional[str] = typer.Option(None, "--network", "-n", help="NETWORK_ID Sentinel affiché au démarrage ; pas le CIDR ni le SESSION_ID."),
    timeout: float = typer.Option(30.0, "--timeout", min=0.01, help="Attente de confirmation en secondes : défaut 30, minimum 0.01. N’annule pas les contrôles déjà engagés."),
) -> None:
    """Demander l’arrêt depuis un second terminal et attendre sa confirmation.

    Fournir exactement un sélecteur : --network OU --session, jamais les deux.
    Préférer --network avec le Network ID affiché au démarrage, pas le CIDR.
    Confirme la finalisation, la libération du verrou et la fin du processus.
    """
    from sentinel.sentinel_manager import stop, LifecycleError
    from core import storage_paths
    if (session is None) == (network is None):
        raise typer.BadParameter("Specify exactly one of --network or --session")
    try:
        if session is not None and timeout == 30.0:
            stop(session)  # Preserve the legacy call shape as well as CLI syntax.
        else:
            stop(session, network_id=network, timeout=timeout)
    except (LifecycleError, ValueError) as exc:
        display(f"[red]Sentinel stop: {exc}[/red]")
        raise typer.Exit(code=1) from None
    except Exception as exc:
        display(f"[red]Sentinel stop: vérification impossible ({type(exc).__name__}), arrêt non confirmé.[/red]")
        raise typer.Exit(code=1) from None


@sentinel_app.command("report")
def sentinel_report(
    network: str = typer.Option(..., "--network", "-n", help="Known Sentinel network ID."),
    output_format: str = typer.Option("html", "--output-format", "-o", help="Output format (html only); unique file in current directory."),
) -> None:
    """Export a local read-only network snapshot; never starts monitoring."""
    if output_format.lower() != "html":
        raise typer.BadParameter("Sentinel report supports html only", param_hint="--output-format")
    from reports.sentinel_report import generate_sentinel_report
    try:
        path = generate_sentinel_report(network)
    except ValueError as exc:
        display(f"[red]Sentinel report: {exc}[/red]")
        raise typer.Exit(code=1) from None
    except Exception as exc:
        display(f"[red]Sentinel report impossible ({type(exc).__name__}).[/red]")
        raise typer.Exit(code=1) from None
    from rich.text import Text
    display(Text(f"Rapport Sentinel : {path}"))


# ---------------------------------------------------------------------------
# netlab report
# ---------------------------------------------------------------------------

_VALID_FORMATS = ("html", "json")


@report_app.callback(invoke_without_command=True)
def report_main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        display("[yellow]Usage: netlab report generate --session <id> --format <html|json>[/yellow]")


@report_app.command("generate")
def report_generate(
    session: str           = typer.Option(..., "--session", "-s", help="Session ID."),
    format:  str           = typer.Option("json", "--format", "-f", help="Output format: html, json."),
    output:  Optional[str] = typer.Option(None, "--output", "-o", help="Output file path."),
) -> None:
    """Generate a report for a session (HTML or JSON)."""
    if format.lower() == "pdf":
        display("[red]PDF is not supported in V1.[/red] Use --format html and print from browser.")
        raise typer.Exit(code=1)
    if format.lower() not in _VALID_FORMATS:
        display(f"[red]Invalid format:[/red] '{format}'. Choose from: {', '.join(_VALID_FORMATS)}")
        raise typer.Exit(code=1)

    if output is None:
        from pathlib import Path
        from core import storage_paths
        try:
            out_dir = storage_paths.ensure_directory(
                storage_paths.reports_dir(), "rapport"
            )
        except (storage_paths.RootOperationRefused, storage_paths.StoragePathError,
                storage_paths.StoragePermissionError) as exc:
            display(f"[red]Génération du rapport refusée : {exc}[/red]")
            raise typer.Exit(code=1) from None
        output = str(out_dir / f"{session}.{format.lower()}")

    from reports.generator import generate_report
    ok = generate_report(session_id=session, format=format, output_path=output)
    if ok:
        display(f"[green]Report saved:[/green] {output}")
    else:
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# netlab cleanup
# ---------------------------------------------------------------------------

@cleanup_app.callback(invoke_without_command=True)
def cleanup_main(
    ctx:        typer.Context,
    session:    Optional[str] = typer.Option(None, "--session", "-s"),
    sessions:   bool          = typer.Option(False, "--sessions"),
    older_than: Optional[str] = typer.Option(None, "--older-than"),
) -> None:
    """Clean up lab artifacts."""
    if ctx.invoked_subcommand is not None:
        return
    if session:
        from cleanup.restore import RestoreStatus, restore_session
        try:
            status = restore_session(session)
        except ValueError as exc:
            display(f"[red]{exc}[/red]")
            raise typer.Exit(code=1)
        if status == RestoreStatus.PARTIAL:
            raise typer.Exit(code=1)
        return
    if sessions and older_than:
        confirmed = typer.confirm(f"Remove all sessions older than {older_than}?", default=False)
        if not confirmed:
            display("[yellow]Cleanup cancelled.[/yellow]")
            raise typer.Exit(code=0)
        display("[yellow]Cleanup not yet implemented (tickets #018–#019).[/yellow]")
        return
    display("[yellow]Usage: netlab cleanup --session <id>  OR  --sessions --older-than <duration>[/yellow]")


# ---------------------------------------------------------------------------
# netlab config
# ---------------------------------------------------------------------------

@config_app.callback(invoke_without_command=True)
def config_main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        display("[yellow]Usage: netlab config [set|show][/yellow]")


@config_app.command("set")
def config_set(
    key:   str = typer.Argument(..., help="Config key (e.g. lab.scope)."),
    value: str = typer.Argument(..., help="Config value."),
) -> None:
    """Set a configuration value."""
    from core import storage_paths

    try:
        _write_config(key, value)
    except (storage_paths.RootOperationRefused,
            storage_paths.StoragePermissionError,
            storage_paths.StoragePathError) as exc:
        display(f"[red]Configuration refusée :[/red] {exc}")
        raise typer.Exit(code=1) from None
    display(f"[green]Config updated:[/green] {key} = {value}")


@config_app.command("show")
def config_show() -> None:
    """Display current NetLab configuration."""
    config = _read_config()
    if not config:
        display("[yellow]No configuration found.[/yellow]")
        return
    table = Table(title="NetLab Configuration", box=box.ROUNDED)
    table.add_column("Key", style="bold")
    table.add_column("Value")
    for key, value in config.items():
        table.add_row(str(key), str(value))
    display(table)


# ---------------------------------------------------------------------------
# netlab tools
# ---------------------------------------------------------------------------

@tools_app.command("show")
def tools_show() -> None:
    """Display the configured and effective location of managed tools."""
    resolution = inspect_enum4linux_ng()
    display(Text("Managed External Tools"))
    display(Text(""))
    display(Text(ENUM4LINUX_NG_TOOL_NAME))
    display(Text(f"  Configured Path : {resolution.configured_path or '—'}"))
    display(Text(f"  Effective Path  : {resolution.effective_path or '—'}"))
    if resolution.interpreter:
        display(Text(f"  Interpreter     : {resolution.interpreter}"))
    display(Text(f"  Source          : {resolution.source_label}"))
    display(Text(f"  Status          : {resolution.status_label}"))
    if resolution.detail:
        display(Text(f"  Detail          : {resolution.detail}"))


@tools_app.command("set-path")
def tools_set_path(
    tool: str = typer.Argument(..., help="Managed tool name (enum4linux-ng)."),
    path: str = typer.Argument(..., help="Path to the existing tool installation."),
) -> None:
    """Validate and persist the user path of a managed external tool."""
    if tool != ENUM4LINUX_NG_TOOL_NAME:
        display(Text(
            f"Unknown managed tool: {tool}. Supported: {ENUM4LINUX_NG_TOOL_NAME}",
            style="red",
        ))
        raise typer.Exit(code=1)
    resolution = validate_enum4linux_ng_user_path(path)
    if not resolution.available or resolution.effective_path is None:
        display(Text(f"Cannot configure {tool}: {resolution.status_label}", style="red"))
        if resolution.effective_path:
            display(Text(f"  Checked Path : {resolution.effective_path}"))
        if resolution.detail:
            display(Text(f"  Detail : {resolution.detail}"))
        display(Text("Configuration not modified.", style="yellow"))
        raise typer.Exit(code=1)
    try:
        save_enum4linux_ng_user_path(resolution.effective_path)
    except Exception as exc:
        display(Text(f"Could not save configuration: {exc}", style="red"))
        raise typer.Exit(code=1) from None
    display(Text(f"Path saved for {tool}"))
    display(Text(f"  Configured Path : {resolution.effective_path}"))
    if resolution.interpreter:
        display(Text(f"  Interpreter     : {resolution.interpreter}"))
    display(Text("  Source          : USER CONFIGURATION"))
    display(Text("  Status          : AVAILABLE"))


# ---------------------------------------------------------------------------
# netlab update
# ---------------------------------------------------------------------------

_UPDATE_STATUS_COLORS = {
    "UP TO DATE": "green",
    "UPDATE AVAILABLE": "yellow",
    "LOCAL AHEAD": "cyan",
    "DIVERGED": "red",
    "NO UPSTREAM": "yellow",
    "NETWORK ERROR": "red",
    "UNKNOWN": "yellow",
}


def _update_status_markup(status: str) -> str:
    color = _UPDATE_STATUS_COLORS.get(status, "white")
    return f"[{color}]{escape(status)}[/{color}]"


def _render_update_check(result: object) -> None:
    """Render one non-destructive repository update check."""
    status = result.status.value
    display(f"[bold]{_update_status_markup(status)}[/bold]")
    display("")
    display(f"[bold]Repository    :[/bold] {escape(result.repository)}")
    display(f"[bold]Local branch  :[/bold] {escape(result.local_branch or '(detached HEAD)')}")
    display(f"[bold]Remote        :[/bold] {escape(result.remote or '—')}")
    display(f"[bold]Remote branch :[/bold] {escape(result.remote_branch or '—')}")
    display(f"[bold]Tracking ref  :[/bold] {escape(result.tracking_ref or '—')}")
    display(f"[bold]Local commit  :[/bold] {escape(result.local_sha or '—')}")
    display(f"[bold]Remote commit :[/bold] {escape(result.remote_sha or '—')}")
    display(f"[bold]Status        :[/bold] {_update_status_markup(status)}")
    display(f"[bold]Action        :[/bold] {escape(result.action)}")
    if result.message:
        display("")
        display(escape(result.message))


def _render_update_fetch(result: object) -> None:
    """Render one explicit fetch result."""
    heading = "FETCH OK" if result.ok else "FETCH REFUSED"
    color = "green" if result.ok else "red"
    display(f"[bold {color}]{heading}[/bold {color}]")
    display("")
    display(f"[bold]Repository    :[/bold] {escape(result.repository)}")
    display(f"[bold]Local branch  :[/bold] {escape(result.local_branch or '(detached HEAD)')}")
    display(f"[bold]Remote        :[/bold] {escape(result.remote or '—')}")
    display(f"[bold]Remote branch :[/bold] {escape(result.remote_branch or '—')}")
    display(f"[bold]Tracking ref  :[/bold] {escape(result.tracking_ref or '—')}")
    display(f"[bold]Local commit  :[/bold] {escape(result.local_sha or '—')}")
    display(f"[bold]Fetched commit:[/bold] {escape(result.fetched_sha or '—')}")
    display(f"[bold]Status        :[/bold] {_update_status_markup(result.status.value)}")
    if result.message:
        display("")
        display(escape(result.message))


def _render_update_apply(result: object) -> None:
    """Render one explicit fast-forward application result."""
    if result.applied:
        display("[bold green]UPDATE APPLIED[/bold green]")
        display("")
    elif result.already_up_to_date:
        display("[bold green]UP TO DATE[/bold green]")
        display("")
    else:
        display(f"[bold red]{escape(result.reason)}[/bold red]")
        display("")

    if result.applied or result.already_up_to_date:
        display(f"[bold]Repository    :[/bold] {escape(result.repository)}")
        display(f"[bold]Local branch  :[/bold] {escape(result.local_branch or '(detached HEAD)')}")
        display(f"[bold]Remote        :[/bold] {escape(result.remote or '—')}")
        display(f"[bold]Remote branch :[/bold] {escape(result.remote_branch or '—')}")
        display(f"[bold]Tracking ref  :[/bold] {escape(result.tracking_ref or '—')}")
        display(f"[bold]Previous commit:[/bold] {escape(result.old_sha or '—')}")
        display(f"[bold]New commit     :[/bold] {escape(result.new_sha or '—')}")
        display(f"[bold]Status          :[/bold] {_update_status_markup(result.status.value)}")
        display("")
        display(escape(result.reason))
        return

    display(f"[bold]Repository    :[/bold] {escape(result.repository)}")
    display(f"[bold]Local branch  :[/bold] {escape(result.local_branch or '(detached HEAD)')}")
    display(f"[bold]Remote        :[/bold] {escape(result.remote or '—')}")
    display(f"[bold]Remote branch :[/bold] {escape(result.remote_branch or '—')}")
    display(f"[bold]Tracking ref  :[/bold] {escape(result.tracking_ref or '—')}")
    display(f"[bold]Local commit  :[/bold] {escape(result.old_sha or '—')}")
    display(f"[bold]Status        :[/bold] {_update_status_markup(result.status.value)}")
    if result.blocked_files:
        display("")
        display("[bold]Fichiers concernés :[/bold]")
        for path in result.blocked_files:
            display(f"  {escape(path)}")
    display("")
    display("Aucune modification du dépôt ni du workspace n'a été effectuée.")


@update_app.callback(invoke_without_command=True)
def update_main(ctx: typer.Context) -> None:
    """Check, fetch or fast-forward the current Git repository."""
    if ctx.invoked_subcommand is None:
        display(
            "[yellow]Usage: netlab update [check|fetch|apply|schedule][/yellow]"
        )


@update_app.command("check")
def update_check(
    remote: Optional[str] = typer.Option(
        None, "--remote", help="Remote Git à utiliser si la branche locale n'a pas d'upstream."
    ),
    branch: Optional[str] = typer.Option(
        None, "--branch", help="Branche distante à vérifier (avec --remote)."
    ),
    scheduled: bool = typer.Option(
        False,
        "--scheduled",
        hidden=True,
        help="Exécution par le timer : enregistre le résultat sous ~/.netlab/update_check/.",
    ),
    retry_probe: bool = typer.Option(
        False,
        "--retry-probe",
        hidden=True,
        help="Sondage interne de rattrapage réseau (timer actif uniquement si RETRY_PENDING).",
    ),
) -> None:
    """Vérifier la branche distante suivie sans fetch ni modification locale."""
    if retry_probe:
        from core.update_recovery import run_retry_probe

        try:
            outcome = run_retry_probe()
        except Exception as exc:
            display(f"[red]RETRY PROBE FAILED — {escape(str(exc))}[/red]")
            raise typer.Exit(code=1) from None
        display("[bold]Rattrapage réseau[/bold]")
        display(
            "[bold]Résultat      :[/bold] "
            + escape(str(outcome.get("outcome") or "unknown"))
        )
        display(
            "[bold]État          :[/bold] "
            + escape(str(outcome.get("retry_state") or "—"))
        )
        if outcome.get("retry_result"):
            display(
                "[bold]Résultat Git  :[/bold] "
                + escape(str(outcome.get("retry_result")))
            )
        if outcome.get("error"):
            display(
                "[bold]Détail        :[/bold] "
                + escape(str(outcome.get("error")))
            )
        if outcome.get("outcome") == "error":
            raise typer.Exit(code=1)
        return
    if scheduled:
        _perform_scheduled_update_check(remote, branch)
        return
    _perform_update_check(remote, branch, scheduled=False)


def _perform_update_check(
    remote: Optional[str],
    branch: Optional[str],
    *,
    scheduled: bool,
) -> None:
    from core.repository_updater import (
        RepositoryUpdateError,
        UpdateStatus,
        check_repository,
    )

    try:
        result = check_repository(remote=remote, branch=branch)
    except RepositoryUpdateError as exc:
        if scheduled:
            try:
                from core.update_schedule import record_scheduled_error

                record_scheduled_error(str(exc))
            except Exception:
                display(
                    "[yellow]AVERTISSEMENT — résultat planifié non enregistré.[/yellow]"
                )
        display(f"[red]UPDATE CHECK FAILED — {escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    if scheduled:
        try:
            from core.update_schedule import record_scheduled_check

            record_scheduled_check(result)
        except Exception:
            display(
                "[yellow]AVERTISSEMENT — résultat planifié non enregistré.[/yellow]"
            )
        try:
            from core.update_recovery import handle_scheduled_result

            handle_scheduled_result(result)
        except Exception:
            display(
                "[yellow]AVERTISSEMENT — état de rattrapage réseau non enregistré.[/yellow]"
            )
    _render_update_check(result)
    if result.status in (
        UpdateStatus.UP_TO_DATE,
        UpdateStatus.UPDATE_AVAILABLE,
        UpdateStatus.LOCAL_AHEAD,
        UpdateStatus.DIVERGED,
    ):
        return
    raise typer.Exit(code=1)


def _perform_scheduled_update_check(
    remote: Optional[str],
    branch: Optional[str],
) -> None:
    """Run the scheduled check only when the week has no valid completion."""
    from core.update_recovery import UpdateRecoveryError, retry_lock
    from core.update_schedule import (
        WEEKLY_SKIP_ALREADY_COMPLETED,
        UpdateScheduleError,
        record_weekly_skip,
        week_has_valid_completion,
    )

    try:
        with retry_lock() as acquired:
            if not acquired:
                display(
                    "[yellow]VÉRIFICATION PLANIFIÉE IGNORÉE — une autre "
                    "vérification est déjà en cours (aucun appel réseau).[/yellow]"
                )
                return
            if week_has_valid_completion():
                try:
                    record_weekly_skip(WEEKLY_SKIP_ALREADY_COMPLETED)
                except Exception:
                    pass
                display(
                    "[yellow]VÉRIFICATION PLANIFIÉE IGNORÉE — cette semaine "
                    "dispose déjà d'une complétion valide (aucun appel réseau).[/yellow]"
                )
                return
            _perform_update_check(remote, branch, scheduled=True)
    except (UpdateRecoveryError, UpdateScheduleError) as exc:
        try:
            from core.update_schedule import record_scheduled_error

            record_scheduled_error(str(exc))
        except Exception:
            pass
        display(f"[red]UPDATE CHECK FAILED — {escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None


@update_app.command("fetch")
def update_fetch(
    remote: Optional[str] = typer.Option(
        None, "--remote", help="Remote Git à utiliser si la branche locale n'a pas d'upstream."
    ),
    branch: Optional[str] = typer.Option(
        None, "--branch", help="Branche distante à récupérer (avec --remote)."
    ),
) -> None:
    """Récupérer explicitement la branche distante sans modifier le HEAD local."""
    from core.repository_updater import (
        RepositoryUpdateError,
        fetch_repository,
    )

    try:
        result = fetch_repository(remote=remote, branch=branch)
    except RepositoryUpdateError as exc:
        display(f"[red]FETCH FAILED — {escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    _render_update_fetch(result)
    if not result.ok:
        raise typer.Exit(code=1)


@update_app.command("apply")
def update_apply(
    remote: Optional[str] = typer.Option(
        None, "--remote", help="Remote Git à utiliser si la branche locale n'a pas d'upstream."
    ),
    branch: Optional[str] = typer.Option(
        None, "--branch", help="Branche distante à appliquer (avec --remote)."
    ),
) -> None:
    """Appliquer une mise à jour Git strictement fast-forward après vérifications."""
    from core.repository_updater import (
        RepositoryUpdateError,
        apply_repository,
    )

    try:
        result = apply_repository(remote=remote, branch=branch)
    except RepositoryUpdateError as exc:
        display(f"[red]APPLY FAILED — {escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    _render_update_apply(result)
    if not (result.applied or result.already_up_to_date):
        raise typer.Exit(code=1)


def _format_state_date(record: object) -> str:
    """Format one recorded check record for the schedule status."""
    if not isinstance(record, dict):
        return "—"
    checked_at = escape(str(record.get("checked_at") or "—"))
    status = escape(str(record.get("status") or "UNKNOWN"))
    return f"{checked_at} — {status}"


def _render_retry_state(retry_state: object) -> None:
    """Render the network-recovery retry state, when one exists."""
    if not isinstance(retry_state, dict) or not retry_state.get("state"):
        return
    display("")
    display(
        "[bold]Rattrapage réseau     :[/bold] "
        + escape(str(retry_state.get("state") or "—"))
        + " (échéance "
        + escape(str(retry_state.get("occurrence_id") or "—"))
        + ")"
    )
    if retry_state.get("initial_check_at") or retry_state.get("initial_check_result"):
        display(
            "  Contrôle initial     : "
            + escape(str(retry_state.get("initial_check_at") or "—"))
            + " — "
            + escape(str(retry_state.get("initial_check_result") or "—"))
        )
    grouped = retry_state.get("grouped_occurrences")
    if isinstance(grouped, list) and len(grouped) > 1:
        display(
            "  Échéances groupées   : "
            + escape(", ".join(str(item) for item in grouped))
        )
    if retry_state.get("network_detected_at"):
        display(
            "  Réseau détecté       : "
            + escape(str(retry_state.get("network_detected_at")))
        )
    if retry_state.get("retry_attempt_at"):
        display(
            "  Tentative unique     : "
            + escape(str(retry_state.get("retry_attempt_at")))
        )
    if retry_state.get("retry_result"):
        display(
            "  Résultat tentative   : "
            + escape(str(retry_state.get("retry_result")))
        )


def _render_schedule_status(
    status: object, retry_state: object = None
) -> None:
    """Render the weekly verification timer state and last recorded result."""
    display("[bold]Vérification hebdomadaire du dépôt Git[/bold]")
    display("")
    display(
        "[bold]Systemd utilisateur :[/bold] "
        + ("disponible" if status.systemd_available else "indisponible")
    )
    display(
        "[bold]Unités installées    :[/bold] "
        + ("oui" if status.units_installed else "non")
        + " (sentinelx-update-check.service / sentinelx-update-check.timer)"
    )
    display(
        "[bold]Timer activé         :[/bold] " + ("oui" if status.enabled else "non")
    )
    display(
        "[bold]Timer actif          :[/bold] " + ("oui" if status.active else "non")
    )
    display(f"[bold]Fréquence            :[/bold] {escape(status.frequency)}")
    display(
        "[bold]Calendrier          :[/bold] "
        + escape(status.calendar or "—")
        + f"  (Persistent={'true' if status.persistent else 'false'})"
    )
    if getattr(status, "fallback_calendar", None):
        display(
            "[bold]Secours conditionnel :[/bold] "
            + escape(status.fallback_calendar)
            + "  (ignoré si la semaine a déjà une complétion valide)"
        )
    display(
        "[bold]Prochain lancement   :[/bold] "
        + escape(status.next_elapse or "—")
    )
    display(
        "[bold]Dernier déclenchement:[/bold] "
        + escape(status.last_trigger or "—")
    )
    display(f"[bold]Dépôt contrôlé       :[/bold] {escape(status.repository or '—')}")
    display(
        "[bold]Branche distante     :[/bold] "
        + escape(
            f"{status.remote or 'upstream configuré'} / {status.branch or 'upstream configuré'}"
        )
    )
    if status.service_command:
        display(
            "[bold]Commande exécutée    :[/bold] "
            + escape(status.service_command)
        )
    display("")
    display(
        "[bold]Dernière tentative   :[/bold] "
        + _format_state_date(status.last_attempt)
    )
    display(
        "[bold]Dernier succès       :[/bold] "
        + _format_state_date(status.last_success)
    )
    if status.last_failure:
        display(
            "[bold]Dernier échec        :[/bold] "
            + _format_state_date(status.last_failure)
        )
    weekly = getattr(status, "weekly_state", None)
    if isinstance(weekly, dict) and weekly.get("occurrence_id"):
        display("")
        display(
            "[bold]Semaine en cours      :[/bold] "
            + escape(str(weekly.get("occurrence_id")))
            + " — "
            + ("complétée" if weekly.get("completed") else "non complétée")
        )
        if weekly.get("completed"):
            display(
                "  Complétion valide    : "
                + escape(str(weekly.get("completed_at") or "—"))
                + " — "
                + escape(str(weekly.get("completed_result") or "—"))
                + " ("
                + escape(str(weekly.get("completed_by") or "scheduled"))
                + ")"
            )
        if weekly.get("skipped_at"):
            display(
                "  Secours ignoré       : "
                + escape(str(weekly.get("skipped_at")))
                + " — "
                + escape(str(weekly.get("skip_reason") or "—"))
            )
    last_attempt = status.last_attempt
    if (
        isinstance(last_attempt, dict)
        and not last_attempt.get("success")
        and status.last_success
    ):
        display("")
        display(
            "La dernière tentative a échoué. Consultez la date du dernier "
            "succès : un ancien résultat n'est pas une vérification fraîche."
        )
    _render_retry_state(retry_state)
    display("")
    display(
        "[dim]Vérification en lecture seule (git ls-remote) ; aucun fetch, "
        "aucun apply, aucun merge et aucun rebase automatique.[/dim]"
    )


@schedule_app.callback(invoke_without_command=True)
def update_schedule_main(ctx: typer.Context) -> None:
    """Manage the weekly read-only repository update check."""
    if ctx.invoked_subcommand is None:
        display(
            "[yellow]Usage: netlab update schedule [enable|disable|status][/yellow]"
        )


@schedule_app.command("enable")
def update_schedule_enable(
    repository: Optional[str] = typer.Option(
        None, "--repository", "--repo", help="Dépôt Git à contrôler (défaut : dépôt courant)."
    ),
    remote: Optional[str] = typer.Option(
        None, "--remote", help="Remote Git explicite (avec --branch)."
    ),
    branch: Optional[str] = typer.Option(
        None, "--branch", help="Branche distante explicite (avec --remote)."
    ),
) -> None:
    """Activer la vérification hebdomadaire (timer systemd utilisateur)."""
    from pathlib import Path

    from core.update_schedule import UpdateScheduleError, enable_schedule

    try:
        status = enable_schedule(
            repo_path=Path(repository) if repository else None,
            remote=remote,
            branch=branch,
        )
    except UpdateScheduleError as exc:
        display(f"[red]SCHEDULE ENABLE FAILED — {escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    _render_schedule_status(status)
    if not (status.enabled and status.active):
        display("[red]Le timer n'est pas actif après activation.[/red]")
        raise typer.Exit(code=1)


@schedule_app.command("disable")
def update_schedule_disable() -> None:
    """Désactiver la vérification planifiée sans supprimer l'historique."""
    from core.update_schedule import UpdateScheduleError, disable_schedule

    try:
        status = disable_schedule()
    except UpdateScheduleError as exc:
        display(f"[red]SCHEDULE DISABLE FAILED — {escape(str(exc))}[/red]")
        raise typer.Exit(code=1) from None
    _render_schedule_status(status)
    if status.enabled or status.units_installed:
        display("[red]Le timer ou ses unités sont encore présents.[/red]")
        raise typer.Exit(code=1)


@schedule_app.command("status")
def update_schedule_status() -> None:
    """Afficher l'état du timer et le dernier résultat enregistré."""
    from core.update_recovery import load_retry_state
    from core.update_schedule import get_schedule_status

    _render_schedule_status(get_schedule_status(), load_retry_state())


# ---------------------------------------------------------------------------
# Rendering helpers — no logic, display only
# ---------------------------------------------------------------------------

# Minimum terminal width that fits the full 11-column Findings tables. Below
# this width, findings are rendered as compact two-line blocks so that the full
# identifier and every essential field stay visible.
_WIDE_FINDINGS_TABLE_MIN_WIDTH = 160


def _console_width() -> int:
    """Return the width of the console used by the CLI."""
    from core.logger import get_console

    return get_console().width


def _format_cvss_max(value: Optional[float]) -> str:
    """Format the external CVSS score, or an em-dash when absent."""
    return f"{value:.1f}" if value is not None else "—"


def _format_sentinelx_score(value: Optional[float]) -> str:
    """Format the SentinelX risk score, or an em-dash when not scored yet."""
    return f"{value:.1f}" if value is not None else "—"


def _structured_service_attributes(finding: object) -> list[tuple[str, str]]:
    """Return the observed Nmap service attributes as ordered (label, value).

    Missing attributes are returned as empty strings so callers can decide
    whether to render an em-dash or omit the cell; no value is ever invented.
    ``version`` reads only ``service_raw_version``: a product name is never
    presented as a version.
    """
    cpes = [
        str(cpe) for cpe in (getattr(finding, "service_cpes", None) or [])
        if str(cpe).strip()
    ]
    return [
        ("product", getattr(finding, "service_product", "") or ""),
        ("version", getattr(finding, "service_raw_version", "") or ""),
        ("extrainfo", getattr(finding, "service_extrainfo", "") or ""),
        ("tunnel", getattr(finding, "service_tunnel", "") or ""),
        ("method", getattr(finding, "service_method", "") or ""),
        ("conf", getattr(finding, "service_conf", "") or ""),
        ("CPE", ", ".join(cpes)),
    ]


def _has_structured_service_attributes(finding: object) -> bool:
    return any(value for _, value in _structured_service_attributes(finding))


def _legacy_service_version(finding: object) -> str:
    """Return the historical ``service_version`` when no structured field exists.

    Old Findings stored one combined display string in ``service_version``.
    New Findings keep product, raw version and extrainfo in dedicated columns
    and ``service_version`` is only a derived summary. When the historical
    string cannot be split reliably it is kept under a neutral label and is
    never interpreted as a real version.
    """
    value = (getattr(finding, "service_version", "") or "").strip()
    if not value:
        return ""
    attrs = dict(_structured_service_attributes(finding))
    if attrs["product"] or attrs["version"] or attrs["extrainfo"]:
        return ""
    return value


def _structured_service_label(label: str) -> str:
    """Human label for one structured Nmap attribute (canonical keys kept)."""
    return {
        "version": "Version",
        "extrainfo": "Extrainfo",
        "conf": "Conf",
        "CPE": "CPE",
    }.get(label, label.capitalize())


def _format_service_version_cell(finding: object) -> str:
    """Format the wide-table Product/Version cell without truncating values.

    Product comes only from ``service_product`` and Version only from
    ``service_raw_version``. Historical ``service_version`` values are kept
    under a neutral Legacy service label rather than guessed into either field.
    """
    attrs = dict(_structured_service_attributes(finding))
    legacy = _legacy_service_version(finding)
    if _has_structured_service_attributes(finding):
        lines = [
            "Product:",
            escape(attrs["product"] or "—"),
            "Version:",
            escape(attrs["version"] or "—"),
        ]
        for label, value in _structured_service_attributes(finding):
            if label in ("product", "version") or not value:
                continue
            lines.append(f"{_structured_service_label(label)}: {escape(value)}")
        if legacy:
            lines.extend(["Legacy service:", escape(legacy)])
        return "\n".join(lines)
    if legacy:
        return f"Legacy service:\n{escape(legacy)}"
    return "—"


def _render_findings_table(findings: list) -> None:
    from core.finding import format_finding_id

    if _console_width() < _WIDE_FINDINGS_TABLE_MIN_WIDTH:
        _render_findings_compact(findings, include_target=True,
                                 title=f"Findings ({len(findings)} total)")
        return

    # No horizontal padding: at 160 columns it keeps every value complete
    # (no ellipsis) while the table still fits the terminal width.
    table = Table(title=f"Findings ({len(findings)} total)", box=box.ROUNDED,
                  padding=(0, 0))
    table.add_column("ID", style="dim", min_width=12, max_width=12, no_wrap=True)
    table.add_column("Severity")
    table.add_column("Confidence", no_wrap=True)
    table.add_column("Module", overflow="fold")
    table.add_column("Target", overflow="fold")
    table.add_column("Service", overflow="fold")
    table.add_column("Product / Version", overflow="fold")
    table.add_column("CVE(s)", min_width=15, overflow="fold")
    table.add_column("CVSS max (external)", no_wrap=True)
    table.add_column("Status")
    table.add_column("Score (SentinelX)", no_wrap=True)
    for f in findings:
        color = _SEVERITY_COLORS.get(f.severity.value, "white")
        table.add_row(
            format_finding_id(f.id),
            f"[{color}]{f.severity.value}[/{color}]",
            f.confidence.name,
            escape(f.module),
            escape(f"{f.target_ip}:{f.target_port}" if f.target_port else f.target_ip),
            escape(f.target_service or "—"),
            _format_service_version_cell(f),
            escape(", ".join(f.cve_refs)) if f.cve_refs else "—",
            _format_cvss_max(f.cvss_score),
            f.status.value,
            _format_sentinelx_score(f.risk_score),
        )
    display(table)

# ---------------------------------------------------------------------------
# findings list — grouped by machine
# ---------------------------------------------------------------------------

# Severity colours, shared by the flat findings table and the per-machine view.
_SEVERITY_COLORS = {
    "critical": "red",
    "high": "orange3",
    "medium": "yellow",
    "low": "cyan",
    "info": "dim",
}

# Sort rank for Security Findings: lower rank is more severe and is shown first.
_SEVERITY_RANK = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}

# device_fingerprint Findings describe what exists on the network. They are
# inventory observations, never security problems (same rule as reports/).
_INVENTORY_MODULE = "device_fingerprint"
# SMB inventory observations: INFO Findings in NETWORK or SERVICE category.
_SMB_INVENTORY_MODULE = "smb_enum"
_SMB_INVENTORY_CATEGORIES = (Category.NETWORK, Category.SERVICE)


def _is_inventory_observation(finding: Finding) -> bool:
    """Return True when a Finding is an inventory observation, not a security issue.

    This is the single classification rule: device_fingerprint Findings are
    inventory; smb_enum Findings are inventory only when they are INFO in the
    NETWORK or SERVICE category. Every other Finding is security.
    """
    if finding.module == _INVENTORY_MODULE:
        return True
    return (
        finding.module == _SMB_INVENTORY_MODULE
        and finding.severity == Severity.INFO
        and finding.category in _SMB_INVENTORY_CATEGORIES
    )


def _target_sort_key(target: str) -> tuple:
    """Sort IP addresses numerically (IPv4 before IPv6); other targets go last."""
    try:
        address = ipaddress.ip_address(target)
    except ValueError:
        return (1, 0, 0, target)
    return (0, address.version, int(address), target)


def _render_grouped_findings(findings: List[Finding]) -> None:
    """Render findings one machine at a time.

    Each machine gets a Rich rule showing its IP, then two blocks: Security
    Findings and Inventory Observations. An empty block is still printed so
    the reader can see that it was checked.
    """
    by_target: dict[str, List[Finding]] = {}
    for finding in findings:
        by_target.setdefault(finding.target_ip or "", []).append(finding)

    for target in sorted(by_target, key=_target_sort_key):
        machine = by_target[target]
        security = [f for f in machine if not _is_inventory_observation(f)]
        inventory = [f for f in machine if _is_inventory_observation(f)]
        # Python's sort is stable: equal severities keep the database order
        # (created_at), which get_findings() already provides.
        security.sort(key=lambda f: _SEVERITY_RANK.get(f.severity, len(_SEVERITY_RANK)))

        display(Rule(Text(target or "unknown target", style="bold cyan")))
        _render_security_block(security)
        _render_inventory_block(inventory)
        display("")


def _render_findings_compact(findings: List[Finding], *, include_target: bool,
                             title: str = "") -> None:
    """Render findings as compact blocks for narrow terminals.

    Each finding uses three lines: the first carries its full identifier and
    identity fields, the second carries Version and CVE(s), the third carries
    CVSS max (external) and Score (SentinelX). Long lines wrap instead of
    losing data.
    """
    from core.finding import format_finding_id

    if title:
        display(f"[bold]{escape(title)}[/bold]")
    for f in findings:
        color = _SEVERITY_COLORS.get(f.severity.value, "white")
        if include_target:
            place = (
                f"[bold]Target:[/bold] {escape(f.target_ip)}"
                + (f":{f.target_port}" if f.target_port else "")
            )
        else:
            port = str(f.target_port) if f.target_port is not None else "—"
            place = f"[bold]Port:[/bold] {port}"
        display(
            f"[bold]{escape(format_finding_id(f.id))}[/bold]  "
            f"[{color}]{escape(f.severity.value)}[/{color}]  "
            f"Confidence: {escape(f.confidence.name)}  "
            f"Module: {escape(f.module)}  "
            f"{place}  "
            f"Service: {escape(f.target_service or '—')}  "
            f"Status: {f.status.value}"
        )
        cves = escape(", ".join(f.cve_refs)) if f.cve_refs else "—"
        attrs = dict(_structured_service_attributes(f))
        legacy = _legacy_service_version(f)
        display(
            f"    Product: {escape(attrs['product'] or '—')}  |  "
            f"Version: {escape(attrs['version'] or '—')}  |  "
            f"CVE(s): {cves}"
        )
        if legacy:
            display(f"    Legacy service: {escape(legacy)}")
        if _has_structured_service_attributes(f):
            extras = [
                (label, value)
                for label, value in _structured_service_attributes(f)
                if label not in ("product", "version")
            ]
            first_line = "  |  ".join(
                f"{_structured_service_label(label)}: {escape(value or '—')}"
                for label, value in extras[:2]
            )
            second_line = "  |  ".join(
                f"{_structured_service_label(label)}: {escape(value or '—')}"
                for label, value in extras[2:]
            )
            display(f"    {first_line}")
            display(f"    {second_line}")
        display(
            f"    CVSS max (external): {_format_cvss_max(f.cvss_score)}  |  "
            f"Score (SentinelX): {_format_sentinelx_score(f.risk_score)}"
        )


def _render_security_block(
    findings: List[Finding], notes: Optional[List[str]] = None,
) -> None:
    """Render the Security Findings block for one machine.

    ``notes`` are optional extra lines that belong to this security block.
    """
    display(f"[bold]Security Findings ({len(findings)})[/bold]")
    if not findings:
        # Zero findings never means clean: say what this block does not prove.
        display(
            "[dim]  No Security Finding recorded for this machine. "
            "This does not prove that it is clean.[/dim]"
        )
    elif _console_width() < _WIDE_FINDINGS_TABLE_MIN_WIDTH:
        _render_findings_compact(findings, include_target=False)
    else:
        _render_security_findings_table(findings)
    for note in notes or ():
        display(note)


def _render_security_findings_table(findings: List[Finding]) -> None:
    """Render the wide Security Findings table."""
    table = Table(box=box.ROUNDED, padding=(0, 0))
    table.add_column("ID", style="dim", min_width=12, max_width=12, no_wrap=True)
    table.add_column("Severity")
    table.add_column("Confidence", no_wrap=True)
    table.add_column("Module", overflow="fold")
    table.add_column("Port")
    table.add_column("Service", overflow="fold")
    table.add_column("Product / Version", overflow="fold")
    table.add_column("CVE(s)", min_width=15, overflow="fold")
    table.add_column("CVSS max (external)", no_wrap=True)
    table.add_column("Status")
    table.add_column("Score (SentinelX)", no_wrap=True)
    for f in findings:
        color = _SEVERITY_COLORS.get(f.severity.value, "white")
        table.add_row(
            format_finding_id(f.id),
            f"[{color}]{f.severity.value}[/{color}]",
            f.confidence.name,
            escape(f.module),
            str(f.target_port) if f.target_port is not None else "—",
            escape(f.target_service or "—"),
            _format_service_version_cell(f),
            escape(", ".join(f.cve_refs)) if f.cve_refs else "—",
            _format_cvss_max(f.cvss_score),
            f.status.value,
            _format_sentinelx_score(f.risk_score),
        )
    display(table)

def _render_inventory_block(findings: List[Finding]) -> None:
    """Render the Inventory Observations block for one machine.

    Rows carry no severity, score or status on purpose: an observation is
    not a problem, so it must not look like one.
    """
    display(f"[bold]Inventory Observations ({len(findings)})[/bold]")
    if not findings:
        display("[dim]  No inventory observation recorded for this machine.[/dim]")
        return

    table = Table(box=box.ROUNDED)
    table.add_column("ID", style="dim", max_width=12)
    table.add_column("Observation")
    table.add_column("Detail")
    table.add_column("Confidence")
    for f in findings:
        detail = (
            _smb_inventory_detail(f)
            if f.module == _SMB_INVENTORY_MODULE
            else f.service_version
        )
        table.add_row(
            format_finding_id(f.id),
            escape(f.target_service or "—"),
            escape(detail or "—"),
            f.confidence.name,
        )
    display(table)


def _format_evidence_raw(raw: Optional[str]) -> str:
    """Format evidence.raw for display: pretty-print JSON, truncate plain text."""
    if not raw:
        return "—"
    try:
        import json as _json
        parsed = _json.loads(raw)
        pretty = _json.dumps(parsed, indent=2, ensure_ascii=False)
        if len(pretty) > 2000:
            pretty = pretty[:2000] + "\n  ... (truncated)"
        return "\n" + pretty
    except Exception:
        if len(raw) > 500:
            return raw[:500] + " ... (truncated)"
        return raw


def _render_finding_detail(finding: object) -> None:
    from core.finding import Finding, format_finding_id
    f: Finding = finding  # type: ignore
    service_attrs = dict(_structured_service_attributes(f))
    legacy = _legacy_service_version(f)
    service_lines = [
        f"[bold]Service:[/bold]    {escape(f.target_service or '—')}",
    ]
    if legacy:
        service_lines.append(
            f"[bold]Legacy service:[/bold] {escape(legacy)}"
        )
    service_lines.extend([
        f"[bold]Product:[/bold]    {escape(service_attrs['product'] or '—')}",
        f"[bold]Version:[/bold]    {escape(service_attrs['version'] or '—')}",
        f"[bold]Extrainfo:[/bold]  {escape(service_attrs['extrainfo'] or '—')}",
        f"[bold]Tunnel:[/bold]     {escape(service_attrs['tunnel'] or '—')}",
        f"[bold]Method:[/bold]     {escape(service_attrs['method'] or '—')}",
        f"[bold]Conf:[/bold]       {escape(service_attrs['conf'] or '—')}",
        f"[bold]CPE:[/bold]        {escape(service_attrs['CPE'] or '—')}",
    ])
    lines = [
        f"[bold]ID:[/bold]         {format_finding_id(f.id)}",
        f"[bold]Module:[/bold]     {f.module}",
        f"[bold]Target:[/bold]     {f.target_ip}" + (f":{f.target_port}" if f.target_port else ""),
        *service_lines,
        f"[bold]Severity:[/bold]   {f.severity.value}",
        f"[bold]Confidence:[/bold] {f.confidence.name} ({float(f.confidence):.2f})",
        f"[bold]Exposure:[/bold]   {f.exposure.value}",
        f"[bold]Score (SentinelX):[/bold] {f'{f.risk_score:.1f}' if f.risk_score is not None else 'not scored yet'}",
        f"[bold]Status:[/bold]     {f.status.value}",
        f"[bold]CVEs:[/bold]       {escape(', '.join(f.cve_refs)) if f.cve_refs else '—'}",
        f"[bold]CVSS max (external):[/bold] {_format_cvss_max(f.cvss_score)}",
        "",
        f"[bold]Evidence:[/bold]",
        f"  command : {f.evidence.command or '—'}",
        "  raw     : " + _format_evidence_raw(f.evidence.raw),
        "",
        f"[dim]Severity: problem confirmed at this level | Confidence: how direct the proof is | CVSS max (external): external reference score | Score (SentinelX): SentinelX risk score (calculated by risk_scorer) | State: lifecycle of the Finding — OPEN=actif, VERIFIED=confirmé par rescan, REMEDIATED=corrigé et vérifié, ACCEPTED=risque accepté[/dim]",
    ]
    display(Panel("\n".join(lines), title="Finding Detail", border_style="cyan"))


def _render_explanation(finding: object) -> None:
    from core.finding import Finding
    f: Finding = finding  # type: ignore
    exp = f.explanation
    content = (
        f"[bold cyan]WHAT[/bold cyan]\n{exp.what}\n\n"
        f"[bold red]ATTACK[/bold red]\n{exp.attack}\n\n"
        f"[bold green]DEFENSE[/bold green]\n{exp.defense}"
    )
    display(Panel(content, title=f"Explanation — {f.module}", border_style="cyan"))


# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------

def _read_config() -> dict:
    """Read the user lab section from ~/.netlab/lab_config.yaml (read-only)."""
    from core import storage_paths

    try:
        config_path = storage_paths.lab_config_path()
        state = storage_paths.inspect_path(config_path)
        if not state.exists:
            return {}
        if state.is_symlink or not state.is_file:
            return {}
        uid = storage_paths.effective_uid()
        if uid is not None and state.uid is not None and state.uid != uid:
            return {}
        import yaml
        data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            return {}
        lab = data.get("lab", {})
        return lab if isinstance(lab, dict) else {}
    except Exception:
        return {}


def _write_config(key: str, value: str) -> None:
    """Persist one lab setting in ~/.netlab/lab_config.yaml, never site-packages."""
    import os
    import tempfile
    import yaml
    from core import storage_paths

    storage_paths.require_persistent_operation("configuration")
    config_path = storage_paths.lab_config_path()
    storage_paths.ensure_directory(storage_paths.netlab_home(), "configuration")
    storage_paths.require_writable_target(
        config_path, "configuration", create_target=True,
    )

    data: dict = {}
    state = storage_paths.inspect_path(config_path)
    if state.exists:
        try:
            loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
    lab = data.get("lab")
    if not isinstance(lab, dict):
        lab = {}
    lab[key] = value
    data["lab"] = lab
    rendered = yaml.safe_dump(
        data, default_flow_style=False, allow_unicode=True, sort_keys=False,
    )

    fd, tmp_name = tempfile.mkstemp(prefix=".lab_config.", dir=str(config_path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, config_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app(prog_name="netlab")

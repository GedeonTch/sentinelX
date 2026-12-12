"""C11 — Rapport et separation des roles (C8 §8.4, IC-G3 a IC-G6, IC-R2, IC-R3).

Structure de la preuve :

1. Un RunResult est produit AVANT sa revue. Il porte donc honnetement
   `reviewer_ref = NOT VERIFIED` et C11 = `BLOCKED` : une revue effectuee
   apres la creation d'un RunResult ne peut pas etre inventee retroactivement
   dans ce document immuable.
2. Un reviewer independant examine le RunResult finalise et produit une
   ATTESTATION EXTERNE : document JSON `independent_review` porte par un
   espace de preuve operationnel (jamais les fixtures), lie exactement au
   RunResult examine : `run_id`, `tuple_ref`, `run_result_sha256`, perimetre,
   identifiant de revue, reviewer, date, identifiants d'agent et de session
   (IC-R2).
3. `verify_review()` re-verifie cette attestation contre le RunResult immuable
   et rend un verdict externe, sans jamais reecrire le RunResult. La valeur
   d'une telle attestation pour l'acceptation du lot reste une decision
   proprietaire.

`evaluate()` reste la fonction de controle : `PASS` n'y est atteignable que
pour un RunResult dont le `reviewer_ref` porte deja un reviewer et dont la
revue est liee exactement a ce RunResult (cas des fixtures simulees). Dans un
run reel, C11 est donc `BLOCKED` (revue non etablie) ou `FAIL` (trace
contredite, revue incoherente, reutilisee ou liee a un autre objet).

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from ...registry.canonical import BlockedError, parse_json_strict, sha256_hex
from ...registry.roles import validate_assignment
from ...registry.runresult import validate_run_result
from ..result import (
    FIXTURES_ROOT,
    UNVERIFIED,
    control_row,
    load_fixture,
    resolve_json_ref_path,
    tuple_ref,
)

ID = "C11"
FIXTURE = "controls/c11_roles.json"
ROLE_MEMBERS = (
    "actor_ref",
    "manifest_author_ref",
    "report_preparer_ref",
    "reviewer_ref",
)
VERDICTS_PASS = ("CONFORME", "CONFORME AVEC RESERVES", "CONFORME AVEC RÉSERVES")
VERDICT_REJECT = "NON CONFORME"
REVIEW_MEMBERS = (
    "evidence_kind",
    "review_id",
    "reviewer_ref",
    "review_date",
    "scope",
    "agent_id",
    "session_id",
    "verdict",
    "tuple_ref",
    "run_id",
    "run_result_sha256",
    "evidence_level",
    "actor_ref",
    "manifest_author_ref",
    "report_preparer_ref",
)
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def _valid_date(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        dt.date.fromisoformat(value[:10])
    except ValueError:
        return False
    return True


def _valid_commit(value: object) -> bool:
    return isinstance(value, str) and bool(COMMIT_RE.match(value))


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _find_reuse(evidence_root: Path, review_id: str, run_id: str, sha: str) -> str | None:
    """Cherche le meme review_id lie a un autre run dans l'espace de preuve."""
    try:
        candidates = sorted(evidence_root.rglob("*.json"))
    except OSError:
        return None
    for path in candidates:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            continue
        if not isinstance(record, dict) or record.get("evidence_kind") != "independent_review":
            continue
        if record.get("review_id") != review_id:
            continue
        if (record.get("run_id"), record.get("run_result_sha256")) != (run_id, sha):
            return str(path)
    return None


def _assess(
    run_result: dict | None,
    role_trace: dict,
    evidence_root: Path,
    *,
    run_result_sha256: str | None = None,
    allow_fixture_evidence: bool = False,
) -> tuple[str, list]:
    """Evaluation complete. Retourne (resultat, motifs observables)."""
    if not isinstance(role_trace, dict):
        return "BLOCKED", ["trace de roles absente"]
    identities = {name: role_trace.get(name) for name in ROLE_MEMBERS}
    owner_ref = role_trace.get("owner_ref")
    if any(not _text(value) for value in identities.values()) or not _text(owner_ref):
        return "BLOCKED", ["identites des cinq roles incompletes (IC-G3)"]
    technical = (identities["actor_ref"], identities["manifest_author_ref"], identities["report_preparer_ref"])
    if any(value == UNVERIFIED for value in technical) or owner_ref == UNVERIFIED:
        return "BLOCKED", ["role technique ou proprietaire non attribuable"]
    reviewer = identities["reviewer_ref"]
    if reviewer == UNVERIFIED:
        return "BLOCKED", ["aucune revue independante : reviewer_ref = NOT VERIFIED"]
    if reviewer in technical + (owner_ref,):
        return "FAIL", ["reviewer non independant : cumul avec roles 1-3 ou proprietaire"]
    try:
        validate_assignment(
            {
                "implementer": identities["actor_ref"],
                "manifest_author": identities["manifest_author_ref"],
                "report_preparer": identities["report_preparer_ref"],
                "reviewer": reviewer,
                "owner": owner_ref,
                "declared_overlaps": role_trace.get("declared_overlaps", []),
            }
        )
    except BlockedError as exc:
        return "BLOCKED", ["attribution des roles refusee (IC-G4) : %s" % exc]
    if run_result is None:
        return "BLOCKED", ["RunResult reel absent : la trace n'est pas comparee"]
    if not isinstance(run_result, dict) or not all(
        _text(run_result.get(name))
        for name in ("run_id", "actor_ref", "reviewer_ref", "date", "suite_version", "evidence_level")
    ) or not isinstance(run_result.get("tuple"), dict):
        return "BLOCKED", ["identite du RunResult incomplete"]
    if run_result["actor_ref"] != identities["actor_ref"]:
        return "FAIL", ["trace de roles contredite par le RunResult : acteur"]
    if run_result["reviewer_ref"] != UNVERIFIED and run_result["reviewer_ref"] != reviewer:
        return "FAIL", ["trace de roles contredite par le RunResult : reviewer"]
    review_ref = role_trace.get("review_ref")
    review_date = role_trace.get("review_date")
    if not _text(review_ref):
        return "BLOCKED", ["review_ref absent : revue non attribuable (IC-R3)"]
    if not _valid_date(review_date):
        return "BLOCKED", ["review_date absente ou invalide"]
    if not isinstance(evidence_root, Path):
        return "BLOCKED", ["espace de preuve operationnel absent (IC-R3)"]
    if not allow_fixture_evidence:
        root = evidence_root.resolve()
        fixtures_root = FIXTURES_ROOT.resolve()
        if root == fixtures_root or fixtures_root in root.parents:
            return "BLOCKED", ["espace de preuve interdit : fixtures du Harness"]
    try:
        review_path = resolve_json_ref_path(review_ref, evidence_root)
    except BlockedError as exc:
        return "BLOCKED", ["review_ref introuvable : %s" % exc]
    if not allow_fixture_evidence:
        fixtures_root = FIXTURES_ROOT.resolve()
        if fixtures_root in review_path.parents:
            return "BLOCKED", ["revue refusee : preuve de fixture, pas une preuve operationnelle"]
    try:
        review = json.loads(review_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return "BLOCKED", ["review_ref non JSON valide"]
    if not isinstance(review, dict):
        return "BLOCKED", ["review_ref non objet"]
    missing = [name for name in REVIEW_MEMBERS if name not in review]
    if missing:
        return "BLOCKED", ["revue partielle, membres absents : %s" % ", ".join(sorted(missing))]
    incoherent = []
    if review["evidence_kind"] != "independent_review":
        incoherent.append("evidence_kind")
    if review["reviewer_ref"] != reviewer:
        incoherent.append("reviewer_ref")
    if review["review_date"] != review_date:
        incoherent.append("review_date")
    if review["actor_ref"] != identities["actor_ref"]:
        incoherent.append("actor_ref")
    if review["manifest_author_ref"] != identities["manifest_author_ref"]:
        incoherent.append("manifest_author_ref")
    if review["report_preparer_ref"] != identities["report_preparer_ref"]:
        incoherent.append("report_preparer_ref")
    if incoherent:
        return "FAIL", ["revue incoherente avec la trace : %s" % ", ".join(sorted(incoherent))]
    if not _text(review["review_id"]):
        return "BLOCKED", ["review_id non attribuable (IC-R2)"]
    if not _text(review["agent_id"]) or not _text(review["session_id"]):
        return "BLOCKED", ["identifiants d'agent et de session absents (IC-R2)"]
    if review["verdict"] == VERDICT_REJECT:
        return "FAIL", ["revue rendue : %s" % VERDICT_REJECT]
    if review["verdict"] not in VERDICTS_PASS:
        return "BLOCKED", ["verdict hors liste : %r" % (review["verdict"],)]
    expected_tuple_ref = tuple_ref(run_result["tuple"])
    binding = []
    if review["run_id"] != run_result["run_id"]:
        binding.append("run_id")
    if review["tuple_ref"] != expected_tuple_ref:
        binding.append("tuple_ref")
    if review["evidence_level"] != run_result["evidence_level"]:
        binding.append("evidence_level")
    if review["review_date"][:10] < run_result["date"][:10]:
        binding.append("date anterieure au run")
    if binding:
        return "FAIL", ["revue liee a un autre objet : %s" % ", ".join(sorted(binding))]
    if not _text(run_result_sha256):
        return "BLOCKED", ["empreinte du RunResult non fournie : liaison impossible"]
    if review["run_result_sha256"] != run_result_sha256:
        return "FAIL", ["empreinte du RunResult contredite par la revue"]
    scope = review["scope"]
    if (
        not isinstance(scope, dict)
        or not _valid_commit(scope.get("commit"))
        or not isinstance(scope.get("paths"), list)
        or not scope["paths"]
        or not all(_text(path) for path in scope["paths"])
    ):
        return "BLOCKED", ["perimetre de revue absent ou mal forme (IC-R2)"]
    if scope.get("suite_version") != run_result["suite_version"]:
        return "FAIL", ["perimetre de revue hors portee : suite_version"]
    reused = _find_reuse(evidence_root, review["review_id"], run_result["run_id"], run_result_sha256)
    if reused:
        return "FAIL", ["review_id reutilise : %s" % reused]
    return "PASS", ["revue independante attribuable et liee a ce RunResult"]


def evaluate(
    run_result: dict | None,
    role_trace: dict,
    evidence_root: Path,
    *,
    run_result_sha256: str | None = None,
    allow_fixture_evidence: bool = False,
) -> str:
    """Resultat du controle pour un RunResult donne et une trace de roles."""
    result, _ = _assess(
        run_result,
        role_trace,
        evidence_root,
        run_result_sha256=run_result_sha256,
        allow_fixture_evidence=allow_fixture_evidence,
    )
    return result


def run(
    evidence_prefix: str = "lot-4a",
    *,
    role_trace: dict | None = None,
    document: dict | None = None,
    evidence_root: Path | None = None,
) -> tuple[dict, list]:
    fixture = load_fixture(FIXTURE)
    log = []
    fixtures_pass = True
    for case in fixture["cases"]:
        observed = evaluate(
            case["run_result"],
            case["role_trace"],
            FIXTURES_ROOT,
            run_result_sha256=case.get("run_result_sha256"),
            allow_fixture_evidence=True,
        )
        matched = observed == case["expected"]
        fixtures_pass = fixtures_pass and matched
        log.append(
            "C11 fixture=%s observed=%s expected=%s %s"
            % (case["name"], observed, case["expected"], "OK" if matched else "MISMATCH")
        )

    active_trace = role_trace if isinstance(role_trace, dict) else None
    observed, reasons = _assess(document, active_trace, evidence_root)
    log.extend("C11 reason=%s" % reason for reason in reasons)
    if active_trace is None:
        log.append("C11 role_trace_source=absente (aucune trace de roles transmise)")
    else:
        log.extend(
            "C11 role_%s=%s" % (name, active_trace.get(name, UNVERIFIED))
            for name in ROLE_MEMBERS
        )
        log.append("C11 role_owner_ref=%s" % active_trace.get("owner_ref", UNVERIFIED))
        log.append("C11 review_ref=%s" % active_trace.get("review_ref", UNVERIFIED))
        log.append("C11 review_date=%s" % active_trace.get("review_date", UNVERIFIED))
    log.append(
        "C11 control_result=%s"
        % (observed if fixtures_pass else "FAIL")
    )
    result = observed if fixtures_pass else "FAIL"
    row = control_row(
        ID,
        result,
        evidence_prefix + "/role-trace.json",
        reviewer=(active_trace or {}).get("reviewer_ref", UNVERIFIED) if result == "PASS" else UNVERIFIED,
    )
    return row, log


def verify_review(evidence_dir: Path, role_trace: dict, evidence_root: Path) -> dict:
    """Verifie une attestation de revue contre un RunResult finalise et immuable.

    Ne modifie aucun fichier : le verdict est rendu a l'appelant. Le
    RunResult reste `reviewer_ref = NOT VERIFIED` ; l'attestation est la
    preuve externe, separee du document revu.
    """
    directory = Path(evidence_dir)
    try:
        raw = (directory / "run-result.json").read_bytes()
    except OSError as exc:
        return {"result": "BLOCKED", "reasons": ["run-result.json illisible : %s" % exc]}
    sha = sha256_hex(raw)
    try:
        manifest = json.loads((directory / "fixtures-manifest.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return {"result": "BLOCKED", "reasons": ["manifeste de preuve absent ou illisible"]}
    if not isinstance(manifest, dict) or manifest.get("run_result_sha256") != sha:
        return {
            "result": "FAIL",
            "reasons": ["RunResult modifie apres ecriture : empreinte du manifeste contredite"],
        }
    try:
        doc = parse_json_strict(raw)
    except BlockedError as exc:
        return {"result": "BLOCKED", "reasons": ["run-result.json non JSON strict : %s" % exc]}
    try:
        validate_run_result(doc)
    except BlockedError as exc:
        return {"result": "FAIL", "reasons": ["RunResult non conforme : %s" % exc]}
    result, reasons = _assess(doc, role_trace, evidence_root, run_result_sha256=sha)
    return {
        "result": result,
        "reasons": reasons,
        "run_id": doc.get("run_id"),
        "run_result_sha256": sha,
    }

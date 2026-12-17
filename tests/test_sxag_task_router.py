"""SXAG-TASK-ROUTER-01 — validation documentaire et fonctionnelle du Task Router.

Les tests sont hermétiques : ils lisent la politique, les sources Core réelles et
les configurations dérivées présentes dans le dépôt. Ils ne créent ni moteur de
routage, ni état, et ne modifient aucun composant Core ou Shared Memory.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ROUTER = REPO / "sxag/AGENT-ROUTING.md"
RENDERED = REPO / "sxag/adapters/opencode/rendered/opencode.json.derived"
AGENT_MAPPING = REPO / "sxag/adapters/opencode/mapping/agents.md"

SKILL_REFS = {
    "security-review": "sxag/core/skills/security-review/SKILL.md",
    "tdd-workflow": "sxag/core/skills/tdd-workflow/SKILL.md",
    "verification-loop": "sxag/core/skills/verification-loop/SKILL.md",
}
SPECIALIST_REFS = {
    "security-reviewer": "sxag/core/agents/security-reviewer.md",
    "python-reviewer": "sxag/core/agents/python-reviewer.md",
    "build-error-resolver": "sxag/core/agents/build-error-resolver.md",
    "code-reviewer": "sxag/core/agents/code-reviewer.md",
}
REQUIRED_REFERENCES = [
    "AGENTS.md",
    "docs/project-reference/README.md",
    "docs/MASTER-REFERENCE.md",
    "docs/IMPLEMENTATION-TRACKING.md",
    *SKILL_REFS.values(),
    *SPECIALIST_REFS.values(),
    "sxag/memory/README.md",
    "sxag/memory/checkpoint.py",
]


def _text() -> str:
    return ROUTER.read_text(encoding="utf-8")


def _frontmatter_name(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0] == "---"
    for line in lines[1:]:
        if line == "---":
            break
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError(f"nom de frontmatter absent: {path}")


def _section(start: str, end: str) -> str:
    text = _text()
    begin = text.index(start)
    finish = text.index(end, begin)
    return _plain(text[begin:finish])


def _plain(text: str) -> str:
    return " ".join(text.replace("**", "").split())


def _scenario_rows() -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in _text().splitlines():
        match = re.match(r"^\|\s*(R-\d{2})\s*\|", line)
        if match:
            rows[match.group(1)] = line
    return rows


def test_router_is_a_non_normative_editor_independent_policy():
    text = _text()
    assert ROUTER.is_file()
    assert "politique de décision légère, non normative" in text
    assert "pas un moteur d'orchestration" in text
    assert "indépendant" in text or "indépendante" in text
    assert "aucun composant Core" in text
    assert "aucun second format de mémoire" in text


@pytest.mark.parametrize("reference", REQUIRED_REFERENCES)
def test_every_referenced_document_exists(reference):
    assert (REPO / reference).is_file(), reference


def test_skill_references_match_the_three_real_core_skills():
    text = _text()
    found = set(re.findall(r"sxag/core/skills/[a-z0-9-]+/SKILL\.md", text))
    assert found == set(SKILL_REFS.values())
    for skill_id, reference in SKILL_REFS.items():
        assert skill_id in text
        assert _frontmatter_name(REPO / reference) == skill_id


def test_specialist_references_match_existing_agent_configurations():
    text = _text()
    found = set(re.findall(r"sxag/core/agents/[a-z0-9-]+\.md", text))
    assert found == set(SPECIALIST_REFS.values())
    rendered = json.loads(RENDERED.read_text(encoding="utf-8"))
    mapping = AGENT_MAPPING.read_text(encoding="utf-8")
    for agent_id, reference in SPECIALIST_REFS.items():
        assert agent_id in text
        assert _frontmatter_name(REPO / reference) == agent_id
        assert rendered["agents"][agent_id]["mode"] == "subagent"
        assert agent_id in mapping


def test_document_consultation_order_is_explicit():
    section = _section("## 1. Ordre de consultation", "## 2. Matrice")
    for expected in (
        "Lire les instructions applicables au dépôt et à l'environnement",
        "Identifier les documents normatifs SXAG applicables",
        "Consulter les références nécessaires à la mission",
        "Identifier les contraintes de sécurité et les critères d'acceptation",
        "Classifier la mission avant de sélectionner les Skills et les spécialistes",
        "documents historiques",
    ):
        assert expected in section


def test_tdd_workflow_mandatory_triggers_are_explicit():
    section = _section("### 2.1 `tdd-workflow`", "### 2.2 `security-review`")
    for expected in (
        "nouvelle fonctionnalité",
        "correction de bug",
        "modification du comportement d'un module",
        "changement d'une interface ou d'un contrat de code",
        "ajout ou modification de tests associés à une implémentation",
        "avant de commencer l'implémentation concernée",
        "documentation pure ne déclenche pas automatiquement",
    ):
        assert expected in section


def test_security_review_mandatory_triggers_are_explicit():
    section = _section("### 2.2 `security-review`", "### 2.3 `verification-loop`")
    for expected in (
        "credentials, secrets ou authentification",
        "permissions, autorisations ou contrôle d'accès",
        "réseau, protocoles ou communications",
        "SQL, accès à la base de données ou requêtes",
        "parsing XML ou JSON",
        "manipulation des chemins et du système de fichiers",
        "HTML, templates et génération de rapports",
        "commandes shell ou exécution de processus externes",
        "avant de modifier l'élément concerné",
        "même si la mission initiale ne semblait pas sensible",
    ):
        assert expected in section


def test_verification_loop_mandatory_triggers_are_explicit():
    section = _section("### 2.3 `verification-loop`", "### 2.4 Chargement sélectif")
    for expected in (
        "avant de déclarer une implémentation terminée",
        "avant une livraison ou un handoff",
        "après les corrections apportées à des échecs de tests",
        "avant de déclarer une correction vérifiée",
        "résultats réels observés",
        "jamais `PASS`",
    ):
        assert expected in section


def test_selective_loading_rules_are_explicit():
    section = _section("### 2.4 Chargement sélectif", "## 3. Matrice")
    for expected in (
        "Ne pas charger tous les Skills par défaut",
        "Charger uniquement ceux dont les conditions sont satisfaites",
        "Conserver les Skills déjà chargés",
        "Réévaluer le routage",
        "mission documentaire pure",
        "aucun Skill",
    ):
        assert expected in section


def test_specialist_matrix_and_solicitation_rules_are_explicit():
    section = _section("## 3. Matrice de routage des agents spécialisés", "## 4. Routage des checkpoints")
    for expected in (
        "Modification sensible impliquant plusieurs modules",
        "contrats d'interfaces Core",
        "Échec reproductible de tests, import, build ou environnement",
        "revue indépendante du code",
        "pas sollicité systématiquement",
        "agent principal reste responsable",
        "contexte et le périmètre nécessaires",
        "UNAVAILABLE",
        "NOT PERFORMED",
        "RECOMMENDED",
        "SOLICITED",
        "ne doit jamais être rédigée comme une sollicitation exécutée",
    ):
        assert expected in section


def test_shared_memory_checkpoints_reuse_the_existing_protocol():
    section = _section("## 4. Routage des checkpoints Shared Memory", "## 5. Preuves obligatoires")
    for expected in (
        "protocole Shared Memory existant",
        "sxag/memory/README.md",
        "sxag/memory/checkpoint.py",
        "write_checkpoint",
        "pendant le travail",
        "`START`",
        "`STEP`",
        "`RISK`",
        "`END`",
        "Ne pas enregistrer `END` pour masquer un échec",
        "travail terminé, partiellement terminé, bloqué et non vérifié",
        "suppression ou remplacement de données",
        "opération Git sensible",
        "migration ou modification persistante",
        "`preservation` déclarée doit être vraie",
    ):
        assert expected in section


def test_handoff_evidence_and_forbidden_claims_are_explicit():
    section = _section("## 5. Preuves obligatoires avant le handoff", "## 6. Changement de périmètre")
    for expected in (
        "| Git |",
        "| Modifications |",
        "| Tests |",
        "| Validation |",
        "| Skills |",
        "| Spécialistes |",
        "| Risques |",
        "| Shared Memory |",
        "| Conclusion |",
        "COMPLETE`, `PARTIAL`, `BLOCKED",
        "ne jamais déclarer un test réussi sans l'avoir exécuté",
        "ne jamais transformer un échec attendu en `PASS` sans justification explicite",
        "ne jamais affirmer qu'un spécialiste a été sollicité s'il ne l'a pas été",
        "ne jamais revendiquer une auto-invocation de Skill non démontrée",
        "NOT ESTABLISHED",
        "ne jamais exposer de secret",
    ):
        assert expected in section


def test_scope_change_triggers_full_reassessment():
    section = _section("## 6. Changement de périmètre", "## 7. Scénarios")
    for expected in (
        "Réévaluer le périmètre réel",
        "Charger les Skills nouvellement déclenchés",
        "Évaluer si un spécialiste devient nécessaire",
        "Enregistrer un checkpoint `STEP` ou `RISK`",
        "Conserver les Skills déjà chargés",
        "Appliquer les vérifications correspondantes",
        "manipule des chemins de fichiers",
        "charger `tdd-workflow`",
        "charger `security-review`",
        "`python-reviewer` ou `security-reviewer`",
        "`verification-loop`",
    ):
        assert expected in section


@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        ("R-01", ("Documentation seule", "non déclenchés", "verification-loop", "Aucun par défaut")),
        ("R-02", ("Aucun Skill requis", "aucun chargement par défaut", "Aucun spécialiste")),
        ("R-03", ("Nouvelle fonctionnalité Python", "tdd-workflow", "verification-loop")),
        ("R-04", ("bug réseau", "tdd-workflow", "security-review", "verification-loop")),
        ("R-05", ("permissions", "security-review", "tdd-workflow", "verification-loop")),
        ("R-06", ("SQL", "security-review", "verification-loop")),
        ("R-07", ("rapport HTML", "security-review", "verification-loop")),
        ("R-08", ("import ou de build", "build-error-resolver", "verification-loop")),
        ("R-09", ("Fonction Python complexe", "python-reviewer", "tdd-workflow", "verification-loop")),
        ("R-10", ("plusieurs modules", "security-review", "security-reviewer", "RECOMMENDED", "SOLICITED")),
        ("R-11", ("Changement complexe", "code-reviewer", "verification-loop")),
        ("R-12", ("Livraison finale", "verification-loop")),
        ("R-13", ("tests associés", "tdd-workflow", "verification-loop")),
        ("R-14", ("XML ou JSON", "security-review", "verification-loop")),
        ("R-15", ("chemins/fichiers", "commandes shell", "security-review", "verification-loop")),
        ("R-16", ("échec de tests", "tdd-workflow", "verification-loop", "build-error-resolver")),
        ("R-17", ("indisponible", "RECOMMENDED", "UNAVAILABLE", "jamais présenté")),
        ("R-18", ("découvre", "tdd-workflow", "security-review", "security-reviewer", "python-reviewer")),
        ("R-19", ("auth", "security-review", "security-reviewer", "aucun secret")),
        ("R-20", ("configuration sans changement", "security-review", "verification-loop", "tdd-workflow", "non déclenché", "NOT SOLICITED")),
    ],
)
def test_functional_scenarios_cover_expected_routes(scenario, expected):
    rows = _scenario_rows()
    assert scenario in rows, f"scénario absent: {scenario}"
    row = rows[scenario]
    for token in expected:
        assert token in row, f"{scenario}: {token!r} absent de {row!r}"


def test_scenario_matrix_covers_all_router_categories():
    rows = _scenario_rows()
    assert set(rows) == {f"R-{index:02d}" for index in range(1, 21)}
    combined = "\n".join(rows.values())
    for category in (
        "Documentation seule",
        "Nouvelle fonctionnalité",
        "bug réseau",
        "permissions",
        "SQL",
        "rapport HTML",
        "import ou de build",
        "Fonction Python complexe",
        "plusieurs modules",
        "Changement complexe",
        "Livraison finale",
        "tests associés",
        "XML ou JSON",
        "chemins/fichiers",
        "échec de tests",
        "indisponible",
        "découvre",
        "auth",
        "configuration sans changement",
    ):
        assert category in combined

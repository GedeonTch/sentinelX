"""tests/test_sxag_memory_handoff.py — SM-MVP-01 : Shared Memory MVP.

Couvre CA-01 a CA-11 du ticket. CA-12 (aucune modification du Core, Registry,
Harness, Gates ou C8) est verifie par l'inventaire Git du rapport, pas par un
test unitaire.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

import sys  # noqa: E402

if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sxag.memory import handoff as handoff_module  # noqa: E402
from sxag.memory import (  # noqa: E402
    BEGIN_MARKER,
    END_MARKER,
    Handoff,
    HandoffExistsError,
    HandoffIntegrityError,
    HandoffNotFoundError,
    HandoffSecretError,
    HandoffValidationError,
    compute_content_hash,
    list_handoffs,
    parse_document,
    read_handoff,
    render_document,
    scan_secrets,
    validate_metadata,
    verify_content_hash,
    write_handoff,
)

BASE_COMMIT = "80837782b9dcf83ab3af9ee79cd5d19119f5f958"


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "sxag" / "evidence").mkdir(parents=True)
    (root / "sxag" / "evidence" / "proof.md").write_text("proof\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "note.md").write_text("note\n", encoding="utf-8")
    return root


@pytest.fixture()
def mem(tmp_path: Path) -> Path:
    root = tmp_path / "memory"
    root.mkdir()
    return root


def _fields(**overrides):
    data = {
        "project_id": "sentinelx",
        "sender": "agent-a",
        "recipient": "agent-b",
        "session_id": "session-2026-12-12",
        "task_ref": "SM-MVP-01",
        "base_commit": BASE_COMMIT,
        "status_summary": "Shared Memory MVP implemented.",
        "evidence_refs": ("sxag/evidence/proof.md",),
        "decision_refs": ("DEC-02", "C26"),
        "additional_refs": ("docs/note.md",),
        "work_done": ("module written", "tests written"),
        "work_remaining": ("independent review",),
        "attention_points": ("secret detection is heuristic",),
        "created_at_utc": "2026-12-12T10:00:00Z",
    }
    data.update(overrides)
    return data


def _write(repo: Path, mem: Path, **overrides) -> Handoff:
    return write_handoff(memory_root=mem, repo_root=repo, **_fields(**overrides))


def _read(handoff: Handoff, repo: Path, mem: Path, **_overrides) -> Handoff:
    return read_handoff(handoff.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)


def _document(handoff: Handoff) -> str:
    return handoff.path.read_text(encoding="utf-8")


def _rewrite(handoff: Handoff, text: str) -> None:
    handoff.path.write_text(text, encoding="utf-8")


# ------------------------------------------------------------------ CA-01


def test_ca01_write_then_read_roundtrip(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)

    assert handoff.path == mem / "sentinelx" / ("%s.md" % handoff.handoff_id)
    assert handoff.path.is_file()
    assert uuid.UUID(handoff.handoff_id).version == 4

    loaded = _read(handoff, repo, mem)
    assert loaded.handoff_id == handoff.handoff_id
    assert loaded.project_id == "sentinelx"
    assert loaded.sender == "agent-a"
    assert loaded.recipient == "agent-b"
    assert loaded.session_id == "session-2026-12-12"
    assert loaded.task_ref == "SM-MVP-01"
    assert loaded.base_commit == BASE_COMMIT
    assert loaded.created_at_utc == "2026-12-12T10:00:00Z"
    assert loaded.evidence_refs == ("sxag/evidence/proof.md",)
    assert loaded.decision_refs == ("DEC-02", "C26")
    assert loaded.state == "OPEN"
    assert loaded.supersedes is None
    assert loaded.superseded_by is None
    assert loaded.content_sha256 == handoff.content_sha256
    assert "Shared Memory MVP implemented." in loaded.body
    assert "module written" in loaded.body
    assert "independent review" in loaded.body
    assert "secret detection is heuristic" in loaded.body
    assert loaded.body == handoff.body


def test_ca01_document_is_markdown_with_strict_json(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    text = _document(handoff)
    assert text.startswith("# SentinelX handoff %s\n\n" % handoff.handoff_id)
    assert "Non-normative" in text
    metadata, body = parse_document(text.encode("utf-8"))
    assert metadata["handoff_id"] == handoff.handoff_id
    assert body.endswith("\n")
    assert text.count(BEGIN_MARKER) == 1
    assert text.count(END_MARKER) == 1


# ------------------------------------------------------------------ CA-02


def _document_with(repo: Path, mem: Path, transform) -> Handoff:
    handoff = _write(repo, mem)
    text = _document(handoff)
    _rewrite(handoff, transform(text))
    return handoff


def test_ca02_missing_field_is_rejected(repo: Path, mem: Path) -> None:
    handoff = _document_with(
        repo, mem, lambda t: t.replace('  "session_id": "session-2026-12-12",\n', "")
    )
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "metadata.missing_field"


def test_ca02_missing_field_in_write_is_rejected(repo: Path, mem: Path) -> None:
    fields = _fields()
    del fields["status_summary"]
    with pytest.raises(TypeError):
        write_handoff(memory_root=mem, repo_root=repo, **fields)


def test_ca02_duplicate_key_is_rejected(repo: Path, mem: Path) -> None:
    handoff = _document_with(
        repo,
        mem,
        lambda t: t.replace(
            '  "sender": "agent-a",',
            '  "sender": "agent-a",\n  "sender": "agent-a",',
            1,
        ),
    )
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "metadata.duplicate_key"


def test_ca02_unknown_field_is_rejected(repo: Path, mem: Path) -> None:
    handoff = _document_with(
        repo,
        mem,
        lambda t: t.replace(
            '  "schema_version": "1",',
            '  "schema_version": "1",\n  "extra_field": "x",',
            1,
        ),
    )
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "metadata.unknown_field"


def test_ca02_wrong_type_is_rejected(repo: Path, mem: Path) -> None:
    handoff = _document_with(repo, mem, lambda t: t.replace('"task_ref": "SM-MVP-01"', '"task_ref": 42'))
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "metadata.invalid_type"


def test_ca02_bool_is_not_a_string(repo: Path, mem: Path) -> None:
    handoff = _document_with(repo, mem, lambda t: t.replace('"state": "OPEN"', '"state": true'))
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "metadata.invalid_state"


def test_ca02_list_type_is_rejected(repo: Path, mem: Path) -> None:
    handoff = _document_with(
        repo,
        mem,
        lambda t: t.replace(
            '"work_done": [\n    "module written",\n    "tests written"\n  ],',
            '"work_done": "module written",',
        ),
    )
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "metadata.invalid_type"


def test_ca02_invalid_write_values_are_rejected(repo: Path, mem: Path) -> None:
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, base_commit="not-a-sha")
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, created_at_utc="2026-12-12 10:00:00")
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, state="PENDING")
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, task_ref=" padded ")
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, decision_refs=("dec 02",))
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, evidence_refs=("sxag/evidence/missing.md",))


def test_ca02_validator_rejects_non_object_metadata(repo: Path) -> None:
    with pytest.raises(HandoffValidationError):
        validate_metadata([], repo_root=repo)


# ------------------------------------------------------------------ CA-03


@pytest.mark.parametrize(
    "secret",
    [
        "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8",
        "github_pat_" + "a" * 30,
        "AKIA" + "ABCDEFGHIJKLMNOP",
        "AIza" + "a" * 35,
        "xoxb-1234567890-abcdefghij",
        "sk_live_" + "a1B2c3D4e5F6g7H8i9J0",
        "sk-" + "a1B2c3D4e5F6g7H8i9J0K1l2",
        "authorization: Bearer abcdefgh12345678",
        "password=SuperSecret123",
        "API_KEY=abcdef123456",
        "token: 0123456789abcdef",
        "-----BEGIN RSA PRIVATE KEY-----",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop",
    ],
)
def test_ca03_known_secret_formats_are_detected(secret: str) -> None:
    with pytest.raises(HandoffSecretError) as excinfo:
        scan_secrets("value: %s" % secret, "status_summary")
    assert excinfo.value.code == "secret.like_value"


def test_ca03_secret_in_write_is_refused_without_leaking(repo: Path, mem: Path) -> None:
    value = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
    with pytest.raises(HandoffSecretError) as excinfo:
        _write(repo, mem, status_summary="token is %s" % value)
    message = str(excinfo.value)
    assert value not in message
    assert "ghp_" not in message
    created = mem / "sentinelx"
    assert not created.exists() or not list(created.glob("*.md"))


@pytest.mark.parametrize(
    "legitimate",
    [
        BASE_COMMIT,
        "8083778",
        "a3f5c9d1e2b4a6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2c4d6e8f0a2b4c6",
        "f47ac10b-58cc-4372-a567-0e02b2c3d479",
        "commit 8083778 touched sxag/memory/handoff.py",
        "sha256:a3f5c9d1e2b4a6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2c4d6e8f0a2b4c6",
    ],
)
def test_ca03_sha_and_uuid_are_not_false_positives(legitimate: str) -> None:
    scan_secrets(legitimate, "status_summary")


def test_ca03_write_accepts_sha_and_uuid_text(repo: Path, mem: Path) -> None:
    handoff = _write(
        repo,
        mem,
        status_summary=(
            "Base %s, evidence sha256 %s, handoff %s."
            % (BASE_COMMIT, "b" * 64, "f47ac10b-58cc-4372-a567-0e02b2c3d479")
        ),
    )
    assert _read(handoff, repo, mem).handoff_id == handoff.handoff_id


# ------------------------------------------------------------------ CA-04


def test_ca04_body_tampering_is_detected(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    _rewrite(handoff, _document(handoff) + "tampered\n")
    with pytest.raises(HandoffIntegrityError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "integrity.mismatch"


def test_ca04_metadata_tampering_is_detected(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    _rewrite(
        handoff,
        _document(handoff).replace(
            '"status_summary": "Shared Memory MVP implemented."',
            '"status_summary": "Changed after creation."',
        ),
    )
    with pytest.raises(HandoffIntegrityError):
        _read(handoff, repo, mem)


def test_ca04_hash_covers_metadata_and_body(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    metadata, body = parse_document(_document(handoff).encode("utf-8"))
    assert metadata["content_sha256"] == handoff.content_sha256
    verify_content_hash(metadata, body.encode("utf-8"))

    other_metadata = dict(metadata)
    other_metadata["sender"] = "someone-else"
    assert compute_content_hash(other_metadata, body.encode("utf-8")) != handoff.content_sha256
    assert compute_content_hash(metadata, body.encode("utf-8") + b"x") != handoff.content_sha256
    with pytest.raises(HandoffIntegrityError):
        verify_content_hash(other_metadata, body.encode("utf-8"))


def test_ca04_hash_domain_is_distinct() -> None:
    from sxag.memory.validator import DOMAIN

    assert DOMAIN == b"SENTINELX-HANDOFF-V1"


def test_ca04_duplicate_markers_are_rejected(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    _rewrite(handoff, _document(handoff) + BEGIN_MARKER + "\n")
    with pytest.raises(HandoffValidationError) as excinfo:
        _read(handoff, repo, mem)
    assert excinfo.value.code == "document.invalid"


# ------------------------------------------------------------------ CA-05


def test_ca05_projects_are_isolated(repo: Path, mem: Path) -> None:
    first = _write(repo, mem)
    second = _write(repo, mem, project_id="other-project")

    assert first.path.parent.name == "sentinelx"
    assert second.path.parent.name == "other-project"
    assert read_handoff(first.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert read_handoff(
        second.handoff_id, project_id="other-project", memory_root=mem, repo_root=repo
    )

    ids = [entry.handoff_id for entry in list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)]
    assert ids == [first.handoff_id]

    with pytest.raises(HandoffNotFoundError):
        read_handoff(second.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)
    with pytest.raises(HandoffNotFoundError):
        list_handoffs(project_id="unknown-project", memory_root=mem, repo_root=repo)


# ------------------------------------------------------------------ CA-06


def test_ca06_concurrent_distinct_writes_do_not_collide(repo: Path, mem: Path) -> None:
    def create(index: int) -> Handoff:
        return _write(repo, mem, session_id="session-%d" % index)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(create, range(16)))

    ids = {entry.handoff_id for entry in results}
    assert len(ids) == 16
    files = sorted((mem / "sentinelx").glob("*.md"))
    assert len(files) == 16
    assert {entry.handoff_id for entry in list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)} == ids


def test_ca06_concurrent_same_id_has_one_winner(repo: Path, mem: Path) -> None:
    identifier = str(uuid.uuid4())

    def create(_: int) -> str:
        try:
            _write(repo, mem, handoff_id=identifier)
            return "written"
        except HandoffExistsError:
            return "exists"

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(create, range(6)))

    assert outcomes.count("written") == 1
    assert outcomes.count("exists") == 5
    assert len(list((mem / "sentinelx").glob("*.md"))) == 1


# ------------------------------------------------------------------ CA-07


def test_ca07_existing_handoff_is_never_rewritten(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    before = handoff.path.read_bytes()
    with pytest.raises(HandoffExistsError):
        _write(repo, mem, handoff_id=handoff.handoff_id, status_summary="rewritten")
    assert handoff.path.read_bytes() == before


def test_ca07_replacement_is_detected(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    replacement = _write(repo, mem, supersedes=original.handoff_id, status_summary="Replacement.")

    assert replacement.supersedes == original.handoff_id
    assert replacement.handoff_id != original.handoff_id
    assert _read(original, repo, mem).superseded_by == replacement.handoff_id
    assert _read(replacement, repo, mem).superseded_by is None

    entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert {entry.handoff_id for entry in entries} == {original.handoff_id, replacement.handoff_id}
    current = list_handoffs(
        project_id="sentinelx",
        include_superseded=False,
        memory_root=mem,
        repo_root=repo,
    )
    assert [entry.handoff_id for entry in current] == [replacement.handoff_id]
    assert original.path.is_file()


def test_ca07_supersedes_must_exist(repo: Path, mem: Path) -> None:
    with pytest.raises(HandoffNotFoundError):
        _write(repo, mem, supersedes=str(uuid.uuid4()))


def test_ca07_self_supersede_is_rejected(repo: Path, mem: Path) -> None:
    identifier = str(uuid.uuid4())
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, handoff_id=identifier, supersedes=identifier)


# ------------------------------------------------------------------ CA-08


def test_ca08_no_network_daemon_or_service_imports() -> None:
    forbidden = {
        "socket",
        "ssl",
        "http",
        "urllib",
        "requests",
        "httpx",
        "subprocess",
        "sqlite3",
        "asyncio",
        "threading",
        "multiprocessing",
        "opencode",
    }
    for path in (REPO / "sxag" / "memory" / "handoff.py", REPO / "sxag" / "memory" / "validator.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.add(node.module.split(".")[0])
        assert not imported & forbidden, (path.name, sorted(imported & forbidden))


def test_ca08_works_without_opencode(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    assert _read(handoff, repo, mem).handoff_id == handoff.handoff_id
    assert not (mem / "sentinelx" / "opencode.json").exists()


# ------------------------------------------------------------------ CA-09


@pytest.mark.parametrize(
    "project_id",
    ["../escape", "/absolute", "a/b", "a\\\\b", "..", ".", "Upper", "a" * 65, "a..b"],
)
def test_ca09_invalid_project_ids_are_rejected(repo: Path, mem: Path, project_id: str) -> None:
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, project_id=project_id)
    with pytest.raises(HandoffValidationError):
        list_handoffs(project_id=project_id, memory_root=mem, repo_root=repo)


@pytest.mark.parametrize(
    "handoff_id",
    ["../escape", "/etc/passwd", "..", str(uuid.uuid1()), ""],
)
def test_ca09_invalid_handoff_ids_are_rejected(repo: Path, mem: Path, handoff_id: str) -> None:
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, handoff_id=handoff_id)
    with pytest.raises(HandoffValidationError):
        read_handoff(handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)


@pytest.mark.parametrize(
    "reference",
    ["../outside.md", "/etc/passwd", "sxag/../../outside.md", "C:/Windows/x", "docs/./note.md", "docs//note.md", ""],
)
def test_ca09_evidence_reference_traversal_is_rejected(
    repo: Path, mem: Path, reference: str
) -> None:
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, evidence_refs=(reference,))


def test_ca09_repository_escape_by_reference_is_rejected(tmp_path: Path, repo: Path, mem: Path) -> None:
    outside = tmp_path / "outside.md"
    outside.write_text("secret proof\n", encoding="utf-8")
    link = repo / "sxag" / "evidence" / "link.md"
    link.symlink_to(outside)
    with pytest.raises(HandoffValidationError) as excinfo:
        _write(repo, mem, evidence_refs=("sxag/evidence/link.md",))
    assert excinfo.value.code == "reference.outside_repo"


def test_ca09_symlinked_project_directory_is_refused(tmp_path: Path, repo: Path, mem: Path) -> None:
    outside = tmp_path / "outside-project"
    outside.mkdir()
    (mem / "sentinelx").symlink_to(outside, target_is_directory=True)
    with pytest.raises(HandoffValidationError) as excinfo:
        _write(repo, mem)
    assert excinfo.value.code == "path.outside_memory_root"
    assert not list(outside.glob("*.md"))


def test_ca09_symlinked_handoff_file_is_refused(tmp_path: Path, repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    target = tmp_path / "elsewhere.md"
    target.write_text("x\n", encoding="utf-8")
    handoff.path.unlink()
    identifier = handoff.handoff_id
    (mem / "sentinelx" / ("%s.md" % identifier)).symlink_to(target)
    with pytest.raises(HandoffValidationError) as excinfo:
        read_handoff(identifier, project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert excinfo.value.code == "path.symlink_refused"


def test_ca09_missing_memory_root_is_refused(tmp_path: Path, repo: Path) -> None:
    missing = tmp_path / "nope"
    with pytest.raises(HandoffNotFoundError):
        write_handoff(memory_root=missing, repo_root=repo, **_fields())


# ------------------------------------------------------------------ CA-10


def test_ca10_commit_reference_is_validated(repo: Path, mem: Path) -> None:
    for bad in ("808377", "8083778z", "ABCDEF1", "80837782b9dcf83ab3af9ee79cd5d19119f5f9588"):
        with pytest.raises(HandoffValidationError):
            _write(repo, mem, base_commit=bad)
    _write(repo, mem, base_commit="8083778")


def test_ca10_evidence_reference_must_exist(repo: Path, mem: Path) -> None:
    with pytest.raises(HandoffValidationError) as excinfo:
        _write(repo, mem, evidence_refs=("sxag/evidence/absent.md",))
    assert excinfo.value.code == "reference.missing"


def test_ca10_additional_reference_stays_in_repository(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem, additional_refs=("docs/note.md", "docs/future.md"))
    assert _read(handoff, repo, mem).additional_refs == ("docs/note.md", "docs/future.md")
    with pytest.raises(HandoffValidationError):
        _write(repo, mem, additional_refs=("../outside.md",))


# ------------------------------------------------------------ CA-02 filters


def test_list_filters_recipient_task_and_state(repo: Path, mem: Path) -> None:
    _write(repo, mem, recipient="agent-b", task_ref="SM-MVP-01", state="OPEN")
    _write(repo, mem, recipient="agent-c", task_ref="SM-MVP-01", state="CLOSED")
    _write(repo, mem, recipient="agent-b", task_ref="OTHER", state="OPEN")

    by_recipient = list_handoffs(project_id="sentinelx", recipient="agent-b", memory_root=mem, repo_root=repo)
    assert len(by_recipient) == 2
    by_task = list_handoffs(project_id="sentinelx", task_ref="OTHER", memory_root=mem, repo_root=repo)
    assert len(by_task) == 1
    closed = list_handoffs(project_id="sentinelx", state="CLOSED", memory_root=mem, repo_root=repo)
    assert len(closed) == 1 and closed[0].recipient == "agent-c"
    combined = list_handoffs(
        project_id="sentinelx",
        recipient="agent-b",
        task_ref="SM-MVP-01",
        state="OPEN",
        memory_root=mem,
        repo_root=repo,
    )
    assert len(combined) == 1


def test_invalid_state_filter_is_rejected(repo: Path, mem: Path) -> None:
    _write(repo, mem)
    with pytest.raises(HandoffValidationError):
        list_handoffs(project_id="sentinelx", state="PENDING", memory_root=mem, repo_root=repo)


def test_invalid_entry_in_listing_is_refused(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    _rewrite(handoff, _document(handoff).replace('"state": "OPEN"', '"state": "BROKEN"'))
    with pytest.raises(HandoffValidationError):
        list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)


def test_non_handoff_file_names_are_ignored(repo: Path, mem: Path) -> None:
    handoff = _write(repo, mem)
    (handoff.path.parent / "README.md").write_text("# notes\n", encoding="utf-8")
    entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert [entry.handoff_id for entry in entries] == [handoff.handoff_id]


# ------------------------------------------------- C1 creation du memory root


def _default_root(tmp_path: Path) -> Path:
    parent = tmp_path / "pkg" / "sxag" / "memory"
    parent.mkdir(parents=True)
    return parent / "handoffs"


def test_c1_default_root_is_created_on_first_write(
    repo: Path, tmp_path: Path, monkeypatch
) -> None:
    default = _default_root(tmp_path)
    monkeypatch.setattr(handoff_module, "DEFAULT_MEMORY_ROOT", default)
    assert not default.exists()

    handoff = write_handoff(**_fields(), repo_root=repo)

    assert default.is_dir()
    assert handoff.path == default / "sentinelx" / ("%s.md" % handoff.handoff_id)
    assert read_handoff(handoff.handoff_id, project_id="sentinelx", repo_root=repo).handoff_id == (
        handoff.handoff_id
    )
    entries = list_handoffs(project_id="sentinelx", repo_root=repo)
    assert [entry.handoff_id for entry in entries] == [handoff.handoff_id]


def test_c1_default_root_absent_read_is_not_found(
    repo: Path, tmp_path: Path, monkeypatch
) -> None:
    default = _default_root(tmp_path)
    monkeypatch.setattr(handoff_module, "DEFAULT_MEMORY_ROOT", default)

    with pytest.raises(HandoffNotFoundError):
        read_handoff(str(uuid.uuid4()), project_id="sentinelx", repo_root=repo)
    with pytest.raises(HandoffNotFoundError):
        list_handoffs(project_id="sentinelx", repo_root=repo)
    assert not default.exists()


def test_c1_default_root_symlink_is_refused(
    repo: Path, tmp_path: Path, monkeypatch
) -> None:
    default = _default_root(tmp_path)
    outside = tmp_path / "outside-root"
    outside.mkdir()
    default.symlink_to(outside, target_is_directory=True)
    monkeypatch.setattr(handoff_module, "DEFAULT_MEMORY_ROOT", default)

    with pytest.raises(HandoffValidationError) as excinfo:
        write_handoff(**_fields(), repo_root=repo)
    assert excinfo.value.code == "path.symlink_refused"
    assert not list(outside.iterdir())


def test_c1_default_root_file_is_refused(repo: Path, tmp_path: Path, monkeypatch) -> None:
    default = _default_root(tmp_path)
    default.write_text("not a directory\n", encoding="utf-8")
    monkeypatch.setattr(handoff_module, "DEFAULT_MEMORY_ROOT", default)

    with pytest.raises(HandoffValidationError) as excinfo:
        write_handoff(**_fields(), repo_root=repo)
    assert excinfo.value.code == "path.invalid_root"
    assert default.is_file()


def test_c1_custom_root_is_never_created(repo: Path, tmp_path: Path) -> None:
    missing = tmp_path / "custom-memory"
    with pytest.raises(HandoffNotFoundError):
        write_handoff(**_fields(), memory_root=missing, repo_root=repo)
    assert not missing.exists()


def test_c1_default_root_constant_layout() -> None:
    assert handoff_module.DEFAULT_MEMORY_ROOT.name == "handoffs"
    assert handoff_module.DEFAULT_MEMORY_ROOT.parent == Path(
        handoff_module.__file__
    ).resolve().parent


# ------------------------------------------------ C2 ambiguite de remplacement


def test_c2_second_replacement_is_refused(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    first = _write(repo, mem, supersedes=original.handoff_id)
    original_bytes = original.path.read_bytes()

    with pytest.raises(HandoffValidationError) as excinfo:
        _write(repo, mem, supersedes=original.handoff_id, status_summary="Second successor.")
    assert excinfo.value.code == "replacement.conflict"
    assert original.path.read_bytes() == original_bytes
    assert sorted(path.name for path in (mem / "sentinelx").glob("*.md")) == sorted(
        ["%s.md" % original.handoff_id, "%s.md" % first.handoff_id]
    )
    assert _read(original, repo, mem).superseded_by == first.handoff_id


def test_c2_two_successor_documents_are_refused_on_read(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    first = _write(repo, mem, supersedes=original.handoff_id)
    metadata, body = parse_document(first.path.read_bytes())
    forged = dict(metadata)
    forged["handoff_id"] = str(uuid.uuid4())
    forged["content_sha256"] = "0" * 64
    forged["content_sha256"] = compute_content_hash(forged, body.encode("utf-8"))
    forged_path = mem / "sentinelx" / ("%s.md" % forged["handoff_id"])
    forged_path.write_text(render_document(forged, body), encoding="utf-8")

    with pytest.raises(HandoffValidationError) as excinfo:
        list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert excinfo.value.code == "replacement.conflict"
    with pytest.raises(HandoffValidationError):
        read_handoff(original.handoff_id, project_id="sentinelx", memory_root=mem, repo_root=repo)


# ---------------------------------------------- C3 concurrence inter-processus


_CHILD = r"""
import sys

sys.path.insert(0, sys.argv[1])
from sxag.memory import HandoffExistsError, write_handoff

repo, mem, identifier, index = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
try:
    write_handoff(
        project_id="sentinelx",
        sender="proc-%s" % index,
        recipient="agent-b",
        session_id="session-%s" % index,
        task_ref="SM-MVP-01",
        base_commit="8083778",
        status_summary="Created by process %s." % index,
        evidence_refs=("sxag/evidence/proof.md",),
        created_at_utc="2026-12-12T10:00:00Z",
        handoff_id=identifier or None,
        memory_root=mem,
        repo_root=repo,
    )
except HandoffExistsError:
    print("exists")
else:
    print("written")
"""


def _spawn(repo: Path, mem: Path, identifier: str, index: int) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-c", _CHILD, str(REPO), str(repo), str(mem), identifier, str(index)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _outcomes(processes) -> list[str]:
    results = []
    for process in processes:
        out, err = process.communicate(timeout=120)
        assert process.returncode == 0, err
        results.append(out.strip())
    return results


def test_c3_processes_with_distinct_ids_do_not_collide(repo: Path, mem: Path) -> None:
    mem.mkdir(exist_ok=True)
    processes = [_spawn(repo, mem, "", index) for index in range(8)]
    outcomes = _outcomes(processes)

    assert outcomes == ["written"] * 8
    files = sorted((mem / "sentinelx").glob("*.md"))
    assert len(files) == 8
    entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert len(entries) == 8
    assert len({entry.handoff_id for entry in entries}) == 8


def test_c3_processes_with_same_id_have_one_winner(repo: Path, mem: Path) -> None:
    mem.mkdir(exist_ok=True)
    identifier = str(uuid.uuid4())
    processes = [_spawn(repo, mem, identifier, index) for index in range(6)]
    outcomes = _outcomes(processes)

    assert outcomes.count("written") == 1
    assert outcomes.count("exists") == 5
    contents = sorted(path.name for path in (mem / "sentinelx").iterdir())
    assert contents == ["%s.md" % identifier]
    assert read_handoff(
        identifier, project_id="sentinelx", memory_root=mem, repo_root=repo
    ).handoff_id == identifier


# --------------------------------------- C2 verrou exclusif de remplacement


_REPLACE_CHILD = r"""
import sys

sys.path.insert(0, sys.argv[1])
from sxag.memory import HandoffValidationError, write_handoff

repo, mem, supersedes, index = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
try:
    write_handoff(
        project_id="sentinelx",
        sender="proc-%s" % index,
        recipient="agent-b",
        session_id="session-%s" % index,
        task_ref="SM-MVP-01",
        base_commit="8083778",
        status_summary="Replacement by process %s." % index,
        evidence_refs=("sxag/evidence/proof.md",),
        created_at_utc="2026-12-12T10:00:00Z",
        supersedes=supersedes,
        memory_root=mem,
        repo_root=repo,
    )
except HandoffValidationError as exc:
    print(exc.code)
else:
    print("written")
"""


def _spawn_replacement(repo: Path, mem: Path, supersedes: str, index: int) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-c", _REPLACE_CHILD, str(REPO), str(repo), str(mem), supersedes, str(index)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _locks(mem: Path) -> list[Path]:
    return sorted((mem / "sentinelx").glob("*.replace.lock"))


def test_c2_simultaneous_replacements_have_one_winner(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    original_bytes = original.path.read_bytes()

    processes = [_spawn_replacement(repo, mem, original.handoff_id, index) for index in range(2)]
    outcomes = sorted(_outcomes(processes))

    assert outcomes == ["replacement.conflict", "written"]
    files = sorted((mem / "sentinelx").glob("*.md"))
    assert len(files) == 2
    assert original.path.read_bytes() == original_bytes
    assert _locks(mem) == []

    entries = list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    assert len(entries) == 2
    successor = [entry for entry in entries if entry.supersedes == original.handoff_id]
    assert len(successor) == 1
    assert _read(original, repo, mem).superseded_by == successor[0].handoff_id
    assert _read(successor[0], repo, mem).handoff_id == successor[0].handoff_id


def test_c2_stale_lock_is_refused_and_kept(
    repo: Path, mem: Path, monkeypatch
) -> None:
    monkeypatch.setattr(handoff_module, "LOCK_WAIT_SECONDS", 0.2)
    original = _write(repo, mem)
    lock = mem / "sentinelx" / (".%s.replace.lock" % original.handoff_id)
    lock.write_text("pid=1\n", encoding="ascii")

    with pytest.raises(HandoffValidationError) as excinfo:
        _write(repo, mem, supersedes=original.handoff_id)
    assert excinfo.value.code == "replacement.locked"
    assert lock.is_file()
    assert _locks(mem) == [lock]
    assert _read(original, repo, mem).superseded_by is None
    assert len(list((mem / "sentinelx").glob("*.md"))) == 1


def test_c2_lock_is_released_after_normal_replacement(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    _write(repo, mem, supersedes=original.handoff_id)
    assert _locks(mem) == []
    assert sorted(path.name for path in (mem / "sentinelx").iterdir()) == sorted(
        "%s.md" % entry.handoff_id
        for entry in list_handoffs(project_id="sentinelx", memory_root=mem, repo_root=repo)
    )


def test_c2_lock_is_released_when_creation_fails(repo: Path, mem: Path) -> None:
    original = _write(repo, mem)
    taken = _write(repo, mem)
    with pytest.raises(HandoffExistsError):
        _write(repo, mem, supersedes=original.handoff_id, handoff_id=taken.handoff_id)
    assert _locks(mem) == []
    assert _read(original, repo, mem).superseded_by is None
    assert len(list((mem / "sentinelx").glob("*.md"))) == 2

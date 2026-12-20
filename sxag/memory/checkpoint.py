"""sxag/memory/checkpoint.py — checkpoints operationnels des agents (SM-CP-01).

Un checkpoint est un handoff v1 porte par une convention stricte. Aucun champ
de metadonnees n'est ajoute : `schema-v1.toml` reste inchange.

Convention :

- `task_ref` = ``CP/<tache>`` ;
- `status_summary` = lignes fixes ``Stage:``, ``Objective:``, ``State:`` puis,
  seulement si des commits sont declares, ``Commits:`` (liste triee a l'ecrit) ;
- `work_done` = progression, plus des entrees ``Test: <commande> => <resultat>`` ;
- `work_remaining` = exactement une entree : la prochaine action ;
- `attention_points` = risques prefixes ``Risk: ``, plus exactement une entree
  ``Local changes:`` et exactement une entree ``Preservation:`` ;
- `additional_refs` = fichiers et composants concernes (relatifs au depot) ;
- `evidence_refs` = preuves presentes dans le depot ;
- `base_commit` = dernier commit declare (tete du travail).

Un checkpoint est immuable et chaine par `supersedes` : un nouveau checkpoint
remplace le precedent. Le dernier checkpoint est la tete de la chaine lineaire.

La memoire ne sauvegarde jamais le code. ``preservation`` declare ce qui est
reellement preserve : rien, le workspace local seulement, Git local, ou Git
pousse. Ces declarations ne sont pas verifiees automatiquement.

Aucune dependance hors bibliotheque standard. Aucun daemon ni minuteur.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from .handoff import (
    DEFAULT_MEMORY_ROOT,
    Handoff,
    list_handoffs,
    read_handoff,
    write_handoff,
)
from .validator import (
    HandoffNotFoundError,
    HandoffValidationError,
    project_dir,
    resolve_memory_root,
    validate_commit,
)

CHECKPOINT_TASK_PREFIX = "CP/"
STAGES = ("START", "STEP", "RISK", "HANDOVER", "END")
PRESERVATIONS = ("none", "local-only", "committed", "committed-and-pushed")

STAGE_LINE = "Stage: "
OBJECTIVE_LINE = "Objective: "
STATE_LINE = "State: "
COMMITS_LINE = "Commits: "
RISK_PREFIX = "Risk: "
LOCAL_PREFIX = "Local changes: "
PRESERVATION_PREFIX = "Preservation: "
TEST_PREFIX = "Test: "
TEST_SEPARATOR = " => "

TASK_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
MAX_SUMMARY_LENGTH = 4000
MAX_LINE_LENGTH = 1000

# Verrou de creation initiale : attente bornee, jamais de suppression
# automatique d'un verrou dont l'appartenance n'est pas etablie.
CREATE_LOCK_PREFIX = ".cp-"
CREATE_LOCK_SUFFIX = ".create.lock"
CREATE_LOCK_WAIT_SECONDS = 5.0
CREATE_LOCK_POLL_SECONDS = 0.02

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)

__all__ = [
    "CHECKPOINT_TASK_PREFIX",
    "PRESERVATIONS",
    "STAGES",
    "Checkpoint",
    "checkpoint_task_ref",
    "create_lock_path",
    "is_checkpoint",
    "latest_checkpoint",
    "list_checkpoints",
    "read_checkpoint",
    "resume_brief",
    "write_checkpoint",
    "write_handover",
]


@dataclass(frozen=True)
class Checkpoint:
    """Vue typée d'un checkpoint. Les collections sont des tuples immuables."""

    handoff_id: str
    task: str
    stage: str
    objective: str
    work_state: str
    progress: tuple[str, ...]
    tests: tuple[tuple[str, str], ...]
    risks: tuple[str, ...]
    files: tuple[str, ...]
    commits: tuple[str, ...]
    base_commit: str
    proofs: tuple[str, ...]
    local_changes: str
    preservation: str
    next_action: str
    sender: str
    recipient: str
    session_id: str
    created_at_utc: str
    supersedes: str | None
    superseded_by: str | None
    content_sha256: str
    path: Path
    handoff: Handoff


# ------------------------------------------------------------------ convention


def checkpoint_task_ref(task: str) -> str:
    """Construit et valide la reference de tache d'un checkpoint."""
    if type(task) is not str:
        raise HandoffValidationError(
            "checkpoint.invalid_task", "task must be a string"
        )
    if not TASK_RE.match(task):
        raise HandoffValidationError(
            "checkpoint.invalid_task",
            "task must match %s" % TASK_RE.pattern,
        )
    return CHECKPOINT_TASK_PREFIX + task


def is_checkpoint(handoff: Handoff) -> bool:
    """Vrai si la reference de tache suit la convention des checkpoints."""
    return handoff.task_ref.startswith(CHECKPOINT_TASK_PREFIX)


def _single_line(value: Any, field: str, *, max_length: int = MAX_LINE_LENGTH) -> str:
    if type(value) is not str:
        raise HandoffValidationError(
            "checkpoint.invalid_field", "%s must be a string" % field
        )
    if value == "" or value != value.strip():
        raise HandoffValidationError(
            "checkpoint.invalid_field",
            "%s must be non-empty without surrounding whitespace" % field,
        )
    if "\n" in value or "\r" in value:
        raise HandoffValidationError(
            "checkpoint.invalid_field", "%s must be a single line" % field
        )
    if len(value) > max_length:
        raise HandoffValidationError(
            "checkpoint.invalid_field", "%s exceeds %d characters" % (field, max_length)
        )
    return value


def _render_summary(
    stage: str, objective: str, work_state: str, commits: Sequence[str]
) -> str:
    text = "%s%s\n%s%s\n%s%s" % (
        STAGE_LINE,
        stage,
        OBJECTIVE_LINE,
        objective,
        STATE_LINE,
        work_state,
    )
    if commits:
        text += "\n%s%s" % (COMMITS_LINE, ", ".join(commits))
    if len(text) > MAX_SUMMARY_LENGTH:
        raise HandoffValidationError(
            "checkpoint.too_long",
            "checkpoint summary exceeds %d characters" % MAX_SUMMARY_LENGTH,
        )
    return text


# --------------------------------------------------------------------- lecture


def _parse_summary(
    handoff: Handoff,
) -> tuple[str, str, str, tuple[str, ...]]:
    lines = handoff.status_summary.split("\n")
    if len(lines) < 3:
        raise HandoffValidationError(
            "checkpoint.invalid_document", "checkpoint summary is incomplete"
        )
    if not lines[0].startswith(STAGE_LINE):
        raise HandoffValidationError(
            "checkpoint.invalid_document", "checkpoint summary has no stage line"
        )
    if not lines[1].startswith(OBJECTIVE_LINE):
        raise HandoffValidationError(
            "checkpoint.invalid_document", "checkpoint summary has no objective line"
        )
    if not lines[2].startswith(STATE_LINE):
        raise HandoffValidationError(
            "checkpoint.invalid_document", "checkpoint summary has no state line"
        )
    stage = lines[0][len(STAGE_LINE) :]
    objective = lines[1][len(OBJECTIVE_LINE) :]
    work_state = lines[2][len(STATE_LINE) :]
    if stage not in STAGES:
        raise HandoffValidationError(
            "checkpoint.invalid_stage",
            "checkpoint stage must be one of %s" % (", ".join(STAGES),),
        )
    extra = lines[3:]
    commits: tuple[str, ...] = ()
    if extra:
        if len(extra) != 1 or not extra[0].startswith(COMMITS_LINE):
            raise HandoffValidationError(
                "checkpoint.invalid_document", "unexpected line in checkpoint summary"
            )
        raw = extra[0][len(COMMITS_LINE) :]
        commits = tuple(part.strip() for part in raw.split(",") if part.strip())
        if not commits:
            raise HandoffValidationError(
                "checkpoint.invalid_document", "commit line is empty"
            )
        for commit in commits:
            validate_commit(commit)
        if commits[-1] != handoff.base_commit:
            raise HandoffValidationError(
                "checkpoint.invalid_document",
                "base_commit must be the last declared commit",
            )
    elif handoff.base_commit:
        commits = (handoff.base_commit,)
    return stage, objective, work_state, commits


def _parse_item(item: str, field: str) -> tuple[str, ...]:
    if item.startswith(TEST_PREFIX):
        payload = item[len(TEST_PREFIX) :]
        command, separator, result = payload.rpartition(TEST_SEPARATOR)
        if not separator or not command or not result:
            raise HandoffValidationError(
                "checkpoint.invalid_document",
                "%s contains a malformed test entry" % field,
            )
        return ("test", command, result)
    return ("text", item)


def _parse_checkpoint(handoff: Handoff) -> Checkpoint:
    if not is_checkpoint(handoff):
        raise HandoffValidationError(
            "checkpoint.invalid_task_ref",
            "handoff %s is not a checkpoint (task_ref must start with %r)"
            % (handoff.handoff_id, CHECKPOINT_TASK_PREFIX),
        )
    task = checkpoint_task_ref(handoff.task_ref[len(CHECKPOINT_TASK_PREFIX) :])
    stage, objective, work_state, commits = _parse_summary(handoff)

    progress: list[str] = []
    tests: list[tuple[str, str]] = []
    for item in handoff.work_done:
        parsed = _parse_item(item, "work_done")
        if parsed[0] == "test":
            tests.append((parsed[1], parsed[2]))
        else:
            progress.append(parsed[1])

    if len(handoff.work_remaining) != 1:
        raise HandoffValidationError(
            "checkpoint.invalid_document",
            "work_remaining must contain exactly one next action",
        )
    next_action = handoff.work_remaining[0]

    risks: list[str] = []
    local_changes: str | None = None
    preservation: str | None = None
    for item in handoff.attention_points:
        if item.startswith(RISK_PREFIX):
            risks.append(item[len(RISK_PREFIX) :])
        elif item.startswith(LOCAL_PREFIX):
            if local_changes is not None:
                raise HandoffValidationError(
                    "checkpoint.invalid_document",
                    "local changes are declared more than once",
                )
            local_changes = item[len(LOCAL_PREFIX) :]
        elif item.startswith(PRESERVATION_PREFIX):
            if preservation is not None:
                raise HandoffValidationError(
                    "checkpoint.invalid_document",
                    "preservation is declared more than once",
                )
            preservation = item[len(PRESERVATION_PREFIX) :]
        else:
            raise HandoffValidationError(
                "checkpoint.invalid_document",
                "unexpected attention entry in checkpoint",
            )
    if local_changes is None or preservation is None:
        raise HandoffValidationError(
            "checkpoint.invalid_document",
            "checkpoint must declare local changes and preservation",
        )
    if preservation not in PRESERVATIONS:
        raise HandoffValidationError(
            "checkpoint.invalid_preservation",
            "preservation must be one of %s" % (", ".join(PRESERVATIONS),),
        )

    return Checkpoint(
        handoff_id=handoff.handoff_id,
        task=task[len(CHECKPOINT_TASK_PREFIX) :],
        stage=stage,
        objective=objective,
        work_state=work_state,
        progress=tuple(progress),
        tests=tuple(tests),
        risks=tuple(risks),
        files=handoff.additional_refs,
        commits=commits,
        base_commit=handoff.base_commit,
        proofs=handoff.evidence_refs,
        local_changes=local_changes,
        preservation=preservation,
        next_action=next_action,
        sender=handoff.sender,
        recipient=handoff.recipient,
        session_id=handoff.session_id,
        created_at_utc=handoff.created_at_utc,
        supersedes=handoff.supersedes,
        superseded_by=handoff.superseded_by,
        content_sha256=handoff.content_sha256,
        path=handoff.path,
        handoff=handoff,
    )


def _build_chain(
    task: str,
    *,
    project_id: str,
    memory_root: Path | str | None,
    repo_root: Path | str | None,
) -> list[Handoff]:
    reference = checkpoint_task_ref(task)
    try:
        entries = list_handoffs(
            project_id=project_id,
            task_ref=reference,
            memory_root=memory_root,
            repo_root=repo_root,
        )
    except HandoffNotFoundError:
        return []
    if not entries:
        return []
    by_id = {entry.handoff_id: entry for entry in entries}
    roots = [entry.handoff_id for entry in entries if entry.supersedes is None]
    successors: dict[str, str] = {}
    for entry in entries:
        if entry.supersedes is None:
            continue
        if entry.supersedes not in by_id:
            raise HandoffValidationError(
                "checkpoint.invalid_chain",
                "checkpoint %s replaces a handoff outside its checkpoint chain"
                % entry.handoff_id,
            )
        successors[entry.supersedes] = entry.handoff_id
    if not roots:
        raise HandoffValidationError(
            "checkpoint.invalid_chain", "checkpoint chain has no first checkpoint"
        )
    if len(roots) > 1:
        raise HandoffValidationError(
            "checkpoint.ambiguous_head",
            "several checkpoints start a chain for this task; the history is ambiguous",
        )
    ordered: list[Handoff] = []
    current: str | None = roots[0]
    seen: set[str] = set()
    while current is not None:
        if current in seen:  # pragma: no cover - impossible sans corruption
            raise HandoffValidationError(
                "checkpoint.invalid_chain", "checkpoint chain contains a cycle"
            )
        seen.add(current)
        ordered.append(by_id[current])
        current = successors.get(current)
    if len(ordered) != len(entries):
        raise HandoffValidationError(
            "checkpoint.ambiguous_head", "checkpoint chain is not linear"
        )
    return ordered


def list_checkpoints(
    task: str,
    *,
    project_id: str,
    memory_root: Path | str | None = None,
    repo_root: Path | str | None = None,
) -> list[Checkpoint]:
    """Historique complet d'une tache, du premier checkpoint a la tete."""
    return [
        _parse_checkpoint(entry)
        for entry in _build_chain(
            task, project_id=project_id, memory_root=memory_root, repo_root=repo_root
        )
    ]


def latest_checkpoint(
    task: str,
    *,
    project_id: str,
    memory_root: Path | str | None = None,
    repo_root: Path | str | None = None,
) -> Checkpoint | None:
    """Dernier checkpoint de la tache, ou None si aucun checkpoint n'existe."""
    chain = list_checkpoints(
        task, project_id=project_id, memory_root=memory_root, repo_root=repo_root
    )
    return chain[-1] if chain else None


def read_checkpoint(
    handoff_id: str,
    *,
    project_id: str,
    memory_root: Path | str | None = None,
    repo_root: Path | str | None = None,
) -> Checkpoint:
    """Lit un checkpoint par identifiant et verifie sa convention."""
    handoff = read_handoff(
        handoff_id,
        project_id=project_id,
        memory_root=memory_root,
        repo_root=repo_root,
    )
    return _parse_checkpoint(handoff)


# --------------------------------------------------------------------- ecriture


def _check_preservation(
    local_changes: str, preservation: str, commits: Sequence[str]
) -> None:
    if preservation not in PRESERVATIONS:
        raise HandoffValidationError(
            "checkpoint.invalid_preservation",
            "preservation must be one of %s" % (", ".join(PRESERVATIONS),),
        )
    has_local = local_changes != "none"
    if has_local and preservation != "local-only":
        raise HandoffValidationError(
            "checkpoint.inconsistent_preservation",
            "uncommitted local changes must be declared with preservation='local-only'; "
            "a checkpoint never claims that unpreserved code is recoverable",
        )
    if not has_local and preservation == "local-only":
        raise HandoffValidationError(
            "checkpoint.inconsistent_preservation",
            "preservation='local-only' requires declared local changes",
        )
    if preservation in ("committed", "committed-and-pushed") and not commits:
        raise HandoffValidationError(
            "checkpoint.inconsistent_preservation",
            "preservation=%r requires at least one declared commit" % preservation,
        )
    if preservation == "none" and commits:
        raise HandoffValidationError(
            "checkpoint.inconsistent_preservation",
            "declared commits require preservation='committed' or 'committed-and-pushed'",
        )


# ------------------------------------------------------------------- verrou START


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _project_path(project_id: str, memory_root: Path | str | None) -> Path:
    """Repertoire projet, avec les memes regles de resolution que l'ecriture."""
    if memory_root is None:
        root = resolve_memory_root(DEFAULT_MEMORY_ROOT, create=True)
        if root.parent != Path(DEFAULT_MEMORY_ROOT).resolve().parent:
            raise HandoffValidationError(
                "path.outside_memory_root",
                "default memory root escapes the memory module directory",
            )
    else:
        root = resolve_memory_root(memory_root)
    return project_dir(root, project_id, create=True)


def _lock_name(task_ref: str) -> str:
    """Nom deterministe et sur : la tache n'apparait jamais brute dans un nom."""
    digest = hashlib.sha256(task_ref.encode("utf-8")).hexdigest()[:32]
    return "%s%s%s" % (CREATE_LOCK_PREFIX, digest, CREATE_LOCK_SUFFIX)


def _lock_path_in(project: Path, task_ref: str) -> Path:
    candidate = project / _lock_name(task_ref)
    if candidate.is_symlink():
        raise HandoffValidationError(
            "path.symlink_refused", "creation lock must not be a symbolic link"
        )
    if candidate.resolve(strict=False).parent != project:
        raise HandoffValidationError(
            "path.outside_memory_root", "creation lock escapes the project directory"
        )
    return candidate


def create_lock_path(
    task: str, *, project_id: str, memory_root: Path | str | None = None
) -> Path:
    """Chemin du verrou de creation initiale pour `project_id + task_ref`."""
    reference = checkpoint_task_ref(task)
    return _lock_path_in(_project_path(project_id, memory_root), reference)


def _acquire_create_lock(
    project: Path, task_ref: str, *, wait_seconds: float | None = None
) -> tuple[int, Path]:
    """Acquiert le verrou exclusif de creation initiale d'une tache.

    Le verrou est un fichier cree en mode exclusif, sans suivre de symlink et
    avec des permissions 0600. Un verrou existant n'est jamais supprime
    automatiquement : apres une attente bornee, le refus est explicite.
    """
    path = _lock_path_in(project, task_ref)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC
    if wait_seconds is None:
        wait_seconds = CREATE_LOCK_WAIT_SECONDS
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            fd = os.open(str(path), flags, 0o600)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise HandoffValidationError(
                    "checkpoint.start_locked",
                    "creation lock %r already exists; another START may be running, "
                    "or the lock is stale. Verify that no process owns it, then "
                    "remove that file manually" % path.name,
                ) from None
            time.sleep(CREATE_LOCK_POLL_SECONDS)
        except OSError as exc:
            raise HandoffValidationError(
                "io.open_failed",
                "creation lock cannot be created (%s)" % (exc.strerror or "os error"),
            ) from None
    try:
        os.write(
            fd,
            ("pid=%d\ntask_ref=%s\ncreated_at_utc=%s\n" % (os.getpid(), task_ref, _utc_now())).encode(
                "ascii"
            ),
        )
        os.fsync(fd)
    except OSError as exc:
        try:
            os.close(fd)
        finally:
            try:
                os.unlink(str(path))
            except OSError:
                pass
        raise HandoffValidationError(
            "io.write_failed",
            "creation lock cannot be written (%s)" % (exc.strerror or "os error"),
        ) from None
    return fd, path


def _release_create_lock(fd: int, path: Path) -> None:
    """Libere le verrou que ce processus a cree."""
    try:
        os.close(fd)
    except OSError:
        pass
    try:
        os.unlink(str(path))
    except FileNotFoundError:
        return
    except OSError as exc:
        raise HandoffValidationError(
            "io.lock_release_failed",
            "the checkpoint was written but lock %r cannot be removed (%s); "
            "remove it manually after verification"
            % (path.name, exc.strerror or "os error"),
        ) from None


def write_checkpoint(
    *,
    project_id: str,
    task: str,
    stage: str,
    objective: str,
    work_state: str,
    next_action: str,
    sender: str,
    recipient: str,
    session_id: str,
    progress: Sequence[str] = (),
    tests: Sequence[tuple[str, str]] = (),
    files: Sequence[str] = (),
    commits: Sequence[str] = (),
    proofs: Sequence[str] = (),
    risks: Sequence[str] = (),
    local_changes: str = "none",
    preservation: str = "none",
    state: str = "OPEN",
    supersedes: str | None = None,
    memory_root: Path | str | None = None,
    repo_root: Path | str | None = None,
) -> Checkpoint:
    """Ecrit un checkpoint chaine au dernier checkpoint de la tache.

    `stage="START"` exige une chaine vide. Tout autre stage exige un
    checkpoint existant : la chaine reste lineaire et sans orphelin.
    """
    reference = checkpoint_task_ref(task)
    if stage not in STAGES:
        raise HandoffValidationError(
            "checkpoint.invalid_stage",
            "stage must be one of %s" % (", ".join(STAGES),),
        )
    if stage == "HANDOVER" and sender == recipient:
        raise HandoffValidationError(
            "checkpoint.invalid_recipient",
            "a handover checkpoint needs a recipient different from the sender",
        )
    objective = _single_line(objective, "objective")
    work_state = _single_line(work_state, "work_state")
    next_action = _single_line(next_action, "next_action")
    local_changes = _single_line(local_changes, "local_changes")
    validated_commits = tuple(validate_commit(commit) for commit in commits)

    _check_preservation(local_changes, preservation, validated_commits)

    for item in progress:
        if type(item) is str and item.startswith(TEST_PREFIX):
            raise HandoffValidationError(
                "checkpoint.invalid_field",
                "progress items must not start with %r; use the tests argument"
                % TEST_PREFIX,
            )
        _single_line(item, "progress item")
    for command, result in tests:
        _single_line(command, "test command")
        _single_line(result, "test result")
    for risk in risks:
        _single_line(risk, "risk")

    lock_fd: int | None = None
    lock_path: Path | None = None
    try:
        if stage == "START":
            # Le verrou est acquis AVANT la lecture de l'etat de la chaine.
            project = _project_path(project_id, memory_root)
            lock_fd, lock_path = _acquire_create_lock(project, reference)
        head = latest_checkpoint(
            task,
            project_id=project_id,
            memory_root=memory_root,
            repo_root=repo_root,
        )
        if stage == "START" and head is not None:
            raise HandoffValidationError(
                "checkpoint.start_conflict",
                "a checkpoint chain already exists for this task; "
                "use stage='STEP' to continue it",
            )
        if stage != "START" and head is None:
            raise HandoffValidationError(
                "checkpoint.missing_start",
                "no checkpoint exists for this task; the first checkpoint must use "
                "stage='START'",
            )
        expected = head.handoff_id if head is not None else None
        if supersedes is not None and supersedes != expected:
            raise HandoffValidationError(
                "checkpoint.invalid_chain",
                "supersedes must reference the current head of the checkpoint chain",
            )

        base_commit = validated_commits[-1] if validated_commits else None
        if base_commit is None:
            if head is not None:
                base_commit = head.base_commit
            else:
                raise HandoffValidationError(
                    "checkpoint.invalid_field",
                    "a first checkpoint must declare at least one commit",
                )

        summary = _render_summary(stage, objective, work_state, validated_commits)
        work_done = list(progress) + [
            "%s%s%s%s" % (TEST_PREFIX, command, TEST_SEPARATOR, result)
            for command, result in tests
        ]
        attention = ["%s%s" % (RISK_PREFIX, risk) for risk in risks]
        attention.append("%s%s" % (LOCAL_PREFIX, local_changes))
        attention.append("%s%s" % (PRESERVATION_PREFIX, preservation))

        handoff = write_handoff(
            project_id=project_id,
            sender=sender,
            recipient=recipient,
            session_id=session_id,
            task_ref=reference,
            base_commit=base_commit,
            status_summary=summary,
            evidence_refs=tuple(proofs),
            additional_refs=tuple(files),
            work_done=tuple(work_done),
            work_remaining=(next_action,),
            attention_points=tuple(attention),
            supersedes=expected,
            state=state,
            memory_root=memory_root,
            repo_root=repo_root,
        )
        return _parse_checkpoint(handoff)
    finally:
        if lock_fd is not None and lock_path is not None:
            _release_create_lock(lock_fd, lock_path)


def write_handover(
    *,
    sender: str,
    recipient: str,
    **kwargs: Any,
) -> Checkpoint:
    """Checkpoint de passation explicite a un autre agent."""
    if sender == recipient:
        raise HandoffValidationError(
            "checkpoint.invalid_recipient",
            "a handover checkpoint needs a recipient different from the sender",
        )
    return write_checkpoint(
        sender=sender, recipient=recipient, stage="HANDOVER", **kwargs
    )


# ------------------------------------------------------------------- reprise


def resume_brief(checkpoint: Checkpoint) -> str:
    """Texte de reprise deterministe pour un agent qui reprend la tache.

    Le texte ne remplace jamais la lecture du depot : il indique seulement ce
    qui est declare et, si necessaire, ce qui n'est pas preserve par Git.
    """
    lines = [
        "CHECKPOINT %s (stage=%s) task=%s" % (
            checkpoint.handoff_id,
            checkpoint.stage,
            checkpoint.task,
        ),
        "created_at_utc=%s sender=%s recipient=%s"
        % (checkpoint.created_at_utc, checkpoint.sender, checkpoint.recipient),
        "base_commit=%s commits=%s"
        % (checkpoint.base_commit, ", ".join(checkpoint.commits) or "(none)"),
        "objective: %s" % checkpoint.objective,
        "work_state: %s" % checkpoint.work_state,
    ]
    if checkpoint.progress:
        lines.append("progress:")
        lines.extend("- %s" % item for item in checkpoint.progress)
    if checkpoint.tests:
        lines.append("tests:")
        lines.extend(
            "- %s => %s" % (command, result) for command, result in checkpoint.tests
        )
    if checkpoint.files:
        lines.append("files:")
        lines.extend("- %s" % item for item in checkpoint.files)
    if checkpoint.risks:
        lines.append("risks:")
        lines.extend("- %s" % item for item in checkpoint.risks)
    lines.append("local_changes: %s" % checkpoint.local_changes)
    lines.append("preservation: %s" % checkpoint.preservation)
    if checkpoint.preservation == "local-only":
        lines.append(
            "WARNING: the declared work is preserved only in the local workspace. "
            "It is not in Git. Verify the workspace before you rely on it, then "
            "commit and push it if the work matters."
        )
    elif checkpoint.preservation == "committed":
        lines.append(
            "WARNING: the declared work is committed locally, but not declared as "
            "pushed. Verify the branch and the remote state before you rely on it."
        )
    lines.append("next_action: %s" % checkpoint.next_action)
    return "\n".join(lines) + "\n"

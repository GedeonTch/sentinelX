#!/usr/bin/env python3
"""sxag/registry/registry.py — Lot 3 : writer central, PREPARE/COMMIT, reprise.

Contrat applique : proposition V2.1 §5.2, §5.3, §6.3, §8.2.
- Un seul writer : verrou exclusif par fichier `registry.lock`.
- Protocole : PREPARE -> ecriture du catalogue candidat -> COMMIT.
- Aucune atomicite du systeme de fichiers n'est presume.
- Une interruption laisse le Registry `PREPARE_PENDING` (donc `BLOCKED`).
- Reprise explicite seulement : `TX_ABORT` ou `RECOVERY_COMMIT` autorise.
- Aucune suppression, aucun ecrasement du journal, aucune reparation silencieuse.
- Le writer ne s'attribue jamais une revue ou une acceptation de sa livraison.
- Toute ecriture transactionnelle (`commit`, `abort`, `recovery-commit`)
  verifie l'attribution des cinq roles avant d'ecrire (C8 §8.4).

A1-3 : le code reste dans le depot ; `registry.toml`, `events.jsonl` et
`registry.lock` vivent exclusivement dans la racine runtime (`runtime.py`),
`~/.local/share/sxag` par defaut. L'ecriture dans l'arbre de code est refusee.

Aucune dependance hors bibliotheque standard. Python 3.11+.
"""

from __future__ import annotations

import contextlib
import os
from dataclasses import dataclass, field
from pathlib import Path

from . import catalog as catalog_mod
from . import events as events_mod
from . import roles as roles_mod
from . import runtime as runtime_mod
from .canonical import BlockedError

JOURNAL_FILENAME = "events.jsonl"
CATALOG_FILENAME = "registry.toml"
LOCK_FILENAME = "registry.lock"
DEFAULT_JOURNAL_ID = "sxag-registry-v1"
MAX_EVENT_DIGITS = 32


@dataclass
class ReplayResult:
    state: dict
    committed_seq: int
    committed_event_hash: str
    pending: dict | None
    status: str
    events: list = field(default_factory=list)


def _require_digest(value: object, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(char not in "0123456789abcdef" for char in value)
    ):
        raise BlockedError("%s mal forme: %r" % (label, value))
    return value


def _validate_prepare_payload(payload: object) -> tuple[int, str, str, list]:
    if not isinstance(payload, dict):
        raise BlockedError("payload PREPARE non objet")
    expected = {"base_seq", "base_state_digest", "target_state_digest", "operations"}
    if set(payload) != expected:
        raise BlockedError("membres du payload PREPARE non conformes")
    base_seq = payload["base_seq"]
    if not isinstance(base_seq, int) or isinstance(base_seq, bool) or base_seq < 0:
        raise BlockedError("base_seq invalide")
    base_digest = _require_digest(payload["base_state_digest"], "base_state_digest")
    target_digest = _require_digest(payload["target_state_digest"], "target_state_digest")
    if not isinstance(payload["operations"], list):
        raise BlockedError("operations non listables")
    return base_seq, base_digest, target_digest, payload["operations"]


def _validate_commit_payload(payload: object, recovery: bool) -> dict:
    if not isinstance(payload, dict):
        raise BlockedError("payload COMMIT non objet")
    required = {"prepare_seq", "prepare_event_hash", "target_state_digest"}
    if recovery:
        required |= {"authorization_ref", "reviewer_ref"}
    if set(payload) != required:
        raise BlockedError("membres du payload %s non conformes" % ("RECOVERY_COMMIT" if recovery else "COMMIT"))
    if not isinstance(payload["prepare_seq"], int) or isinstance(payload["prepare_seq"], bool):
        raise BlockedError("prepare_seq invalide")
    _require_digest(payload["prepare_event_hash"], "prepare_event_hash")
    _require_digest(payload["target_state_digest"], "target_state_digest")
    if recovery:
        for name in ("authorization_ref", "reviewer_ref"):
            if not isinstance(payload[name], str) or not payload[name].strip():
                raise BlockedError("%s absent en reprise" % name)
    return payload


# --------------------------------------------------------- cloture gouvernance
# Les evenements de gouvernance cloturent une transaction PREPARE a la place
# de COMMIT. Leur charge utile reprend les pointeurs de transaction et scelle
# l'operation de transition exacte appliquee au catalogue.

GOVERNANCE_EXTRA_FIELDS = {
    "activation_authorized": ("activation",),
    "activation_revoked": ("id", "authorization_ref", "reason", "recorded_at"),
    "runtime_failure_recorded": (
        "id", "authorization_ref", "failure_ref", "reason", "recorded_at"
    ),
    "rollback_partial": (
        "id", "reason", "inventory_before_sha256", "inventory_after_sha256",
        "recovery_ref", "recorded_at",
    ),
    "registry_revoked": ("id", "authorization_ref", "reason"),
    "activation_stale_recorded": ("id", "reason", "observed_context", "recorded_at"),
}
_GOVERNANCE_REQUIRED_TEXT = {
    "activation_revoked": ("id", "authorization_ref", "reason", "recorded_at"),
    "runtime_failure_recorded": (
        "id", "authorization_ref", "failure_ref", "reason", "recorded_at"
    ),
    "rollback_partial": ("id", "reason", "recovery_ref", "recorded_at"),
    "registry_revoked": ("id", "authorization_ref", "reason"),
    "activation_stale_recorded": ("id", "reason", "recorded_at"),
}
GOVERNANCE_CLOSING_OP = {
    "activation_authorized": "activate",
    "activation_revoked": "revoke_activation",
    "runtime_failure_recorded": "record_failure",
    "rollback_partial": "record_rollback_partial",
    "registry_revoked": "revoke",
    "activation_stale_recorded": "mark_stale",
}
_BASE_TRANSACTION_FIELDS = ("prepare_seq", "prepare_event_hash", "target_state_digest")


def _is_governance_operation(operation: object) -> bool:
    if not isinstance(operation, dict):
        return False
    kind = operation.get("op")
    return kind in catalog_mod.ACTIVATION_TRANSITION_OPS or kind == "revoke"


def _validate_governance_payload(event_type: str, payload: object) -> dict:
    if event_type not in events_mod.GOVERNANCE_EVENT_TYPES:
        raise BlockedError("type d'evenement de gouvernance inconnu: %r" % event_type)
    if not isinstance(payload, dict):
        raise BlockedError("payload de gouvernance non objet")
    expected = set(_BASE_TRANSACTION_FIELDS) | set(GOVERNANCE_EXTRA_FIELDS[event_type])
    if set(payload) != expected:
        raise BlockedError(
            "membres du payload %s non conformes (manquants %s, en trop %s)"
            % (
                event_type,
                sorted(expected - set(payload)),
                sorted(set(payload) - expected),
            )
        )
    if not isinstance(payload["prepare_seq"], int) or isinstance(payload["prepare_seq"], bool):
        raise BlockedError("prepare_seq invalide")
    _require_digest(payload["prepare_event_hash"], "prepare_event_hash")
    _require_digest(payload["target_state_digest"], "target_state_digest")
    for name in _GOVERNANCE_REQUIRED_TEXT.get(event_type, ()):
        value = payload[name]
        if not isinstance(value, str) or not value.strip():
            raise BlockedError("%s.%s absent ou vide" % (event_type, name))
    if event_type == "activation_authorized":
        catalog_mod.validate_activation(payload["activation"])
    if event_type == "rollback_partial":
        _require_digest(payload["inventory_before_sha256"], "inventory_before_sha256")
        _require_digest(payload["inventory_after_sha256"], "inventory_after_sha256")
    if event_type == "activation_stale_recorded":
        if not isinstance(payload["observed_context"], dict):
            raise BlockedError("activation_stale_recorded.observed_context non objet")
    return payload


def _validate_governance_operation(
    event_type: str,
    payload: dict,
    operations: object,
    actor_ref: str,
    occurred_at: str,
) -> None:
    if not isinstance(operations, list) or len(operations) != 1:
        raise BlockedError(
            "une cloture de gouvernance exige exactement une operation (recu %r)"
            % (len(operations) if isinstance(operations, list) else operations,)
        )
    operation = operations[0]
    if not isinstance(operation, dict):
        raise BlockedError("operation de gouvernance non objet")
    expected_op = GOVERNANCE_CLOSING_OP[event_type]
    if operation.get("op") != expected_op:
        raise BlockedError(
            "%s : operation %r incompatible (attendu %r)"
            % (event_type, operation.get("op"), expected_op)
        )
    if operation.get("entity") not in ("adapter_releases", "core_releases"):
        raise BlockedError("%s : entite de transition invalide" % event_type)
    if event_type == "activation_authorized":
        activation = catalog_mod.validate_activation(payload["activation"])
        if operation.get("id") != activation["tuple"]["adapter_release_id"]:
            raise BlockedError(
                "activation_authorized : identifiant d'operation different du tuple"
            )
        if operation.get("activation") != activation:
            raise BlockedError(
                "activation_authorized : autorisation de l'operation divergente de l'evenement"
            )
        roles_mod.require_independent_reviewer(actor_ref, activation["reviewer_ref"])
        if activation["activated_at"] != occurred_at:
            raise BlockedError(
                "activation_authorized : activated_at different de occurred_at"
            )
        return
    compared = {
        "activation_revoked": ("id", "authorization_ref", "reason", "recorded_at"),
        "runtime_failure_recorded": (
            "id", "authorization_ref", "failure_ref", "reason", "recorded_at"
        ),
        "rollback_partial": (
            "id", "reason", "inventory_before_sha256", "inventory_after_sha256",
            "recovery_ref", "recorded_at",
        ),
        "registry_revoked": ("id", "authorization_ref", "reason"),
        "activation_stale_recorded": ("id", "reason", "observed_context", "recorded_at"),
    }[event_type]
    for name in compared:
        if operation.get(name) != payload[name]:
            raise BlockedError(
                "%s : champ %s de l'operation divergent de l'evenement" % (event_type, name)
            )


class Registry:
    """Acces au Registry d'un repertoire donne."""

    def __init__(self, root: Path | None = None, journal_id: str = DEFAULT_JOURNAL_ID) -> None:
        if not isinstance(journal_id, str) or not journal_id.strip():
            raise BlockedError("journal_id absent ou vide")
        self._paths = runtime_mod.runtime_paths(root=root)
        self._assert_outside_code_tree(self._paths.root)
        self.root = self._paths.root
        self.journal_id = journal_id

    @staticmethod
    def _assert_outside_code_tree(root: Path) -> None:
        """Refuse d'ecrire les donnees runtime dans l'arbre de code (A1-3)."""
        code_dir = Path(__file__).resolve().parent
        candidate = Path(root).resolve()
        if candidate == code_dir or code_dir in candidate.parents:
            raise BlockedError(
                "donnees runtime interdites dans l'arbre de code: %s" % candidate
            )

    # ------------------------------------------------------------------ chemins
    @property
    def journal_path(self) -> Path:
        return self._paths.journal_path

    @property
    def catalog_path(self) -> Path:
        return self._paths.catalog_path

    @property
    def lock_path(self) -> Path:
        return self._paths.lock_path

    def allowed_write_paths(self) -> list[Path]:
        return [self.journal_path, self.catalog_path, self.lock_path]

    # -------------------------------------------------------------------- verrou
    @contextlib.contextmanager
    def _locked(self):
        runtime_mod.ensure_runtime_dir(self.root)
        try:
            fd = runtime_mod.open_private(
                self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY
            )
        except FileExistsError:
            raise BlockedError(
                "verrou de writer deja present: %s (aucune reparation silencieuse)" % self.lock_path
            ) from None
        try:
            os.write(fd, ("pid=%d" % os.getpid()).encode("ascii"))
            os.fsync(fd)
        finally:
            os.close(fd)
        try:
            yield
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(self.lock_path)

    # ------------------------------------------------------------- initialisation
    def initialize(self) -> dict:
        """Cree un journal vide et un catalogue vide. Ecriture Registry explicite."""
        with self._locked():
            for path in (self.journal_path, self.catalog_path):
                if path.exists():
                    raise BlockedError("Registry deja initialise: %s" % path)
            state = catalog_mod.empty_state(self.journal_id)
            fd = runtime_mod.open_private(
                self.journal_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY
            )
            with os.fdopen(fd, "wb") as handle:
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(self.journal_path, runtime_mod.FILE_MODE)
            self._write_catalog(state, 0, events_mod.ZERO_HASH)
            return self.verify()

    # ---------------------------------------------------------------------- rejeu
    def replay(self, events: list | None = None) -> ReplayResult:
        if events is None:
            events = events_mod.read_journal(self.journal_path)
        events_mod.verify_chain(events)
        state = catalog_mod.empty_state(self.journal_id)
        committed_seq = 0
        committed_hash = events_mod.ZERO_HASH
        pending = None
        for event in events:
            if event["journal_id"] != self.journal_id:
                raise BlockedError(
                    "journal_id d'evenement different de celui du Registry: %s"
                    % event["journal_id"]
                )
            event_type = event["event_type"]
            if event_type == "PREPARE":
                if pending is not None:
                    raise BlockedError("PREPARE multiple avant cloture de transaction")
                _validate_prepare_payload(event["payload"])
                pending = event
            elif (
                event_type in ("COMMIT", "RECOVERY_COMMIT")
                or event_type in events_mod.GOVERNANCE_EVENT_TYPES
            ):
                if pending is None:
                    raise BlockedError("%s sans PREPARE precede" % event_type)
                if event["tx_id"] != pending["tx_id"]:
                    raise BlockedError("%s ne reference pas le PREPARE courant" % event_type)
                governance = event_type in events_mod.GOVERNANCE_EVENT_TYPES
                if governance:
                    payload = _validate_governance_payload(event_type, event["payload"])
                    base_seq, base_digest, target_digest, operations = _validate_prepare_payload(
                        pending["payload"]
                    )
                    _validate_governance_operation(
                        event_type,
                        payload,
                        operations,
                        event["actor_ref"],
                        event["occurred_at"],
                    )
                else:
                    payload = _validate_commit_payload(
                        event["payload"], recovery=(event_type == "RECOVERY_COMMIT")
                    )
                    base_seq, base_digest, target_digest, operations = _validate_prepare_payload(
                        pending["payload"]
                    )
                    if any(
                        _is_governance_operation(operation) for operation in operations
                    ):
                        raise BlockedError(
                            "%s interdit pour une transaction de gouvernance" % event_type
                        )
                if payload["prepare_seq"] != pending["seq"]:
                    raise BlockedError("prepare_seq different du PREPARE")
                if payload["prepare_event_hash"] != pending["event_hash"]:
                    raise BlockedError("prepare_event_hash different du PREPARE")
                if base_digest != catalog_mod.state_digest(state):
                    raise BlockedError("base_state_digest different de l'etat courant")
                target_state = catalog_mod.apply_operations(state, operations)
                if catalog_mod.state_digest(target_state) != target_digest:
                    raise BlockedError("target_state_digest different du delta rejoue")
                if payload["target_state_digest"] != target_digest:
                    raise BlockedError(
                        "target_state_digest du %s different du PREPARE" % event_type
                    )
                if event_type == "RECOVERY_COMMIT":
                    roles_mod.require_independent_reviewer(
                        event["actor_ref"], event["payload"]["reviewer_ref"]
                    )
                state = target_state
                committed_seq = event["seq"]
                committed_hash = event["event_hash"]
                pending = None
            elif event_type == "TX_ABORT":
                if pending is None:
                    raise BlockedError("TX_ABORT sans PREPARE precede")
                if event["tx_id"] != pending["tx_id"]:
                    raise BlockedError("TX_ABORT ne reference pas le PREPARE courant")
                payload = event["payload"]
                if not isinstance(payload, dict) or payload.get("prepare_seq") != pending["seq"]:
                    raise BlockedError("TX_ABORT prepare_seq incoherent")
                if payload.get("prepare_event_hash") != pending["event_hash"]:
                    raise BlockedError("TX_ABORT prepare_event_hash incoherent")
                pending = None
            else:
                raise BlockedError("event_type inconnu au rejeu: %r" % event_type)
        return ReplayResult(
            state=state,
            committed_seq=committed_seq,
            committed_event_hash=committed_hash,
            pending=pending,
            status="PREPARE_PENDING" if pending is not None else "OK",
            events=events,
        )

    # ------------------------------------------------------------------- ecriture
    def _write_catalog(self, state: dict, snapshot_seq: int, snapshot_event_hash: str) -> None:
        data = catalog_mod.serialize_catalog(state, snapshot_seq, snapshot_event_hash)
        with open(self.catalog_path, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(self.catalog_path, runtime_mod.FILE_MODE)

    def commit(
        self,
        operations: object,
        *,
        tx_id: str,
        actor_ref: str,
        declared_role: str,
        occurred_at: str,
        assignment: object | None = None,
        closing_event_type: str | None = None,
        closing_payload: dict | None = None,
    ) -> dict:
        """Execute PREPARE -> catalogue candidat -> cloture sous verrou exclusif.

        Sans `closing_event_type`, la cloture est `COMMIT` (deux evenements,
        comportement Lot 3 inchange). Avec un type de gouvernance, la cloture
        porte ce type et scelle l'unique transition correspondante ; tous les
        evenements anterieurs restent intacts.

        L'attribution des cinq roles est obligatoire et verifiee avant toute
        ecriture, donc avant `PREPARE` (C8 §8.4, IC-G3 a IC-G6).
        """
        roles_mod.require_transaction_assignment(
            assignment, actor_ref=actor_ref, declared_role=declared_role
        )
        if closing_event_type is None:
            if closing_payload is not None:
                raise BlockedError("closing_payload sans closing_event_type")
            if isinstance(operations, list) and any(
                _is_governance_operation(operation) for operation in operations
            ):
                raise BlockedError(
                    "COMMIT interdit pour une transition de gouvernance: "
                    "une cloture de gouvernance est obligatoire"
                )
        else:
            if closing_event_type not in events_mod.GOVERNANCE_EVENT_TYPES:
                raise BlockedError(
                    "closing_event_type hors gouvernance: %r" % (closing_event_type,)
                )
            if not isinstance(closing_payload, dict):
                raise BlockedError("closing_payload obligatoire pour une gouvernance")
        with self._locked():
            events = events_mod.read_journal(self.journal_path)
            chain = events_mod.verify_chain(events)
            replay = self.replay(events)
            if replay.pending is not None:
                raise BlockedError("transaction deja en cours: etat PREPARE_PENDING")
            base_state = replay.state
            base_digest = catalog_mod.state_digest(base_state)
            target_state = catalog_mod.apply_operations(base_state, operations)
            target_digest = catalog_mod.state_digest(target_state)

            prepare = events_mod.build_event(
                journal_id=self.journal_id,
                seq=chain["last_seq"] + 1,
                event_type="PREPARE",
                tx_id=tx_id,
                occurred_at=occurred_at,
                actor_ref=actor_ref,
                declared_role=declared_role,
                payload={
                    "base_seq": chain["last_seq"],
                    "base_state_digest": base_digest,
                    "target_state_digest": target_digest,
                    "operations": operations,
                },
                prev_event_hash=chain["last_event_hash"],
            )
            base_payload = {
                "prepare_seq": prepare["seq"],
                "prepare_event_hash": prepare["event_hash"],
                "target_state_digest": target_digest,
            }
            closing_type = closing_event_type or "COMMIT"
            if closing_event_type is None:
                closing_full_payload = base_payload
            else:
                closing_full_payload = {**base_payload, **closing_payload}
                _validate_governance_payload(closing_event_type, closing_full_payload)
                _validate_governance_operation(
                    closing_event_type,
                    closing_full_payload,
                    operations,
                    actor_ref,
                    occurred_at,
                )
            closing_event = events_mod.build_event(
                journal_id=self.journal_id,
                seq=prepare["seq"] + 1,
                event_type=closing_type,
                tx_id=tx_id,
                occurred_at=occurred_at,
                actor_ref=actor_ref,
                declared_role=declared_role,
                payload=closing_full_payload,
                prev_event_hash=prepare["event_hash"],
            )
            events_mod.append_event(self.journal_path, prepare)
            events_mod.verify_chain(events_mod.read_journal(self.journal_path))

            self._write_catalog(
                target_state, closing_event["seq"], closing_event["event_hash"]
            )
            candidate = catalog_mod.read_catalog(self.catalog_path)
            if candidate["state_digest"] != target_digest:
                raise BlockedError("catalogue candidat divergent: PREPARE reste en attente")
            if candidate["snapshot_seq"] != closing_event["seq"]:
                raise BlockedError(
                    "snapshot_seq du catalogue different de la cloture attendue"
                )
            if candidate["snapshot_event_hash"] != closing_event["event_hash"]:
                raise BlockedError(
                    "snapshot_event_hash du catalogue different de la cloture attendue"
                )

            events_mod.append_event(self.journal_path, closing_event)
            events_mod.verify_chain(events_mod.read_journal(self.journal_path))
            return self.verify()

    # -------------------------------------------------------------------- lecture
    def verify(self) -> dict:
        """Verifie chaine, rejeu et concordance exacte du catalogue."""
        events = events_mod.read_journal(self.journal_path)
        chain = events_mod.verify_chain(events)
        replay = self.replay(events)
        if replay.pending is not None:
            raise BlockedError(
                "transaction interrompue apres PREPARE (tx %s)" % replay.pending["tx_id"]
            )
        candidate = catalog_mod.read_catalog(self.catalog_path)
        if candidate["journal_id"] != self.journal_id:
            raise BlockedError("journal_id du catalogue different du journal")
        if candidate["snapshot_seq"] != replay.committed_seq:
            raise BlockedError("snapshot_seq divergent")
        if candidate["snapshot_event_hash"] != replay.committed_event_hash:
            raise BlockedError("snapshot_event_hash divergent")
        if candidate["state_digest"] != catalog_mod.state_digest(replay.state):
            raise BlockedError("state_digest divergent")
        if candidate["state"] != replay.state:
            raise BlockedError("contenu du catalogue divergent de l'etat rejoue")
        return {
            "status": "OK",
            "events": chain["events"],
            "committed_seq": replay.committed_seq,
            "state_digest": candidate["state_digest"],
            "snapshot_event_hash": candidate["snapshot_event_hash"],
            "core_releases": len(replay.state["core_releases"]),
            "adapter_releases": len(replay.state["adapter_releases"]),
            "compatibility_records": len(replay.state["compatibility_records"]),
            "runs": len(replay.state["runs"]),
        }

    def inspect(self) -> dict:
        """Vue non levante : `OK`, `PREPARE_PENDING` ou `BLOCKED`."""
        try:
            events = events_mod.read_journal(self.journal_path)
            replay = self.replay(events)
        except BlockedError as exc:
            return {"status": "BLOCKED", "reason": str(exc)}
        if replay.pending is not None:
            return {
                "status": "PREPARE_PENDING",
                "tx_id": replay.pending["tx_id"],
                "prepare_seq": replay.pending["seq"],
            }
        try:
            return self.verify()
        except BlockedError as exc:
            return {"status": "BLOCKED", "reason": str(exc)}

    # ------------------------------------------------------------------- reprise
    def abort_pending(
        self,
        *,
        authorization_ref: str,
        reason: str,
        actor_ref: str,
        occurred_at: str,
        assignment: object | None = None,
        declared_role: str = roles_mod.TECHNICAL_WRITER_ROLE,
    ) -> dict:
        """Ajoute un TX_ABORT explicite pour un PREPARE non commite."""
        roles_mod.require_transaction_assignment(
            assignment, actor_ref=actor_ref, declared_role=declared_role
        )
        with self._locked():
            events = events_mod.read_journal(self.journal_path)
            chain = events_mod.verify_chain(events)
            replay = self.replay(events)
            if replay.pending is None:
                raise BlockedError("aucune transaction en attente a annuler")
            pending = replay.pending
            if not isinstance(authorization_ref, str) or not authorization_ref.strip():
                raise BlockedError("authorization_ref obligatoire pour TX_ABORT")
            if not isinstance(reason, str) or not reason.strip():
                raise BlockedError("reason obligatoire pour TX_ABORT")
            candidate = catalog_mod.read_catalog(self.catalog_path)
            if candidate["state_digest"] != pending["payload"]["base_state_digest"]:
                raise BlockedError(
                    "le catalogue ne correspond pas a l'etat anterieur: reprise manuelle requise"
                )
            abort = events_mod.build_event(
                journal_id=self.journal_id,
                seq=chain["last_seq"] + 1,
                event_type="TX_ABORT",
                tx_id=pending["tx_id"],
                occurred_at=occurred_at,
                actor_ref=actor_ref,
                declared_role="registry_writer",
                payload={
                    "prepare_seq": pending["seq"],
                    "prepare_event_hash": pending["event_hash"],
                    "authorization_ref": authorization_ref,
                    "reason": reason,
                },
                prev_event_hash=chain["last_event_hash"],
            )
            events_mod.append_event(self.journal_path, abort)
            return self.verify()

    def recovery_commit_pending(
        self,
        *,
        authorization_ref: str,
        reviewer_ref: str,
        actor_ref: str,
        occurred_at: str,
        assignment: object | None = None,
        declared_role: str = roles_mod.TECHNICAL_WRITER_ROLE,
    ) -> dict:
        """Clot un PREPARE dont le catalogue candidat est exact, apres revue independante."""
        roles_mod.require_transaction_assignment(
            assignment, actor_ref=actor_ref, declared_role=declared_role
        )
        roles_mod.require_independent_reviewer(actor_ref, reviewer_ref)
        with self._locked():
            events = events_mod.read_journal(self.journal_path)
            chain = events_mod.verify_chain(events)
            replay = self.replay(events)
            if replay.pending is None:
                raise BlockedError("aucune transaction en attente a reprendre")
            pending = replay.pending
            if not isinstance(authorization_ref, str) or not authorization_ref.strip():
                raise BlockedError("authorization_ref obligatoire pour RECOVERY_COMMIT")
            operations = _validate_prepare_payload(pending["payload"])[3]
            if any(_is_governance_operation(operation) for operation in operations):
                raise BlockedError(
                    "reprise RECOVERY_COMMIT interdite pour une transition de gouvernance"
                )
            candidate = catalog_mod.read_catalog(self.catalog_path)
            if candidate["state_digest"] != pending["payload"]["target_state_digest"]:
                raise BlockedError(
                    "le catalogue ne correspond pas au digest cible: reprise manuelle requise"
                )
            recovery = events_mod.build_event(
                journal_id=self.journal_id,
                seq=chain["last_seq"] + 1,
                event_type="RECOVERY_COMMIT",
                tx_id=pending["tx_id"],
                occurred_at=occurred_at,
                actor_ref=actor_ref,
                declared_role="registry_writer",
                payload={
                    "prepare_seq": pending["seq"],
                    "prepare_event_hash": pending["event_hash"],
                    "target_state_digest": pending["payload"]["target_state_digest"],
                    "authorization_ref": authorization_ref,
                    "reviewer_ref": reviewer_ref,
                },
                prev_event_hash=chain["last_event_hash"],
            )
            events_mod.append_event(self.journal_path, recovery)
            replay = self.replay(events_mod.read_journal(self.journal_path))
            self._write_catalog(
                replay.state, replay.committed_seq, replay.committed_event_hash
            )
            return self.verify()

    def rebuild_catalog(self, *, authorization_ref: str) -> dict:
        """Reconstruit le catalogue depuis un journal valide, apres autorisation."""
        if not isinstance(authorization_ref, str) or not authorization_ref.strip():
            raise BlockedError("authorization_ref obligatoire pour reconstruire")
        with self._locked():
            events = events_mod.read_journal(self.journal_path)
            replay = self.replay(events)
            if replay.pending is not None:
                raise BlockedError("journal avec transaction en attente: reconstruction refusee")
            self._write_catalog(
                replay.state, replay.committed_seq, replay.committed_event_hash
            )
            return self.verify()

"""
core/scan_coordinator.py — The trusted coordinator: chains, receipts, snapshots.

TOOL-01 L3 lot 5. :mod:`core.scan_comparability` is a pure evaluation layer: it
refuses any relation it did not issue and any entry its snapshot does not
record. This module is the producer side of that trust boundary. It owns the
only mutable state of the comparability layer — the per-Finding chain — and it
publishes immutable snapshots from it.

Rules enforced here (plan §6 / decisions §4 and §6):

* One emission per production. Each observation is wrapped once in an
  :class:`~core.scan_comparability.ObservationHandle`; the coordinator keeps
  that instance and its strong reference forever.
* The coordinator alone publishes history, at joint production, and reserves the
  active request before any control runs.
* The snapshot is chosen by the coordinator, never by the caller asking for an
  assessment: :meth:`ScanCoordinator.snapshot_for` returns the snapshot of the
  reserved request, and ``verify_pair`` is the pair the coordinator built when
  it emitted the result.
* ``producer_context`` and ``observation`` of a handle are the exact instances
  of the entry; nothing is rebuilt from fields.
* No status effect. This module never writes a Finding status, never touches
  the database and never reads the enriched projection: it transports facts.

No I/O, no sqlite3, no print().
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Tuple

from core.scan_comparability import (
    ChainToken,
    ChainView,
    ControlKey,
    ControlRequest,
    CurrentControlEntry,
    CurrentReceipt,
    HistoryEntry,
    HistoryReceipt,
    ObservationHandle,
    ObservationPair,
    PortHandle,
    PreviousConsolidatedState,
    ProducerSnapshot,
    VerifyAssessment,
    assess_verify_closure,
)
from core.scan_context import PortObservation, PortSubject, ScanContextBase


__all__ = [
    "FindingChain",
    "ScanCoordinator",
    "ReservedControl",
]


@dataclass(slots=True)
class FindingChain:
    """The mutable consolidation chain of one Finding subject.

    ``emissions`` and ``receipts`` are the journal the pure layer validates
    against; the coordinator is their single writer.
    """

    token: ChainToken
    subject: PortSubject
    emissions: List[PortHandle]
    receipts: List[PreviousConsolidatedState]
    history: List[HistoryEntry]
    position: int = 0

    @classmethod
    def start(cls, subject: PortSubject) -> "FindingChain":
        return cls(
            token=ChainToken(),
            subject=subject,
            emissions=[],
            receipts=[],
            history=[],
            position=0,
        )

    def view(self) -> ChainView:
        return ChainView(
            chain_token=self.token,
            emissions=tuple(self.emissions),
            receipts=tuple(self.receipts),
        )

    @property
    def previous_handle(self) -> Optional[PortHandle]:
        return self.emissions[-1] if self.emissions else None


@dataclass(frozen=True, slots=True)
class ReservedControl:
    """The control reserved before a scan, for one Finding key."""

    request: ControlRequest
    chain: FindingChain
    previous: Optional[HistoryEntry]
    previous_handle: Optional[PortHandle]


class ScanCoordinator:
    """Owner of the per-Finding chains and of the snapshots built from them."""

    def __init__(self) -> None:
        self._chains: Dict[Tuple[str, str, str, str, int], FindingChain] = {}
        self._current: Dict[CurrentReceipt, CurrentControlEntry] = {}
        self._history: Dict[HistoryReceipt, HistoryEntry] = {}
        self._snapshots: Dict[CurrentReceipt, ProducerSnapshot] = {}

    # -- chains ---------------------------------------------------------

    @staticmethod
    def control_key(
        session_id: str,
        finding_id: str,
        target: str,
        observation: PortObservation,
    ) -> ControlKey:
        """Build the contractual five-field control key of one port Finding."""
        if not isinstance(observation, PortObservation):
            raise TypeError(
                f"observation: expected PortObservation, got {type(observation).__name__}"
            )
        subject = observation.origin.subject
        return (
            session_id,
            finding_id,
            target,
            subject.protocol,
            subject.port,
        )

    def chain_for(self, key: ControlKey) -> FindingChain:
        """Return the chain of this key, creating it on first use."""
        chain = self._chains.get(key)
        if chain is None:
            subject = PortSubject(target=key[2], protocol=key[3], port=key[4])
            chain = FindingChain.start(subject)
            self._chains[key] = chain
        return chain

    # -- emission -------------------------------------------------------

    def emit(
        self,
        key: ControlKey,
        context: ScanContextBase,
        observation: PortObservation,
    ) -> PortHandle:
        """Wrap one produced observation in the single handle of its emission."""
        if not isinstance(context, ScanContextBase):
            raise TypeError(f"context: expected ScanContextBase, got {type(context).__name__}")
        if not isinstance(observation, PortObservation):
            raise TypeError(
                f"observation: expected PortObservation, got {type(observation).__name__}"
            )
        if observation.origin.context_id != context.context_id:
            raise ValueError("observation origin does not belong to the given context")
        chain = self.chain_for(key)
        if observation.origin.subject != chain.subject:
            raise ValueError("observation subject differs from the chain subject")
        handle = ObservationHandle(producer_context=context, observation=observation)
        chain.emissions.append(handle)
        return handle

    def publish_history(
        self,
        key: ControlKey,
        context: ScanContextBase,
        observation: PortObservation,
    ) -> HistoryEntry:
        """Publish the joint-production history entry of one Finding observation.

        Called once, at production, never at VERIFY time: the history describes
        what the scan produced, not what a control later observed.
        """
        chain = self.chain_for(key)
        handle = self.emit(key, context, observation)
        entry = HistoryEntry(
            receipt=HistoryReceipt(),
            key=key,
            subject=chain.subject,
            context=context,
            handle=handle,
            observation=observation,
            chain=chain.token,
            position=chain.position,
        )
        chain.history.append(entry)
        chain.position += 1
        self._history[entry.receipt] = entry
        return entry

    def record_receipt(self, key: ControlKey, receipt: PreviousConsolidatedState) -> None:
        """Append an issued consolidation receipt to its chain journal."""
        chain = self.chain_for(key)
        if receipt.chain_token is not chain.token:
            raise ValueError("receipt chain_token differs from the chain")
        chain.receipts.append(receipt)

    # -- control reservation --------------------------------------------

    def reserve(
        self,
        session_id: str,
        finding_id: str,
        target: str,
        subject: PortSubject,
    ) -> ReservedControl:
        """Reserve the next control of one Finding before any scan runs."""
        key: ControlKey = (session_id, finding_id, target, subject.protocol, subject.port)
        chain = self.chain_for(key)
        previous = chain.history[-1] if chain.history else None
        request = ControlRequest(
            key=key,
            chain=chain.token,
            position=chain.position,
            initial=None if previous is None else previous.receipt,
        )
        return ReservedControl(
            request=request,
            chain=chain,
            previous=previous,
            previous_handle=chain.previous_handle,
        )

    def record_current(
        self,
        reserved: ReservedControl,
        context: ScanContextBase,
        observation: PortObservation,
    ) -> CurrentControlEntry:
        """Bind the handle actually returned by the emission to the request."""
        handle = self.emit(reserved.request.key, context, observation)
        entry = CurrentControlEntry(
            request=reserved.request,
            key=reserved.request.key,
            context=context,
            handle=handle,
            observation=observation,
            receipt=CurrentReceipt(),
        )
        self._current[entry.receipt] = entry
        return entry

    # -- snapshot -------------------------------------------------------

    def snapshot_for(self, reserved: ReservedControl, current: CurrentControlEntry) -> ProducerSnapshot:
        """Build the snapshot the pure layer will validate.

        ``verify_pair`` is built from the chain at emission: previous handle (if
        any) then the current handle. The snapshot is cached by current receipt
        so two assessments of the same control share one pair.
        """
        existing = self._snapshots.get(current.receipt)
        if existing is not None:
            return existing
        chain = reserved.chain
        pair = ObservationPair(
            chain_token=chain.token,
            previous=reserved.previous_handle,
            current=current.handle,
            diagnostic=False,
            chain_view=chain.view(),
        )
        history: Mapping[HistoryReceipt, HistoryEntry] = (
            {reserved.previous.receipt: reserved.previous} if reserved.previous is not None else {}
        )
        snapshot = ProducerSnapshot(
            active=reserved.request,
            current={current.receipt: current},
            history=history,
            verify_pair=pair,
        )
        self._snapshots[current.receipt] = snapshot
        return snapshot

    # -- assessment -----------------------------------------------------

    def assess(
        self,
        reserved: ReservedControl,
        current: CurrentControlEntry,
    ) -> VerifyAssessment:
        """Assess one reserved control against the snapshot built from the chain.

        The caller cannot supply an alternative snapshot, and this method never
        writes a Finding status: the returned ``status_effect`` is always NONE.
        """
        snapshot = self.snapshot_for(reserved, current)
        return assess_verify_closure(
            expected=reserved.request,
            current=current,
            previous=reserved.previous,
            trusted=snapshot,
        )

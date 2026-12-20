#!/usr/bin/env python3
"""sxag/harness/c06_linux/bridge.py — pont preuve Lot 4B → schéma RunResult.

Le harnais Lot 4A (MOCK) conserve son C06 `BLOCKED` : IC-T11 interdit de lever
ce statut sans run réel sur le tuple déclaré, et un run MOCK n'est pas un run
réel. Ce pont est le point d'intégration d'un futur RunResult Lot 4B : il
convertit le verdict vérifié d'un run Linux réel (document `c06-linux-proof.json`)
en ligne de contrôle du schéma RunResult du harnais, via l'autorité unique
`sxag.harness.result.control_row` (membres stricts, résultats autorisés).

Aucun statut n'est inventé : `PASS`/`FAIL`/`BLOCKED` du run réel sont mapés
vers les mêmes valeurs du schéma ; toute preuve invalide est refusée.
"""

from __future__ import annotations

from sxag.harness.result import control_row

from .proof import validate_proof_document

# Mapping strict : le verdict du run réel est conservé tel quel.
VERDICT_TO_CONTROL_RESULT = {
    "PASS": "PASS",
    "FAIL": "FAIL",
    "BLOCKED": "BLOCKED",
}


def evidence_ref_from_proof(proof_doc: dict) -> str:
    """Reference de preuve résoluble : le document de preuve du run réel (R4/IC-T6)."""
    run_id = proof_doc["run_id"]
    return "sxag/evidence/lot-4b/%s/c06-linux-proof.json#C06" % run_id


def control_row_from_proof(proof_doc: dict, *, reviewer: str | None = None) -> dict:
    """Convertit une preuve C06 Lot 4B vérifiée en ligne de contrôle RunResult.

    Args:
        proof_doc: document `c06-linux-proof.json` d'un run Linux réel.
        reviewer: référence de revue optionnelle (défaut : celle du harnais,
            `NOT VERIFIED` — aucune revue n'est revendiquée ici).

    Returns:
        dict: ligne de contrôle C06 conforme au schéma RunResult.

    Raises:
        ProofError: preuve absente, malformée ou incohérente.
        BlockedError: mapping impossible (verdict hors matrice).
    """
    validate_proof_document(proof_doc)
    verdict = proof_doc["verdict"]
    if verdict not in VERDICT_TO_CONTROL_RESULT:
        raise ValueError("verdict hors matrice C06: %r" % (verdict,))
    kwargs = {} if reviewer is None else {"reviewer": reviewer}
    return control_row("C06", VERDICT_TO_CONTROL_RESULT[verdict],
                       evidence_ref_from_proof(proof_doc), **kwargs)
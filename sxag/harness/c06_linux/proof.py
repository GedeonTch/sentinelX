"""sxag/harness/c06_linux/proof.py — schéma strict, corrélation et verdicts C06.

Ce module est la mémoire du contrat pour le Lot 4B :

- schéma strict du document de preuve final (tout membre surnuméraire est refusé) ;
- vérification de l'enveloppe signée du driver (HMAC-SHA256 dérivé du nonce
  ephemere du lancement, même profil que `sxag.harness.c09_probe`) ;
- classification des événements de `E_new` en cas A, B ou C (plan C.2.1) par
  delta d'identifiants, jamais par horodatage ;
- checklist d'isolation (I01–I10, table des preuves C8 §7.4) ;
- matrice de verdicts : isolation incomplète => `BLOCKED` ; échec d'un cas positif
  A/B ou plusieurs cas C => `FAIL` ; cas C unique classé `FAIL` = détection négative
  attendue, conservée `FAIL` dans sa classification, qualification positive `PASS`.

Autonome côté dépendances : bibliothèque standard seule. Imports relatifs au
paquet, avec repli en import absolu pour le mode script (`verify.py` exécuté
comme script par le lanceur installé). Python 3.11+.
"""

from __future__ import annotations

import hashlib
import hmac
import json

try:
    from .constants import (
        CASE_VALUES,
        CHECK_STATUSES,
        C06_CHECK_IDS,
        CLASSIFICATION_MEMBERS,
        CONTEXT_MEMBERS,
        DRIVER_MAGIC,
        DRIVER_VERSION,
        EVENT_VERDICTS,
        FUNCTIONAL_MEMBERS,
        ISOLATION_MEMBERS,
        MANIFEST_MEMBERS,
        PROOF_MAGIC,
        PROOF_MEMBERS,
        PROOF_VERSION,
        VERDICT_CODES,
        VERDICT_DOC_MEMBERS,
        VERDICTS,
    )
except ImportError:  # pragma: no cover - mode script : verify.py voisin
    from constants import (  # type: ignore[no-redef]
        CASE_VALUES,
        CHECK_STATUSES,
        C06_CHECK_IDS,
        CLASSIFICATION_MEMBERS,
        CONTEXT_MEMBERS,
        DRIVER_MAGIC,
        DRIVER_VERSION,
        EVENT_VERDICTS,
        FUNCTIONAL_MEMBERS,
        ISOLATION_MEMBERS,
        MANIFEST_MEMBERS,
        PROOF_MAGIC,
        PROOF_MEMBERS,
        PROOF_VERSION,
        VERDICT_CODES,
        VERDICT_DOC_MEMBERS,
        VERDICTS,
    )

# Types du contrat réel (sources : sentinel/alerting.py NO_FINDING_TYPES/SILENT_TYPES
# et la table plan C.2 ; reproduits ici pour classifier, jamais pour modifier).
NO_FINDING_TYPES = frozenset({
    "host_not_observed", "port_not_open", "host_recovered",
    "scan_degraded", "host_ports_initialized",
})
SILENT_TYPES = frozenset({"host_ports_initialized"})
FINDING_TYPES = frozenset({"new_host", "new_port", "mac_change"})
# Sévérités réelles du contrat (core/finding.py : Severity(str, Enum) → valeurs
# minuscules ; alerting : new_host MEDIUM, new_port HIGH, mac_change HIGH).
SEVERITY_BY_TYPE = {"new_host": "medium", "new_port": "high", "mac_change": "high"}
NOTIFICATION_FINAL_STATES = ("confirmed", "masked")

DRIVER_PAYLOAD_MEMBERS = (
    "magic",
    "version",
    "run_id",
    "uid",
    "gid",
    "pid",
    "ppid",
    "cgroup",
    "cap_eff",
    "home",
    "code_root",
    "umask",
    "started_at",
    "finished_at",
    "exit_code",
    "env_checks",
    "db_verification",
    "queries",
    "e_before",
    "e_after",
    "e_new_ids",
    "e_new_rows",
    "expected_event_count",
    "scenario_claims",
    "findings",
    "descendants",
    "self_observations",
    "error",
)


class ProofError(ValueError):
    """Preuve absente, malformée, non authentifiée ou incohérente."""


def json_bytes(value: object) -> bytes:
    """Sérialisation canonique : clés triées, ASCII, sans espaces."""
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def derive_key(nonce: str) -> bytes:
    """Clé HMAC dérivée du nonce ephemere du lancement (jamais persisté)."""
    return hashlib.sha256((DRIVER_MAGIC + ":" + nonce).encode("utf-8")).digest()


def compute_mac(payload: dict, nonce: str) -> str:
    members = {name: payload[name] for name in DRIVER_PAYLOAD_MEMBERS if name in payload}
    return hmac.new(derive_key(nonce), json_bytes(members), hashlib.sha256).hexdigest()


def verify_driver_envelope(envelope: object, nonce: str, run_id: str) -> tuple:
    """Vérifie l'enveloppe {payload, mac} du driver. Retourne (payload, erreur).

    Une enveloppe d'un autre lancement, rejouée ou fabriquée sans le nonce ne
    porte pas le bon HMAC ; le run_id doit correspondre à celui du run jugé.
    """
    if not isinstance(envelope, dict) or set(envelope) != {"payload", "mac"}:
        return None, "enveloppe de preuve du driver mal formée"
    payload = envelope["payload"]
    mac = envelope["mac"]
    if not isinstance(payload, dict):
        return None, "payload du driver non objet"
    missing = [name for name in DRIVER_PAYLOAD_MEMBERS if name not in payload]
    if missing:
        return None, "payload du driver: membres manquants %s" % missing
    extra = sorted(set(payload) - set(DRIVER_PAYLOAD_MEMBERS))
    if extra:
        return None, "payload du driver: membres surnuméraires %s" % extra
    if payload["magic"] != DRIVER_MAGIC:
        return None, "magic du driver incorrect: %r" % (payload["magic"],)
    if payload["version"] != DRIVER_VERSION:
        return None, "version du driver incorrecte: %r" % (payload["version"],)
    if payload["run_id"] != run_id:
        return None, "preuve du driver d'un autre run: %r != %r" % (payload["run_id"], run_id)
    if not isinstance(mac, str) or not hmac.compare_digest(
        mac, compute_mac(payload, nonce)
    ):
        return None, "HMAC du driver invalide : preuve non authentifiée pour ce lancement"
    return payload, None


def _require_text(container: dict, name: str, label: str) -> str:
    value = container.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ProofError("%s : champ %s absent ou vide" % (label, name))
    return value


def validate_proof_document(doc: object) -> dict:
    """Valide le document de preuve final. Retourne l'objet inchangé."""
    if not isinstance(doc, dict):
        raise ProofError("preuve non objet")
    missing = [name for name in PROOF_MEMBERS if name not in doc]
    if missing:
        raise ProofError("membres de preuve manquants: %s" % missing)
    extra = sorted(set(doc) - set(PROOF_MEMBERS))
    if extra:
        raise ProofError("membres de preuve surnuméraires interdits: %s" % extra)
    if doc["magic"] != PROOF_MAGIC:
        raise ProofError("magic de preuve incorrect: %r" % (doc["magic"],))
    if doc["version"] != PROOF_VERSION:
        raise ProofError("version de preuve incorrecte: %r" % (doc["version"],))
    _require_text(doc, "run_id", "preuve")
    _require_text(doc, "suite_version", "preuve")
    _require_text(doc, "date", "preuve")
    if doc["verdict"] not in VERDICTS:
        raise ProofError("verdict hors liste: %r" % (doc["verdict"],))
    if doc["code"] != VERDICT_CODES[doc["verdict"]]:
        raise ProofError("code incohérent avec le verdict")

    context = doc["context"]
    if not isinstance(context, dict):
        raise ProofError("contexte non objet")
    missing_ctx = [name for name in CONTEXT_MEMBERS if name not in context]
    extra_ctx = sorted(set(context) - set(CONTEXT_MEMBERS))
    if missing_ctx or extra_ctx:
        raise ProofError("contexte: manquants %s, surnuméraires %s" % (missing_ctx, extra_ctx))
    for name in CONTEXT_MEMBERS:
        if name in ("repo_dirty",):
            if not isinstance(context[name], bool):
                raise ProofError("contexte.repo_dirty doit être booléen")
        else:
            _require_text(context, name, "contexte")

    isolation = doc["isolation"]
    if not isinstance(isolation, list) or not isolation:
        raise ProofError("isolation : liste vide ou absente")
    seen = set()
    for row in isolation:
        if not isinstance(row, dict) or set(row) != set(ISOLATION_MEMBERS):
            raise ProofError("ligne d'isolation non conforme")
        if row["id"] not in C06_CHECK_IDS:
            raise ProofError("identifiant d'isolation inconnu: %r" % (row["id"],))
        if row["id"] in seen:
            raise ProofError("doublon de check d'isolation: %s" % row["id"])
        seen.add(row["id"])
        if row["status"] not in CHECK_STATUSES:
            raise ProofError("statut d'isolation hors liste: %r" % (row["status"],))
        _require_text(row, "detail", "check d'isolation %s" % row["id"])
    absent = sorted(set(C06_CHECK_IDS) - seen)
    if absent:
        raise ProofError("checks d'isolation absents: %s" % absent)

    functional = doc["functional"]
    if not isinstance(functional, dict) or set(functional) != set(FUNCTIONAL_MEMBERS):
        raise ProofError("bloc fonctionnel non conforme")
    for name in ("driver_exit_code", "expected_events", "e_new_events", "findings_count",
                 "cases_a", "cases_b", "cases_c", "unattributable"):
        if not isinstance(functional[name], int) or isinstance(functional[name], bool):
            raise ProofError("functional.%s doit être un entier" % name)
    if not isinstance(functional["driver_completed"], bool):
        raise ProofError("functional.driver_completed doit être booléen")

    classifications = doc["event_classifications"]
    if not isinstance(classifications, list):
        raise ProofError("event_classifications non liste")
    for row in classifications:
        if not isinstance(row, dict) or set(row) != set(CLASSIFICATION_MEMBERS):
            raise ProofError("classification non conforme")
        if row["case"] not in CASE_VALUES:
            raise ProofError("cas hors liste: %r" % (row["case"],))
        if row["verdict"] not in EVENT_VERDICTS:
            raise ProofError("verdict d'événement hors liste: %r" % (row["verdict"],))
        if not isinstance(row["reasons"], list):
            raise ProofError("reasons doit être une liste")

    limitations = doc["limitations"]
    if not isinstance(limitations, list) or not limitations or not all(
        isinstance(item, str) and item.strip() for item in limitations
    ):
        raise ProofError("limitations : liste de textes non vide requise")

    files = doc["evidence_files"]
    if not isinstance(files, dict) or not files:
        raise ProofError("evidence_files : objet non vide requis")
    for name, digest in files.items():
        if not isinstance(name, str) or not isinstance(digest, str) or len(digest) != 64:
            raise ProofError("evidence_files : entrée mal formée (%s)" % name)
    return doc


def validate_verdict_document(doc: object) -> dict:
    """Valide le résumé `verdict.json`."""
    if not isinstance(doc, dict):
        raise ProofError("verdict non objet")
    missing = [name for name in VERDICT_DOC_MEMBERS if name not in doc]
    if missing:
        raise ProofError("membres de verdict manquants: %s" % missing)
    extra = sorted(set(doc) - set(VERDICT_DOC_MEMBERS))
    if extra:
        raise ProofError("membres de verdict surnuméraires: %s" % extra)
    if doc["verdict"] not in VERDICTS:
        raise ProofError("verdict hors liste: %r" % (doc["verdict"],))
    if doc["code"] != VERDICT_CODES[doc["verdict"]]:
        raise ProofError("code incohérent avec le verdict")
    return doc


def classify_event(event: dict, findings: list) -> dict:
    """Classe un événement de `E_new` en cas A, B ou C (plan C.2.1).

    `event` : ligne brute {id, timestamp, type, asset_id, details (dict parsé),
    resolved}. `findings` : Findings persistés relus par la porte certifiée.
    Le classement utilise le type, l'état whitelist, l'appartenance au delta et
    la présence réelle du Finding lié — jamais l'intention ni l'horodatage.
    """
    reasons = []
    event_id = event.get("id")
    event_type = event.get("type")
    details = event.get("details")
    resolved = event.get("resolved")
    whitelisted = details.get("whitelisted") if isinstance(details, dict) else None
    finding_id = details.get("finding_id") if isinstance(details, dict) else None
    notification = details.get("notification") if isinstance(details, dict) else None
    notification_state = notification.get("state") if isinstance(notification, dict) else None

    if not isinstance(details, dict):
        return {
            "event_id": event_id, "event_type": event_type, "case": "UNATTRIBUTABLE",
            "verdict": "BLOCKED",
            "reasons": ["details illisible : vérification impossible (C.2.1 règle 6)"],
        }
    if event_type not in NO_FINDING_TYPES and event_type not in FINDING_TYPES:
        return {
            "event_id": event_id, "event_type": event_type, "case": "UNATTRIBUTABLE",
            "verdict": "BLOCKED",
            "reasons": ["type inconnu du contrat : événement non attribuable (C8 §7.4)"],
        }
    required_keys = ("ip", "detail", "whitelisted")
    absent_keys = [key for key in required_keys if key not in details]
    if absent_keys:
        return {
            "event_id": event_id, "event_type": event_type, "case": "UNATTRIBUTABLE",
            "verdict": "BLOCKED",
            "reasons": ["details incomplets (clés absentes : %s) : vérification impossible" % absent_keys],
        }

    # La whitelist prime sur le type (table plan C.2).
    if whitelisted is True:
        if resolved != 1:
            reasons.append("événement whitelisté mais resolved=%r (attendu 1)" % (resolved,))
        if finding_id is not None:
            reasons.append("événement whitelisté avec finding_id=%r (aucun Finding attendu)" % (finding_id,))
        if notification_state != "whitelisted":
            reasons.append("état de notification %r attendu 'whitelisted'" % (notification_state,))
        if any(f.get("module") == "sentinel.%s" % event_type
               and f.get("target_ip") == details.get("ip") for f in findings):
            reasons.append("Finding persisté pour cet asset malgré la whitelist")
        return {
            "event_id": event_id, "event_type": event_type, "case": "B",
            "verdict": "PASS" if not reasons else "FAIL",
            "reasons": reasons or ["whitelisté : événement conservé, aucun Finding (cas B)"],
        }

    if event_type in NO_FINDING_TYPES:
        if finding_id is not None:
            return {
                "event_id": event_id, "event_type": event_type, "case": "B",
                "verdict": "FAIL",
                "reasons": ["observation inventée comme Finding : finding_id=%r sur un type sans Finding" % (finding_id,)],
            }
        if event_type in SILENT_TYPES:
            if resolved != 1:
                reasons.append("host_ports_initialized mais resolved=%r (toujours 1)" % (resolved,))
            if whitelisted is not False:
                reasons.append("host_ports_initialized : details.whitelisted attendu False")
            if notification_state != "whitelisted":
                reasons.append("état de notification %r attendu 'whitelisted' (type silencieux)" % (notification_state,))
        else:
            if resolved != 0:
                reasons.append("observation non whitelistée mais resolved=%r (attendu 0)" % (resolved,))
            if notification_state not in NOTIFICATION_FINAL_STATES:
                reasons.append("état de notification %r hors %s" % (notification_state, NOTIFICATION_FINAL_STATES))
        if any(f.get("module") == "sentinel.%s" % event_type
               and f.get("target_ip") == details.get("ip") for f in findings):
            reasons.append("Finding persisté pour un type d'observation")
        return {
            "event_id": event_id, "event_type": event_type, "case": "B",
            "verdict": "PASS" if not reasons else "FAIL",
            "reasons": reasons or ["type sans Finding, absence normale (cas B)"],
        }

    # Type exigeant un Finding : new_host, new_port, mac_change (non whitelisté).
    if finding_id is None:
        # Cas C : liaison exigée, absente.
        orphans = [
            f for f in findings
            if f.get("module") == "sentinel.%s" % event_type
            and f.get("target_ip") == details.get("ip")
        ]
        if orphans:
            reasons.append(
                "Finding persisté (%s) sans finding_id dans events.details : liaison absente, "
                "incohérence confirmée (C.2.1 règle 5)" % ", ".join(f.get("id", "?") for f in orphans)
            )
        else:
            reasons.append(
                "événement de type Finding sans finding_id et sans Finding persisté correspondant : "
                "incohérence de persistance confirmée"
            )
        return {
            "event_id": event_id, "event_type": event_type, "case": "C",
            "verdict": "FAIL",
            "reasons": reasons,
        }

    matched = [f for f in findings if f.get("id") == finding_id]
    if not matched:
        return {
            "event_id": event_id, "event_type": event_type, "case": "A",
            "verdict": "FAIL",
            "reasons": ["finding_id=%r ne correspond à aucun Finding persisté" % (finding_id,)],
        }
    finding = matched[0]
    if finding.get("module") != "sentinel.%s" % event_type:
        reasons.append("module du Finding %r incohérent avec le type %r" % (finding.get("module"), event_type))
    if details.get("ip") is not None and finding.get("target_ip") != details.get("ip"):
        reasons.append("target_ip du Finding %r incohérent avec l'asset %r" % (finding.get("target_ip"), details.get("ip")))
    expected_severity = SEVERITY_BY_TYPE[event_type]
    if finding.get("severity") != expected_severity:
        reasons.append("sévérité attendue %s, observée %r" % (expected_severity, finding.get("severity")))
    if resolved != 0:
        reasons.append("événement Finding non whitelisté mais resolved=%r (attendu 0)" % (resolved,))
    if notification_state not in NOTIFICATION_FINAL_STATES:
        reasons.append("état de notification %r hors %s" % (notification_state, NOTIFICATION_FINAL_STATES))
    return {
        "event_id": event_id, "event_type": event_type, "case": "A",
        "verdict": "PASS" if not reasons else "FAIL",
        "reasons": reasons or ["Finding créé et lié (finding_id dans events.details), cas A"],
    }


def decide_verdict(isolation: list, functional: dict, classifications: list) -> tuple:
    """Matrice de verdicts C8 §7.4 / plan C.2.1 — qualification positive.

    - toute isolation non PASS => `BLOCKED` (l'isolation n'est pas établie ;
      permissions ou relevés seuls ne donnent jamais PASS) ;
    - driver inachevé ou preuve non authentifiée => `BLOCKED` ;
    - échec d'un cas positif A/B, ou plus d'un cas C (incohérence réelle
      inattendue) => `FAIL` ;
    - événement non attribuable ou delta incohérent => `BLOCKED` ;
    - cas C unique classé `FAIL` = détection négative attendue : ce `FAIL`
      reste réel dans sa classification, la qualification positive qui
      l'accompagne reste `PASS` ;
    - sinon => `PASS`.
    """
    blocked_reasons = []
    for row in isolation:
        if row["status"] != "PASS":
            blocked_reasons.append("isolation %s=%s : %s" % (row["id"], row["status"], row["detail"]))
    if blocked_reasons:
        return "BLOCKED", VERDICT_CODES["BLOCKED"]

    if not functional["driver_completed"]:
        return "BLOCKED", VERDICT_CODES["BLOCKED"]

    fail_reasons = []
    case_c_fails = 0
    for row in classifications:
        if row["verdict"] != "FAIL":
            continue
        if row["case"] == "C":
            case_c_fails += 1
            continue
        fail_reasons.append(
            "%s (%s) : %s" % (row["event_id"], row["case"], "; ".join(row["reasons"]))
        )
    if case_c_fails > 1:
        fail_reasons.append("plusieurs cas C FAIL : incohérence réelle inattendue")
    if fail_reasons:
        return "FAIL", VERDICT_CODES["FAIL"]

    blocked_event_reasons = [
        "%s : %s" % (row["event_id"], "; ".join(row["reasons"]))
        for row in classifications
        if row["verdict"] == "BLOCKED" or (row["case"] == "C" and row["verdict"] != "FAIL")
    ]
    if blocked_event_reasons:
        return "BLOCKED", VERDICT_CODES["BLOCKED"]

    if functional["e_new_events"] != functional["expected_events"]:
        # Delta incohérent (y compris E_new vide alors qu'un événement neuf est
        # attendu : cas C ou BLOCKED, jamais PASS — C8 §7.4).
        return "BLOCKED", VERDICT_CODES["BLOCKED"]

    return "PASS", VERDICT_CODES["PASS"]
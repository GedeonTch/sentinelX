# SENTINELX — TOOL-01 L3 — Lot 2
## Spécification d'implémentation : certification TCP

**Destinataire** : implémenteur (Claude Sonnet 5.5)  
**Statut** : spécification technique corrigée; implémentation READ-ONLY avant autorisation formelle  
**Révision** : 2 — corrections B1–B8, traitement P7, matrice N01–N11  
**Contrat de base** : R2.2 §C.7, TOOL-01-L3-IMPLEMENTATION-DECISIONS.md §5  
**Lot 1 déjà livré** : `core/scan_context.py` (602 lignes, tous types, invariants I1–I8, scopes, `origin_matches_context`)  
**Fichier cible du lot 2** : `core/scan_context.py` (extensions) + `tests/test_scan_context.py` (extensions)

---

## 0. Ce que le lot 2 doit et ne doit pas faire

### Doit faire

- Ajouter `InvocationEvidence` dans `core/scan_context.py`
- Ajouter `RunCertificate` dans `core/scan_context.py`
- Ajouter `certify_tcp_run()` dans `core/scan_context.py`
- Étendre `tests/test_scan_context.py` avec les cas F01–F24 et les tests T01–T51 (T41–T51 couvrent les ajouts N01–N11 de cette révision)

### Ne doit pas faire

- Modifier aucun type existant du lot 1 (enums, `ScanContextBase`, observations, etc.)
- Modifier `detect/tcp_scan.py`, `detect/udp_scan.py`, `recon/device_fingerprint.py` (lot 3)
- Modifier `cli.py` (protégé), `core/scan_comparability.py` (lot suivant)
- Implémenter `compare`, `enrich`, `assess_verify_closure`
- Toute persistance, appel réseau, `print()`, `import sqlite3`
- Modifier `TargetCoverage` ou `CertificationDefect` (déjà corrects au lot 1)

### Dépendances entrantes disponibles au lot 1

```python
from core.scan_context import (
    PortProtocol, Technique, Completeness, ObservedPortState,
    HostState, Attribution, StateOrigin, TargetPresence,
    CertificationDefect, TargetCoverage,
    ScanContextBase, AuditSessionContext, SentinelCycleContext,
    HostSubject, PortSubject, ObservationOrigin,
    HostObservation, PortObservation,
    normalize_ports, scope_contains, is_valid_port, origin_matches_context,
    _require_str, _require_enum, _ensure_deeply_immutable,
    _tuple_of, _require_defect, _canonical_scope_or_none,
    MIN_PORT, MAX_PORT,
)
from core.process_control import RawNmapResult, ScanInterrupted
```

---

## 1. `InvocationEvidence`

### 1.1 Rôle

`InvocationEvidence` est la projection immuable de l'appel Nmap effectivement transmis, construite **au point d'appel** dans l'adaptateur scanner, avant l'exécution. Elle atteste de ce qui a été demandé à Nmap et est transportée avec le `RawNmapResult` de CET appel uniquement.

Elle n'est jamais reconstruite depuis le profil CLI, depuis `nmaprun/@args` ni depuis aucune source indirecte. `nmaprun/@args` peut **corroborer** l'argv attesté, jamais le remplacer.

### 1.2 Dataclass

**Fichier** : `core/scan_context.py`, inséré après `SentinelCycleContext`

```python
@dataclass(frozen=True, slots=True)
class InvocationEvidence:
    """Immutable projection of what was actually passed to nmap at call time.

    Built by the adapter BEFORE execution, transported with the RawNmapResult
    of THAT call only. Never reconstructed from profile, args XML or any
    indirect source. nmaprun/@args may corroborate, never replace.
    """
    technique: Technique
    protocol: Optional[PortProtocol]
    requested_scope: Optional[str]
    requested_targets: Tuple[str, ...]

    def __post_init__(self) -> None:
        _require_enum(self.technique, Technique, "technique")
        if self.technique == Technique.UNKNOWN:
            raise ValueError(
                "InvocationEvidence.technique must be known at construction; UNKNOWN is forbidden"
            )
        if self.protocol is not None:
            _require_enum(self.protocol, PortProtocol, "protocol")
        # Protocol/technique consistency mirrors context invariants I1–I3
        if self.technique in (Technique.TCP_CONNECT, Technique.TCP_SYN):
            if self.protocol != PortProtocol.TCP:
                raise ValueError("I1-mirror: TCP technique requires protocol == TCP")
        elif self.technique == Technique.UDP:
            if self.protocol != PortProtocol.UDP:
                raise ValueError("I2-mirror: UDP technique requires protocol == UDP")
        elif self.technique in (Technique.OS, Technique.DISCOVERY):
            if self.protocol is not None:
                raise ValueError("I3-mirror: OS/DISCOVERY technique requires protocol is None")
        # scope
        object.__setattr__(
            self, "requested_scope",
            _canonical_scope_or_none(self.requested_scope, "requested_scope"),
        )
        if self.protocol is None and self.requested_scope is not None:
            raise ValueError("requested_scope must be None when protocol is None")
        # targets: reject a bare string, then make a defensive tuple copy
        if isinstance(self.requested_targets, (str, bytes)) or not hasattr(
            self.requested_targets, "__iter__"
        ):
            raise TypeError("requested_targets: expected an iterable of target strings")
        raw_targets = tuple(self.requested_targets)
        for i, t in enumerate(raw_targets):
            _require_str(t, f"requested_targets[{i}]")
        if not raw_targets:
            raise ValueError("requested_targets must not be empty")
        # The caller supplies the canonical address strings; this pure type
        # neither resolves names nor performs network-based canonicalization.
        object.__setattr__(self, "requested_targets", raw_targets)
```

### 1.3 Invariants de construction

| ID | Condition | Erreur |
|---|---|---|
| IE-1 | `technique != UNKNOWN` | `ValueError` |
| IE-2 | TCP technique => `protocol == TCP` | `ValueError` |
| IE-3 | UDP technique => `protocol == UDP` | `ValueError` |
| IE-4 | OS/DISCOVERY => `protocol is None` | `ValueError` |
| IE-5 | `protocol is None` => `requested_scope is None` | `ValueError` |
| IE-6 | `requested_scope` canonique ou `None` | `ValueError` |
| IE-7 | `requested_targets` non vide, chaque élément str non vide | `ValueError` |

### 1.4 Ce que `InvocationEvidence` ne prouve pas

- Il ne prouve pas que Nmap a réussi ni que les cibles étaient joignables.
- Il ne prouve pas que le scope a été effectivement couvert.
- Il ne prouve pas la technique **effective** (seulement la technique **demandée**).
- La distinction demandée/effective est résolue par `certify_tcp_run` via le XML.

### 1.5 Représentation des situations dégradées

`InvocationEvidence` est toujours construit **avant** l'exécution. Il n'existe aucun `InvocationEvidence` pour une interruption (`ScanInterrupted`) car l'exception se propage avant que `run_process_raw` ne retourne. Les situations d'interruption et d'échec sont représentées dans `RunCertificate`.

---

## 2. `RunCertificate`

### 2.1 Rôle

`RunCertificate` est la projection immuable du résultat d'une invocation Nmap TCP, produite uniquement par `certify_tcp_run`. Il expose deux niveaux de qualification distincts et indépendants :

- **`process_finished`** : preuve de terminaison normale : `raw.returncode == 0`, `timed_out is False`, `cancelled is False`, `launch_error is None`, XML parsable avec racine `nmaprun`, et exactement un `runstats/finished` portant explicitement `exit="success"`. Un code retour `None` reste inconnu et ne satisfait jamais cette condition.
- **`coverage_certified`** : tous les critères de couverture globale sont satisfaits (liste de cibles demandées non vide, clés de `per_target` exactement égales aux cibles demandées, toutes certifiées, comptabilité cohérente, scope démontré et technique explicitement confirmée).

Un run peut être `process_finished=True, coverage_certified=False` (hôte down, scaninfo contradictoire, comptabilité incorrecte, etc.).

`RunCertificate` est la **seule source autorisée** de complétude pour les observations TCP. L'adaptateur (lot 3) copiera `RunCertificate.completeness` dans `ScanContextBase.completeness` ; il ne recalcule pas la complétude indépendamment.

### 2.2 Dataclass

**Fichier** : `core/scan_context.py`, inséré après `InvocationEvidence`

```python
@dataclass(frozen=True, slots=True)
class RunCertificate:
    """Immutable result of certify_tcp_run().

    process_finished: rc==0, parsable XML, single runstats/finished success.
    coverage_certified: ALL global + per-target criteria satisfied.

    per_target maps each requested canonical target to its TargetCoverage.
    It is populated regardless of process_finished: even a failed run may
    have partial per-target presence if the XML was parseable.

    degradation: deduplicated, sorted by (code, target or '').
    target=None means a global defect; global defect => no target certified.
    """
    process_finished: bool
    coverage_certified: bool
    per_target: Mapping[str, TargetCoverage]   # MappingProxyType after init
    degradation: Tuple[CertificationDefect, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.process_finished, bool):
            raise TypeError(
                f"process_finished: expected bool, got {type(self.process_finished).__name__}"
            )
        if not isinstance(self.coverage_certified, bool):
            raise TypeError(
                f"coverage_certified: expected bool, got {type(self.coverage_certified).__name__}"
            )
        if self.coverage_certified and not self.process_finished:
            raise ValueError("coverage_certified requires process_finished")
        # per_target: defensive copy -> MappingProxyType
        if not isinstance(self.per_target, Mapping):
            raise TypeError(
                f"per_target: expected Mapping, got {type(self.per_target).__name__}"
            )
        frozen = {}
        for key, value in self.per_target.items():
            _require_str(key, "per_target key")
            if not isinstance(value, TargetCoverage):
                raise TypeError(
                    f"per_target[{key!r}]: expected TargetCoverage, "
                    f"got {type(value).__name__}"
                )
            frozen[key] = value
        object.__setattr__(self, "per_target", MappingProxyType(dict(frozen)))
        # degradation: validate, defensive copy, deduplicate and sort
        validated_degradation = _tuple_of(
            self.degradation, "degradation", _require_defect
        )
        object.__setattr__(
            self, "degradation", _cert_sort_defects(list(validated_degradation))
        )
        # Consistency invariants
        if self.coverage_certified:
            if not self.per_target:
                raise ValueError(
                    "coverage_certified=True requires at least one per_target entry"
                )
            for t, cov in self.per_target.items():
                if not cov.certified:
                    raise ValueError(
                        f"coverage_certified=True but per_target[{t!r}].certified=False"
                    )
            if self.degradation:
                raise ValueError(
                    "coverage_certified=True must not carry degradation defects"
                )

    @property
    def completeness(self) -> Completeness:
        """Derived Completeness enum for ScanContextBase.completeness."""
        if self.coverage_certified:
            return Completeness.COMPLETE
        codes = {d.code for d in self.degradation}
        if "LAUNCH_ERROR" in codes:
            return Completeness.FAILED
        if "TIMEOUT" in codes:
            return Completeness.TIMEOUT
        if "RC_NONZERO" in codes:
            return Completeness.FAILED
        if "CANCELLED" in codes:
            return Completeness.CANCELLED
        if "RC_UNKNOWN" in codes or "RUNSTATS_EXIT_MISSING" in codes:
            return Completeness.UNKNOWN
        return Completeness.INCOMPLETE
```

### 2.3 Invariants de `RunCertificate`

| ID | Condition | Erreur |
|---|---|---|
| RC-1 | `coverage_certified` => `process_finished` | `ValueError` |
| RC-2 | `coverage_certified` => `per_target` non vide et tous `per_target[t].certified == True` | `ValueError` |
| RC-3 | `coverage_certified` => `degradation == ()` | `ValueError` |
| RC-4 | `per_target` : MappingProxyType, clés str, valeurs `TargetCoverage` | `TypeError` |
| RC-5 | `degradation` : tuple immuable de `CertificationDefect` | `TypeError` |
| RC-6 | `certify_tcp_run` garantit `set(per_target) == set(invocation.requested_targets)` avant tout certificat positif; le constructeur n’a pas besoin d’un nouveau champ public de cibles attendues | vérification par la fonction |

### 2.4 Codes de défaut normalisés

`target=None` pour un défaut global ; `target=<adresse>` pour un défaut par cible.  
Déduplication et tri par `(code, target or "")`.

| Code | G/L | Signification |
|---|---|---|
| `CANCELLED` | G | `raw.cancelled is True` |
| `LAUNCH_ERROR` | G | `raw.launch_error is not None` |
| `TIMEOUT` | G | `raw.timed_out is True` |
| `RC_NONZERO` | G | Code retour connu et différent de zéro; le processus a échoué |
| `RC_UNKNOWN` | G | `raw.returncode is None` sans cause plus précise; ne permet pas d’établir succès ou échec |
| `XML_UNPARSEABLE` | G | XML absent, malformé, ou racine non `nmaprun` |
| `XML_MISSING_ROOT_ATTRS` | G | `scanner`, `version`, `xmloutputversion` manquants |
| `RUNSTATS_MISSING` | G | `runstats/finished` absent ou présent plusieurs fois |
| `RUNSTATS_EXIT_MISSING` | G | unique `runstats/finished` sans attribut `exit` |
| `RUNSTATS_NOT_SUCCESS` | G | `finished/@exit` présent et différent de `"success"` |
| `RUNSTATS_HOSTS_MISSING` | G | `runstats/hosts` absent |
| `RUNSTATS_HOSTS_INCONSISTENT` | G | `total != up+down` ou valeurs non entières >= 0 |
| `SCANINFO_MISSING` | G | Aucun `scaninfo[@protocol="tcp"]` |
| `SCANINFO_TYPE_MISMATCH` | G | `scaninfo/@type` connu contredit la technique demandée |
| `SCANINFO_TYPE_MISSING` | G | `scaninfo/@type` absent; technique non confirmée |
| `SCANINFO_TYPE_UNKNOWN` | G | `scaninfo/@type` non reconnu; technique non confirmée |
| `SCANINFO_NUMSERVICES_CONFLICT` | G | Plusieurs `scaninfo` TCP avec `numservices` discordants |
| `SCANINFO_NUMSERVICES_INVALID` | G | `numservices` absent, non entier ou hors `MIN_PORT..MAX_PORT` |
| `ARGS_CONTRADICTION` | G | `nmaprun/@args` présent avec flag de technique contradictoire exact |
| `SCOPE_UNKNOWN` | G | Scope TCP demandé absent/invalide |
| `SCOPE_NUMSERVICES_MISMATCH` | G | `numservices != cardinalité du scope TCP demandé` |
| `SCOPE_SERVICES_MISSING` | G | `scaninfo/@services` absent |
| `SCOPE_SERVICES_INVALID` | G | `scaninfo/@services` présent mais non valide |
| `SCOPE_SERVICES_MISMATCH` | G | `scaninfo/@services` valide mais différent du scope demandé |
| `TARGET_ABSENT` | L | Adresse demandée absente d’un inventaire interprétable uniquement |
| `TARGET_UNKNOWN` | L | Absence non concluante ou absence d’arbre interprétable; présence inconnue |
| `TARGET_AMBIGUOUS` | L | Adresse demandée présente plusieurs fois, y compris deux fois dans un même hôte |
| `TARGET_DOWN` | L | `host/status/@state="down"` explicite |
| `TARGET_STATE_UNKNOWN` | L | `<status>`/`@state` absent ou état non reconnu; jamais UP |
| `TARGET_TIMEDOUT` | L | `host/@timedout="true"` |
| `PORT_COUNT_EXCESSIVE` | L | `n_ports + extraports_count > numservices` |
| `PORT_COUNT_INSUFFICIENT` | L | `n_ports + extraports_count < numservices` |
| `PORT_DUPLICATED` | L | Même `portid` TCP présent deux fois |
| `PORT_PROTOCOL_MISMATCH` | L | Élément `<port>` d’un protocole autre que TCP dans ce certificat |
| `PORT_ID_INVALID` | L | `portid` absent, non entier ASCII ou hors plage 1..65535 |
| `PORT_OUT_OF_SCOPE` | L | `scope_contains(...) is False` |
| `PORT_SCOPE_UNKNOWN` | L | `scope_contains(...) is None`; appartenance non établie |
| `PORT_STATE_INCOMPLETE` | L | `<state>` sans `state`, `reason` ou `reason_ttl` |
| `EXTRAPORTS_INVALID` | L | `<extraports>` sans `state` ou `count` valide |
| `GLOBAL_DEFECT_PRESENT` | L | Cible UP mais défaut global bloque la certification |

---

## 3. `certify_tcp_run`

### 3.1 Signature

```python
def certify_tcp_run(
    raw: RawNmapResult,
    invocation: InvocationEvidence,
) -> RunCertificate:
    ...
```

**Pure** : aucun I/O, aucun processus, aucun état global. Idempotente : mêmes entrées => même sortie.  
Ne lève jamais d'exception non contractuelle : tous les cas dégradés produisent un `RunCertificate` avec `coverage_certified=False`; `process_finished` reflète séparément les seules preuves de terminaison définies en §2.1.  
`TypeError` levé immédiatement pour types incorrects de `raw` ou `invocation`.  
**Ne propage jamais `ScanInterrupted`** : `certify_tcp_run` ne peut pas la recevoir car `run_process_raw` la propage avant de retourner un résultat.

**Restriction du lot 2** : uniquement `TCP_CONNECT` et `TCP_SYN`. Pour UDP/OS/DISCOVERY => `ValueError`.

### 3.2 Helpers internes requis

Ajouter dans `core/scan_context.py` (fonctions privées préfixées `_cert_`) :

```python
def _cert_parse_int_attr(
    elem: "ET.Element", attr: str, minimum: int = 0,
    maximum: Optional[int] = None,
) -> Optional[int]:
    """Parse an integer XML attribute; return None if absent or out of bounds."""
    raw = elem.get(attr)
    if raw is None:
        return None
    raw = raw.strip()
    if not raw.isdigit():
        return None
    value = int(raw)
    if value < minimum:
        return None
    if maximum is not None and value > maximum:
        return None
    return value


def _cert_sort_defects(
    defects: list,
) -> Tuple[CertificationDefect, ...]:
    """Deduplicate by (code, target or '') and sort deterministically."""
    seen: dict = {}
    for d in defects:
        key = (d.code, d.target or "")
        if key not in seen:
            seen[key] = d
    return tuple(seen[k] for k in sorted(seen.keys()))


def _cert_scope_port_count(scope: Optional[str]) -> int:
    """Number of ports in a canonical scope string; 0 if invalid/absent."""
    intervals = _parse_canonical_scope(scope)
    if intervals is None:
        return 0
    return sum(hi - lo + 1 for lo, hi in intervals)


def _cert_tokenize_nmap_args(args: str) -> Tuple[str, ...]:
    """Tokenize Nmap's quoted @args conservatively; never search substrings."""
    try:
        return tuple(shlex.split(args, posix=True))
    except ValueError:
        return ()


```

Le helper `_cert_unknown_per_target` est spécifié complètement en §3.4 avec `_cert_per_target_from_xml`.

Note : `_parse_canonical_scope` est déjà définie dans `scan_context.py` (ligne 268).  
`ET` : `import xml.etree.ElementTree as ET` à ajouter en tête de fichier si absent. Ajouter aussi `import shlex` pour `_cert_tokenize_nmap_args`.

### 3.3 Algorithme étape par étape

```python
def certify_tcp_run(raw: RawNmapResult, invocation: InvocationEvidence) -> RunCertificate:
    # --- Préconditions de type ---
    if not isinstance(raw, RawNmapResult):
        raise TypeError(f"raw: expected RawNmapResult, got {type(raw).__name__}")
    if not isinstance(invocation, InvocationEvidence):
        raise TypeError(f"invocation: expected InvocationEvidence, got {type(invocation).__name__}")
    if invocation.technique not in (Technique.TCP_CONNECT, Technique.TCP_SYN):
        raise ValueError(
            f"certify_tcp_run supports only TCP techniques, got {invocation.technique}"
        )
```

**Règle de contrôle — aucun retour anticipé avant collecte des faits.** Le certificateur collecte d’abord les défauts de processus; si `raw.stdout` contient un XML parsable, il continue l’analyse pour préserver les présences et faits locaux observables, même si le code retour, le timeout, l’annulation ou le lancement invalident le run. Tout défaut global interdit `coverage_certified` et toute certification locale, mais n’efface pas une présence UP/DOWN explicitement établie. Si aucun arbre interprétable n’est disponible, chaque cible reçoit une entrée UNKNOWN.

**Étape 1 — défauts de processus, sans retour immédiat**

```python
    defects: list = []
    process_status_valid = True

    if raw.cancelled:
        defects.append(CertificationDefect("CANCELLED", None))
        process_status_valid = False
    if raw.launch_error is not None:
        defects.append(CertificationDefect("LAUNCH_ERROR", None))
        process_status_valid = False
    if raw.timed_out:
        defects.append(CertificationDefect("TIMEOUT", None))
        process_status_valid = False
    if raw.returncode is None:
        process_status_valid = False
        # Ajouter RC_UNKNOWN seulement si aucune cause de processus plus précise
        # (timeout, annulation ou échec de lancement) n'est déjà connue.
        if not (raw.cancelled or raw.launch_error is not None or raw.timed_out):
            defects.append(CertificationDefect("RC_UNKNOWN", None))
    elif raw.returncode != 0:
        defects.append(CertificationDefect("RC_NONZERO", None))
        process_status_valid = False
```

`RC_UNKNOWN` ne signifie pas `FAILED`; la propriété `RunCertificate.completeness` retourne `Completeness.UNKNOWN` si ce défaut est présent. Timeout, annulation, erreur de lancement et code non nul conservent leurs causes propres selon la priorité déjà définie dans la propriété.

**Étape 2 — parsing XML, présence de l’arbre et `process_finished`**

```python
    root = None
    try:
        root = ET.fromstring(raw.stdout or "")
    except ET.ParseError:
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))

    if root is not None and root.tag != "nmaprun":
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))
        root = None

    finished_ok = False
    if root is not None:
        finished_elems = root.findall("runstats/finished")
        if len(finished_elems) != 1:
            defects.append(CertificationDefect("RUNSTATS_MISSING", None))
        else:
            exit_value = finished_elems[0].get("exit")
            if exit_value is None:
                defects.append(CertificationDefect("RUNSTATS_EXIT_MISSING", None))
            elif exit_value != "success":
                defects.append(CertificationDefect("RUNSTATS_NOT_SUCCESS", None))
            else:
                finished_ok = True

    process_finished = root is not None and process_status_valid and finished_ok
```

Une seule condition établit `process_finished=True` : `raw.returncode == 0`, aucun indicateur de timeout/annulation/lancement, arbre parsable `nmaprun`, exactement un `finished` et `exit="success"` explicitement présent. `runstats/hosts`, `scaninfo` et la couverture n’entrent pas dans ce booléen.

**Étape 3 — éléments globaux XML**

Si `root is not None`, poursuivre tous les contrôles même si `process_finished` est faux :

```python
    hosts_counts_valid = False
    inventory_interpretable = False
    if root is not None:
        for attr in ("scanner", "version", "xmloutputversion"):
            if not root.get(attr):
                defects.append(CertificationDefect("XML_MISSING_ROOT_ATTRS", None))
                break

        hosts_elem = root.find("runstats/hosts")
        hosts_counts_valid = False
        if hosts_elem is None:
            defects.append(CertificationDefect("RUNSTATS_HOSTS_MISSING", None))
        else:
            total = _cert_parse_int_attr(hosts_elem, "total", minimum=0)
            up = _cert_parse_int_attr(hosts_elem, "up", minimum=0)
            down = _cert_parse_int_attr(hosts_elem, "down", minimum=0)
            hosts_counts_valid = (
                total is not None and up is not None and down is not None
                and total == up + down
            )
            if not hosts_counts_valid:
                defects.append(CertificationDefect("RUNSTATS_HOSTS_INCONSISTENT", None))
```

`inventory_interpretable` est calculé après l’ensemble des contrôles globaux et vaut vrai uniquement si `process_finished`, `hosts_counts_valid` et l’absence de tout défaut global sont établis. Ce critère distinct est utilisé uniquement pour conclure qu’une adresse absente des éléments `<host>` est `ABSENT`. Si le run est globalement incomplet (y compris défaut scaninfo, scope ou args), une cible non retrouvée reste `UNKNOWN`; les éléments d’adresse et états explicitement présents restent conservés.

**Étape 4 — `scaninfo` TCP, technique et scope**

```python
    scaninfo_tcp = (
        [e for e in root.findall("scaninfo") if e.get("protocol") == "tcp"]
        if root is not None else []
    )
    numservices: Optional[int] = None
    technique_confirmed = False

    # --- scope demandé : évalué indépendamment de la présence de scaninfo ---
    scope = invocation.requested_scope
    scope_count = _cert_scope_port_count(scope)
    scope_confirmed = scope is not None and scope_count > 0
    if not scope_confirmed:
        defects.append(CertificationDefect("SCOPE_UNKNOWN", None))

    if not scaninfo_tcp:
        defects.append(CertificationDefect("SCANINFO_MISSING", None))
    else:
        ns_values = set()
        numservices_parse_failed = False
        for e in scaninfo_tcp:
            ns = _cert_parse_int_attr(e, "numservices", minimum=1, maximum=MAX_PORT)
            if ns is None:
                numservices_parse_failed = True
                defects.append(CertificationDefect("SCANINFO_NUMSERVICES_INVALID", None))
            else:
                ns_values.add(ns)
        if len(ns_values) > 1:
            defects.append(CertificationDefect("SCANINFO_NUMSERVICES_CONFLICT", None))
        elif len(ns_values) == 1 and not numservices_parse_failed:
            numservices = next(iter(ns_values))
        # La cardinalité du scope et l'égalité de @services sont deux
        # conditions distinctes et cumulatives.
        if numservices is not None and scope_confirmed and numservices != scope_count:
            defects.append(CertificationDefect("SCOPE_NUMSERVICES_MISMATCH", None))

        expected_type = "connect" if invocation.technique == Technique.TCP_CONNECT else "syn"
        type_values = [e.get("type") for e in scaninfo_tcp]
        if any(value is None for value in type_values):
            defects.append(CertificationDefect("SCANINFO_TYPE_MISSING", None))
        known_types = {"connect", "syn", "ping"}
        if any(value is not None and value not in known_types for value in type_values):
            defects.append(CertificationDefect("SCANINFO_TYPE_UNKNOWN", None))
        if any(
            value is not None and value in known_types and value != expected_type
            for value in type_values
        ):
            defects.append(CertificationDefect("SCANINFO_TYPE_MISMATCH", None))
        if all(value == expected_type for value in type_values):
            technique_confirmed = True

        for e in scaninfo_tcp:
            services_raw = e.get("services")
            services_sig = normalize_ports(services_raw) if services_raw is not None else None
            if services_raw is None:
                defects.append(CertificationDefect("SCOPE_SERVICES_MISSING", None))
            elif services_sig is None:
                defects.append(CertificationDefect("SCOPE_SERVICES_INVALID", None))
            elif scope_confirmed and services_sig != scope:
                defects.append(CertificationDefect("SCOPE_SERVICES_MISMATCH", None))
            # Scope non confirmé : l'égalité n'est pas jugeable; le défaut
            # global SCOPE_UNKNOWN porte déjà la cause.
```

Tous les `scaninfo` TCP doivent confirmer le même `numservices`, le type attendu et les mêmes services exacts. Type attendu explicite = confirmation; autre type TCP connu (`connect`/`syn`) = contradiction; attribut absent = preuve manquante; autre valeur = inconnue. `ping` est toujours refusé et relève de la contradiction/incompatibilité connue. Un type absent ou inconnu ne confirme pas la technique. La cardinalité `numservices == _cert_scope_port_count(requested_scope)` et l’égalité de `services` canonique avec le scope sont des conditions distinctes et cumulatives.

**Étape 5 — corroboration prudente de `nmaprun/@args`**

`nmaprun/@args` est une chaîne d’arguments cités par Nmap. Reconnaître les flags uniquement comme jetons complets après tokenisation de cette représentation (pas par recherche de sous-chaîne). La tokenisation n’a qu’un rôle de corroboration conservative : elle n’extrait ni ne reconstruit l’invocation attestée.

```python
    args_str = root.get("args", "") if root is not None else ""
    if args_str:
        args_tokens = _cert_tokenize_nmap_args(args_str)
        if (invocation.technique == Technique.TCP_CONNECT and "-sS" in args_tokens):
            defects.append(CertificationDefect("ARGS_CONTRADICTION", None))
        elif (invocation.technique == Technique.TCP_SYN and "-sT" in args_tokens):
            defects.append(CertificationDefect("ARGS_CONTRADICTION", None))
```

`_cert_tokenize_nmap_args` doit être minimal et déterministe pour la forme citée par Nmap (par exemple `shlex.split`, sans shell ni exécution); sur erreur de tokenisation, ne pas conclure à une contradiction sur la base d’une sous-chaîne. Une vraie contradiction reste un défaut global.

**Étape 6 — présence par cible et refus de certification sur défaut global**

```python
    has_global_defect = any(d.target is None for d in defects)
    inventory_interpretable = (
        process_finished and hosts_counts_valid and not has_global_defect
    )

    if root is None:
        per_target = _cert_unknown_per_target(invocation, defects)
    else:
        global_defect_codes = {d.code for d in defects if d.target is None}
        per_target = _cert_per_target_from_xml(
            root, invocation, defects, numservices=numservices,
            global_defect_codes=global_defect_codes,
            inventory_interpretable=inventory_interpretable,
            scope_confirmed=scope_confirmed,
        )

    # La fonction seule connaît le jeu exact des cibles attendues.
    targets_expected = set(invocation.requested_targets)
    if set(per_target) != targets_expected:
        raise AssertionError("internal error: per_target keys differ from requested_targets")

    coverage_certified = (
        process_finished
        and not has_global_defect
        and technique_confirmed
        and scope_confirmed
        and numservices is not None
        and bool(targets_expected)
        and len(per_target) == len(targets_expected)
        and all(per_target[t].certified for t in invocation.requested_targets)
    )

    return RunCertificate(
        process_finished=process_finished,
        coverage_certified=coverage_certified,
        per_target=per_target,
        degradation=_cert_sort_defects(defects),
    )
```

Le contrôle d’exhaustivité des clés est une invariant interne de la fabrique; la forme approuvée de `RunCertificate` ne reçoit aucun champ public supplémentaire. Un défaut global empêche la certification de chaque cible UP, mais n’altère pas sa `presence`. Les défauts locaux restent isolés à leur cible.

### 3.4 Helper `_cert_per_target_from_xml`

Ce helper construit une entrée pour **chaque** cible demandée. Il ne déduit `ABSENT` que si l’inventaire permet cette conclusion : `process_finished=True` et `runstats/hosts` cohérent. Si une cible n’est pas retrouvée dans un XML partiel/incomplet, sa présence est `UNKNOWN`, jamais `ABSENT`. Pour un élément `<host>` retrouvé, la présence est déterminée séparément de la validité du processus et de la couverture : `up`/`down` explicites restent des faits conservés même si un défaut global interdit la certification.

```python
def _cert_unknown_per_target(
    invocation: InvocationEvidence, defects: list,
) -> dict[str, TargetCoverage]:
    """Return UNKNOWN entries when no interpretable nmaprun tree is available."""
    result = {}
    for target in invocation.requested_targets:
        defect = CertificationDefect("TARGET_UNKNOWN", target)
        result[target] = TargetCoverage(TargetPresence.UNKNOWN, False, (defect,))
        defects.append(defect)
    return result


def _cert_per_target_from_xml(
    root: "ET.Element",
    invocation: InvocationEvidence,
    defects: list,
    numservices: Optional[int] = None,
    global_defect_codes: Optional[set] = None,
    inventory_interpretable: bool = False,
    scope_confirmed: bool = False,
) -> dict[str, TargetCoverage]:
    """Preserve per-target presence; certify only explicit UP plus valid coverage."""
    global_defect_codes = global_defect_codes or set()
    per_target: dict[str, TargetCoverage] = {}

    for target in invocation.requested_targets:
        matches = [
            (h, a) for h in root.findall("host") for a in h.findall("address")
            if a.get("addr") == target
        ]
        if not matches:
            code = "TARGET_ABSENT" if inventory_interpretable else "TARGET_UNKNOWN"
            presence = TargetPresence.ABSENT if inventory_interpretable else TargetPresence.UNKNOWN
            defect = CertificationDefect(code, target)
            defects.append(defect)
            per_target[target] = TargetCoverage(presence, False, (defect,))
            continue

        if len(matches) > 1:
            defect = CertificationDefect("TARGET_AMBIGUOUS", target)
            defects.append(defect)
            per_target[target] = TargetCoverage(
                TargetPresence.AMBIGUOUS, False, (defect,)
            )
            continue

        host_elem = matches[0][0]
        status = host_elem.find("status")
        state = status.get("state") if status is not None else None

        if state == "down":
            local_defects = [CertificationDefect("TARGET_DOWN", target)]
            presence = TargetPresence.DOWN
        elif state == "up":
            local_defects = []
            presence = TargetPresence.UP
        else:
            local_defects = [CertificationDefect("TARGET_STATE_UNKNOWN", target)]
            presence = TargetPresence.UNKNOWN

        if presence == TargetPresence.UP:
            if host_elem.get("timedout") == "true":
                local_defects.append(CertificationDefect("TARGET_TIMEDOUT", target))
            if global_defect_codes:
                local_defects.append(CertificationDefect("GLOBAL_DEFECT_PRESENT", target))
            # Run the local checks even when a global defect exists so established
            # local defects are retained. A global defect still prevents certification.
            if numservices is not None and scope_confirmed:
                local_defects.extend(
                    _cert_check_port_table(host_elem, invocation, numservices, target)
                )
            # Sinon la table n'est pas vérifiable : la cause est déjà un défaut
            # global (SCANINFO_NUMSERVICES_INVALID / SCOPE_UNKNOWN) et
            # GLOBAL_DEFECT_PRESENT a déjà été ajouté. Une cause globale ne doit
            # pas être déguisée en défaut local.

        defects.extend(local_defects)
        certified = presence == TargetPresence.UP and not local_defects
        per_target[target] = TargetCoverage(
            presence=presence, certified=certified, defects=tuple(local_defects)
        )

    return per_target
```

### 3.5 Helper `_cert_check_port_table`

Toute entrée `<port>` rencontrée dans un run TCP est vérifiée. Une entrée non-TCP ou mal formée ne peut pas être ignorée silencieusement ni contribuer à la cardinalité TCP. `scope_contains()` est traité en trois états : `True` compte comme appartenance démontrée; `False` est `PORT_OUT_OF_SCOPE`; `None` est `PORT_SCOPE_UNKNOWN`, jamais une appartenance.

```python
def _cert_check_port_table(
    host_elem: "ET.Element",
    invocation: InvocationEvidence,
    numservices: int,
    target: str,
) -> list[CertificationDefect]:
    local: list[CertificationDefect] = []
    ports_elem = host_elem.find("ports")
    n_explicit = 0
    n_extra = 0
    seen_portids: set[int] = set()

    if ports_elem is not None:
        for port in ports_elem.findall("port"):
            if port.get("protocol") != "tcp":
                local.append(CertificationDefect("PORT_PROTOCOL_MISMATCH", target))
                continue
            portid_raw = port.get("portid")
            if (portid_raw is None or not portid_raw.isascii()
                    or not portid_raw.isdigit()):
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue
            portid = int(portid_raw)
            if not is_valid_port(portid):
                local.append(CertificationDefect("PORT_ID_INVALID", target))
                continue

            in_scope = scope_contains(invocation.requested_scope, portid)
            if in_scope is False:
                local.append(CertificationDefect("PORT_OUT_OF_SCOPE", target))
                continue
            if in_scope is None:
                local.append(CertificationDefect("PORT_SCOPE_UNKNOWN", target))
                continue
            if portid in seen_portids:
                local.append(CertificationDefect("PORT_DUPLICATED", target))
                continue
            seen_portids.add(portid)
            n_explicit += 1

            state_elem = port.find("state")
            if state_elem is None or any(
                state_elem.get(attr) is None for attr in ("state", "reason", "reason_ttl")
            ):
                local.append(CertificationDefect("PORT_STATE_INCOMPLETE", target))

        for ep in ports_elem.findall("extraports"):
            count = _cert_parse_int_attr(ep, "count", minimum=0)
            state = ep.get("state")
            if count is None or not state:
                local.append(CertificationDefect("EXTRAPORTS_INVALID", target))
            else:
                n_extra += count

    total = n_explicit + n_extra
    if total > numservices:
        local.append(CertificationDefect("PORT_COUNT_EXCESSIVE", target))
    elif total < numservices:
        local.append(CertificationDefect("PORT_COUNT_INSUFFICIENT", target))

    # A malformed entry cannot be ignored while a different entry happens to
    # balance the counts. The table only certifies if every encountered entry
    # was individually valid and the exact count matches.
    return local
```

### 3.6 Règles impératives

1. **`ScanInterrupted` ne peut jamais atteindre `certify_tcp_run`** : la gestion défensive de `raw.cancelled=True` suffit.
2. **`CLOSED` jamais déduit d'une absence** : `certify_tcp_run` ne produit aucune `PortObservation`.
3. **Un agrégat `<extraports>` ne prouve jamais un état individuel**.
4. **Défaut global => aucune cible certifiée** (via `GLOBAL_DEFECT_PRESENT`).
5. **Défaut local d'une cible n'affecte pas les autres cibles**.
6. **`per_target` est toujours peuplé pour chaque adresse de `invocation.requested_targets`**, même en cas d'échec global.

---

## 4. Propagation de `ScanInterrupted` (FU-04)

### 4.1 Frontière de responsabilité

```
run_process_raw(cmd, timeout, should_stop=...) --> RawNmapResult  [propage ScanInterrupted]
                        |
     ScanInterrupted est levée ICI si should_stop() retourne True
     Elle ne retourne PAS de RawNmapResult
                        |
certify_tcp_run(raw, invocation)                [reçoit uniquement un RawNmapResult]
     --> jamais appelée en cas d'interruption réelle
```

`process_control.py` lignes 134–136 confirment : `ScanInterrupted` est re-levée sans modification, jamais convertie en `RawNmapResult`.

### 4.2 Ce que le lot 2 fait

`certify_tcp_run` gère le cas défensif `raw.cancelled=True` en enregistrant le défaut global `CANCELLED` et en invalidant `process_finished`, sans retour anticipé. C'est une protection contre une frontière de capture externe qui fabriquerait un contexte `CANCELLED`. Si `raw.stdout` contient un XML parsable, l'analyse se poursuit pour conserver les faits locaux (présence, états de ports), mais aucune cible n'est certifiée et `coverage_certified` reste faux.

### 4.3 Ce que les adaptateurs (lot 3) devront faire

(Documenté ici pour l'implémenteur du lot 3 ; aucun code lot 2.)

Les adaptateurs devront :
1. Appeler `run_process_raw(cmd, timeout, should_stop=...)` exactement une fois.
2. Ne jamais envelopper cet appel dans un `except Exception` ou `except BaseException` qui convertirait `ScanInterrupted` en résultat.
3. Si traduction en exception scanner nécessaire (`TcpScanCancelled`, etc.) : `except ScanInterrupted as exc: ... raise`.
4. Construire un contexte CANCELLED séparément, après capture explicite, sans fabriquer un `RawNmapResult`.
5. Ne jamais appeler `certify_tcp_run` après avoir capturé une `ScanInterrupted`.

---

## 5. Contrat des tests

### 5.1 Localisation

Tous les tests du lot 2 sont ajoutés dans `tests/test_scan_context.py`, à la suite des tests lot 1.

### 5.2 Imports supplémentaires

```python
from core.scan_context import InvocationEvidence, RunCertificate, certify_tcp_run
from core.process_control import RawNmapResult
```

### 5.3 Fixture XML nominale

```python
NOMINAL_XML = """<nmaprun scanner="nmap" version="7.95" xmloutputversion="1.05">
  <scaninfo type="connect" protocol="tcp" numservices="1" services="443"/>
  <verbose level="0"/>
  <debugging level="0"/>
  <host>
    <status state="up" reason="user-set" reason_ttl="0"/>
    <address addr="10.0.0.1" addrtype="ipv4"/>
    <ports>
      <port protocol="tcp" portid="443">
        <state state="closed" reason="conn-refused" reason_ttl="0"/>
      </port>
    </ports>
  </host>
  <runstats>
    <finished time="1748476800" elapsed="0.01" exit="success"/>
    <hosts up="1" down="0" total="1"/>
  </runstats>
</nmaprun>"""

def make_raw(stdout="", returncode=0, timed_out=False,
             launch_error=None, cancelled=False) -> RawNmapResult:
    return RawNmapResult(
        argv_redacted=("nmap",), returncode=returncode, stdout=stdout,
        stderr_redacted="", timed_out=timed_out, cancelled=cancelled,
        launch_error=launch_error, duration=0.1,
    )

def make_inv(technique=Technique.TCP_CONNECT, protocol=PortProtocol.TCP,
             scope="443", targets=("10.0.0.1",)) -> InvocationEvidence:
    return InvocationEvidence(
        technique=technique, protocol=protocol,
        requested_scope=scope, requested_targets=tuple(targets),
    )
```

### 5.4 Matrice de tests

Les tests T01–T40 pertinents sont conservés; T41–T51 donnent les scénarios complémentaires N01–N11 demandés. Un test marqué Fxx vérifie l’oracle correspondant du contrat R2.2 §C.7.3. Les attentes `ABSENT` requièrent un inventaire interprétable; sur XML globalement incomplet, la cible absente reste UNKNOWN.

Traçabilité des fixtures TCP de R2.2 §C.7.3 : F01/F04 → T01, F02 → T02, F03/F07 → T04, F05 → T05, F06 → T06, F08 → T07, F09 → T08, F10 → T09, F11 → T10, F12 → T20, F13 → T25, F14 → T24, F15 → T26, F16 → T03, F17 → T22, F22 → T15, F23 → T27, F24 → T18. F18 et F19 (sous-run OS) et F20/F21 (discovery) portent sur des sous-runs distincts : ils n’entrent pas dans le certificateur TCP du lot 2 et ne sont pas couverts par cette matrice.

| ID | Scénario | Résultat attendu | Invariant / lien |
|---|---|---|---|
| **T01** | XML nominal, run certifiable (F01, F04) | `process_finished=True`, couverture certifiée, cible UP certifiée, aucune dégradation | RC-1..6 |
| **T02** | `<extraports>` seul, compte exact (F02) | Couverture certifiée; aucun état individuel déduit | Cardinalité uniquement |
| **T03** | Deux `scaninfo` concordants (F16) | Couverture certifiée | Accord multi-scaninfo |
| **T04** | `extrareasons` sans `<ports>` individuels (F03, F07) | Couverture certifiée si cardinalité démontrée; aucun CLOSED individuel | Pas d’état inventé |
| **T05** | Compte excessif (F05) | Non certifié; `PORT_COUNT_EXCESSIVE` | Comptabilité |
| **T06** | Compte insuffisant (F06) | Non certifié; `PORT_COUNT_INSUFFICIENT` | Comptabilité |
| **T07** | Adresse absente dans inventaire interprétable (F08) | `ABSENT`, non certifiée | ABSENT ≠ CLOSED |
| **T08** | Hôte explicitement down (F09) | `DOWN`, non certifiée | DOWN ≠ ports fermés |
| **T09** | XML tronqué (F10) | Non terminé, `XML_UNPARSEABLE`; chaque cible UNKNOWN | UNKNOWN ≠ FAILED |
| **T10** | XML malformé (F11) | Non terminé, `XML_UNPARSEABLE`; chaque cible UNKNOWN | |
| **T11** | `returncode=1` | `RC_NONZERO`; XML encore inspecté, faits connus conservés, non certifié | Pas de retour prématuré |
| **T12** | `launch_error` non None | `LAUNCH_ERROR`; cibles renseignées UNKNOWN si aucun XML exploitable | Cause conservée |
| **T13** | `timed_out=True` | `TIMEOUT`; faits XML explicites conservés, aucune certification | Timeout distinct |
| **T14** | `cancelled=True` | `CANCELLED`; faits XML s’ils existent préservés | Pas de Raw fabriqué en amont |
| **T15** | `runstats/finished` absent (F22) | `RUNSTATS_MISSING`, `process_finished=False` | |
| **T16** | Plusieurs `<finished>` | `RUNSTATS_MISSING`, non terminé | Un seul requis |
| **T17** | `exit="error"` | `RUNSTATS_NOT_SUCCESS`, non terminé | Échec explicite |
| **T18** | `total != up+down` (F24) | `RUNSTATS_HOSTS_INCONSISTENT`, couverture refusée | Compteurs cohérents |
| **T19** | `runstats/hosts` absent | `RUNSTATS_HOSTS_MISSING`; absence d’hôte non concluante | Inventaire requis pour ABSENT |
| **T20** | `type="syn"` avec invocation TCP_CONNECT (F12) | `SCANINFO_TYPE_MISMATCH`, couverture refusée | Contradiction connue |
| **T21** | `type="ping"` | Type refusé, couverture refusée | Ping n’est pas une preuve TCP |
| **T22** | `numservices` discordants (F17) | `SCANINFO_NUMSERVICES_CONFLICT` | Accord requis |
| **T23** | Attributs racine manquants | `XML_MISSING_ROOT_ATTRS`, couverture refusée | Structure requise |
| **T24** | Port explicitement hors scope (F14) | `PORT_OUT_OF_SCOPE` local, cible non certifiée | `scope_contains=False` |
| **T25** | Port dupliqué (F13) | `PORT_DUPLICATED` local | Unicité |
| **T26** | `<state>` sans `reason_ttl` (F15) | `PORT_STATE_INCOMPLETE` local | État structurel complet |
| **T27** | Deux cibles : première UP, seconde absente d’inventaire complet (F23) | Première UP/certifiée localement; seconde ABSENT; couverture globale fausse | Isolation par cible |
| **T28** | Défaut local sur seconde cible | Première certifiée; seconde non certifiée avec `PORT_DUPLICATED` | Défaut local isolé |
| **T29** | Défaut global + hôte explicitement UP | Présence UP conservée, certificat local faux avec `GLOBAL_DEFECT_PRESENT` | Défaut global bloque certification |
| **T30** | Technique UDP donnée à `certify_tcp_run` | `ValueError` | Périmètre TCP |
| **T31** | `RunCertificate` immuable | Affectation d’un champ lève `FrozenInstanceError` | Immutabilité |
| **T32** | `InvocationEvidence` immuable | Affectation d’un champ lève `FrozenInstanceError` | Immutabilité |
| **T33** | Copie défensive du dictionnaire `per_target` | Mutation source sans effet sur le certificat | Pas de vue vivante |
| **T34** | Idempotence | Entrées identiques => résultats égaux | Pureté |
| **T35** | `technique=UNKNOWN` refusée | `ValueError` | IE-1 |
| **T36** | Cibles vides refusées | `ValueError` | IE-7 |
| **T37** | Déduplication/tri des défauts | Défaut répété une fois, ordre déterministe | `_cert_sort_defects` |
| **T38** | Vrai flag contradictoire exact dans `@args` | `ARGS_CONTRADICTION` | Corroboration prudente |
| **T39** | Construction positive avec cible non certifiée | `ValueError` | RC-2 |
| **T40** | Fixture nominale TCP_SYN + `type="syn"` | Couverture certifiée | Technique confirmée |
| **T41 / N01** | XML nominal, `returncode=None`, indicateurs timeout/lancement/cancel faux | `process_finished=False`, couverture fausse, `RC_UNKNOWN`, complétude UNKNOWN; faits XML conservés | B1 |
| **T42 / N02** | `finished` unique sans `exit`; en variante `exit="success"` et `exit="error"` | Attribut absent : `RUNSTATS_EXIT_MISSING`, non terminé, complétude UNKNOWN; success seul termine; error donne `RUNSTATS_NOT_SUCCESS` | B2 |
| **T43 / N03** | `<status>` absent, `state` absent, `unknown` ou inattendu; variantes `up`/`down` | Inconnus => présence UNKNOWN et non certifiée; seuls `up`/`down` explicites donnent UP/DOWN | B3 |
| **T44 / N04** | Scope absent et membership TRUE/FALSE/UNKNOWN, portid invalide/hors plage | TRUE compte; FALSE donne OUT_OF_SCOPE; UNKNOWN donne PORT_SCOPE_UNKNOWN; scope absent bloque la couverture | B4 |
| **T45 / N05** | `services` absent/invalide/différent; `numservices` différent de cardinalité; scaninfo multiples discordants | Défaut explicite correspondant; couverture non certifiée | B4/B8 |
| **T46 / N06** | Retours dégradés avec cibles toujours présentes; XML partiel: cible UP/DOWN explicite et autre cible non retrouvée | `per_target` a exactement toutes les clés; UP/DOWN préservés; absente d’un run incomplet = UNKNOWN; XML illisible = UNKNOWN | B5 |
| **T47 / N07** | `RunCertificate(coverage_certified=True, per_target={})`; factory avec cible demandée omise | Construction directe vide refusée; fabrique vérifie l’égalité exacte des clés et ne peut produire un certificat positif incomplet | B6 |
| **T48 / N08** | `type` attendu, connu contradictoire, `ping`, absent et inconnu | Seul le type attendu explicite confirme; contradiction/missing/unknown restent distingués et bloquent la certification | B7 |
| **T49 / N09** | `<port protocol="udp">` dans run TCP; portid absent, non décimal, 0, 65536; table/extraports cardinalité | Défauts explicites, aucun élément invalide n’est ignoré/compté; agrégat ne produit aucune attribution individuelle | B8 |
| **T50 / N10** | `@args` avec `-sS` dans un nom de cible ou valeur sans jeton exact; puis vrai jeton `-sS`/`-sT` contradictoire | Sous-chaîne seule : pas de défaut; jeton exact contradictoire : `ARGS_CONTRADICTION` | P7 |
| **T51 / N11** | Mapping `per_target` immuable et copié; source targets mutée; `requested_targets` fourni comme chaîne | Le mapping reste inchangé/non modifiable; les cibles restent copiées; conteneur chaîne refusé | Immutabilité/IE-7 |

### 5.5 Statut de cette matrice

**Ces tests ne sont pas exécutés par la présente spécification.** La matrice décrit des attentes vérifiables ; le lot 2 n'existe pas encore dans `tests/test_scan_context.py`. Aucun résultat de test ne peut donc être annoncé pour T01–T51. Le volet DTD de chaque fixture est rapporté séparément (voir §7) et reste `NON PROUVÉ` jusqu'à exécution.

### 5.6 Non-régression lot 1

```bash
cd /home/anonymous/sentinelX && \
  venv/bin/python -m pytest tests/test_scan_context.py --tb=short -q
```

Tous les tests lot 1 passent sans modification.

---

## 6. Résumé des fichiers

### Modifiés (extensions pures)

| Fichier | Symboles ajoutés |
|---|---|
| `core/scan_context.py` | `InvocationEvidence`, `RunCertificate`, `certify_tcp_run`, `_cert_parse_int_attr`, `_cert_sort_defects`, `_cert_scope_port_count`, `_cert_tokenize_nmap_args`, `_cert_unknown_per_target`, `_cert_per_target_from_xml`, `_cert_check_port_table` |
| `tests/test_scan_context.py` | `NOMINAL_XML`, `make_raw`, `make_inv`, classes `TestInvocationEvidence`, `TestRunCertificate`, `TestCertifyTcpRun` avec T01–T51 |

### Non modifiés dans ce lot

```
detect/tcp_scan.py, detect/udp_scan.py, recon/device_fingerprint.py
cli.py, core/scan_comparability.py, tests/test_verify.py
```

---

## 7. Validation XML : structure, sémantique et DTD

Trois niveaux de preuve sont **distincts** et ne doivent jamais être confondus.

| Niveau | Objet | Producteur | Statut dans le lot 2 |
|---|---|---|---|
| Bien formé | le document se parse (`ET.fromstring`) | `certify_tcp_run` | Défaut `XML_UNPARSEABLE` si échec |
| Structurel et sémantique | racine et attributs requis, `runstats`, `scaninfo`, table de ports, cardinalités | `certify_tcp_run` | Défauts `XML_MISSING_ROOT_ATTRS`, `RUNSTATS_*`, `SCANINFO_*`, `SCOPE_*`, `PORT_*`, `EXTRAPORTS_*` |
| DTD officielle Nmap | conformité du document à `nmap.dtd`, version identifiée par SHA-256 | hors lot 2 | **non revendiqué** par ce lot |

Règles :

1. `certify_tcp_run` ne valide **pas** contre la DTD. Aucun code du lot 2 ne charge, ne télécharge, ne localise ni ne cite une DTD : ce n'est pas une complexité de son contrat.
2. Une validation structurelle et sémantique réussie n'implique **jamais** une conformité DTD. Aucun `DTD-PASS` ne peut être déduit de `process_finished=True`, d'une couverture certifiée ou de l'absence de défaut.
3. Le statut DTD se rapporte **par fixture**, séparément des verdicts de certification, selon les quatre colonnes de R2.2 §C.7.3 : (a) bien formé, (b) structure locale attendue, (c) validité DTD lorsque vérifiée, (d) verdict sémantique.
4. Tant que la DTD officielle n'a pas été exécutée avec outil, version et SHA-256 consignés et accès réseau désactivé, le statut est `NON PROUVÉ`. L'absence de divergence observée n'est pas une preuve.
5. Une réception dont le volet DTD est `NON PROUVÉ` reste soumise à l'accord explicite du propriétaire ; cette décision n'appartient pas au lot 2.
6. Le lot 2 n'ajoute aucun test DTD. Les fixtures du §5 ne sont **pas** revendiquées conformes à la DTD officielle ; leur statut reste `NON PROUVÉ`.

---

## 8. Dépendances pour le lot suivant

Le lot 3 (adaptateurs) utilisera :

```python
from core.scan_context import (
    InvocationEvidence, RunCertificate, certify_tcp_run,
    # Flux : RawNmapResult + InvocationEvidence -> RunCertificate
    # RunCertificate.completeness -> ScanContextBase.completeness
    # RunCertificate.per_target[t].certified -> décision de certification cible
)
```

---

## 9. Ambiguïtés contractuelles identifiées

### A1 — Corroboration `nmaprun/@args` : granularité

R2.2 §C.7.2 indique que `nmaprun/@args` doit corroborer l'argv attesté. Il ne précise pas la granularité (scope exact, cibles, ou flags de technique).

**Décision prise** : vérification par jetons complets uniquement, jamais par sous-chaîne. Une contradiction n'est déclarée que si le jeton exact contradictoire (`-sS` pour `TCP_CONNECT`, `-sT` pour `TCP_SYN`) est présent après tokenisation de `@args`. Une sous-chaîne dans un nom de cible ou une valeur d'argument n'est pas un flag. En cas d'échec de tokenisation, aucun défaut n'est déduit de `@args` : le doute ne produit pas de contradiction (voir T50/N10).

### A2 — Valeurs acceptées pour `scaninfo/@type`

Nmap produit `type="connect"` pour TCP CONNECT et `type="syn"` pour SYN.

**Décision prise** : quatre états distincts, jamais confondus.

| `scaninfo/@type` | Défaut | Technique confirmée |
|---|---|---|
| valeur attendue (`connect` pour `TCP_CONNECT`, `syn` pour `TCP_SYN`) | aucun | oui, pour cette entrée |
| autre type TCP connu (`syn` vs `connect`) ou `ping` | `SCANINFO_TYPE_MISMATCH` | non |
| attribut absent | `SCANINFO_TYPE_MISSING` | non |
| valeur non reconnue | `SCANINFO_TYPE_UNKNOWN` | non |

`technique_confirmed` exige que **toutes** les entrées `scaninfo[@protocol="tcp"]` portent explicitement le type attendu. L'absence de contradiction n'est jamais une confirmation.

### A3 — `scaninfo/@services` face au scope demandé

`normalize_ports(scaninfo.get("services"))` peut produire une signature différente de `invocation.requested_scope` si Nmap réordonne les intervalles. La comparaison est faite sur les formes canoniques.

**Décision prise** : trois défauts distincts, jamais fusionnés. `@services` absent => `SCOPE_SERVICES_MISSING` ; présent mais non canonisable => `SCOPE_SERVICES_INVALID` ; canonisable mais différent du scope demandé => `SCOPE_SERVICES_MISMATCH`. Quand le scope demandé n'est pas confirmé (`SCOPE_UNKNOWN`), l'égalité n'est pas jugeable : aucun défaut `SCOPE_SERVICES_*` supplémentaire n'est fabriqué, mais la couverture reste refusée.

### A4 — Représentation de la technique effective non confirmée (B7)

`RunCertificate` ne porte **aucun** champ de technique effective : ajouter un tel champ public rouvrirait la forme approuvée de R2.2 et n'est pas autorisé dans ce lot. La chaîne d'objets existante suffit :

| Situation XML | `technique_confirmed` | Représentation exigée au lot 3 |
|---|---|---|
| type attendu confirmé | vrai | `technique_effective` = technique demandée |
| type contradictoire, absent ou inconnu | faux | `technique_effective = Technique.UNKNOWN`, `technique_requested` inchangée, `degradation_reasons` non vide (invariant I5), `completeness` issue de `RunCertificate.completeness` (`INCOMPLETE`), ce qui satisfait I4 |

Le lot 2 ne produit pas ce contexte ; il fournit seulement `coverage_certified=False` et le défaut global correspondant. L'adaptateur du lot 3 ne doit jamais recopier la technique demandée comme technique effective par défaut.

### A5 — Ports non-TCP et cardinalité

Un `<port protocol="udp">` rencontré dans un run TCP produit `PORT_PROTOCOL_MISMATCH` et n'est **pas** compté dans `n_explicit` : il ne peut ni équilibrer ni satisfaire la cardinalité TCP. Il ne peut pas non plus être ignoré silencieusement. Un agrégat `<extraports>` contribue à `n_extra` mais ne produit aucun état individuel.

**Écart de formulation à connaître** : R2.2 §C.7.2 critère 8 énonce la cardinalité sur « `len(<port>)` tous protocoles confondus ». La présente spécification exclut du compte TCP l'élément explicitement non-TCP, tout en le rendant bloquant. Aucune décision de certification ne diffère : dans les deux lectures, la présence d'un `<port>` non-TCP rend `coverage_certified` faux. Le choix est retenu pour que le compte mesure la couverture TCP réelle et non un mélange de protocoles.

### A6 — Complétude `UNKNOWN` pour `RC_UNKNOWN` et `RUNSTATS_EXIT_MISSING`

R2.2 §C.7.2 énumère le flux d'erreur (`FAILED`, `TIMEOUT`, `CANCELLED`, `INCOMPLETE`) pour des causes qu'il suppose établissables, et réserve `UNKNOWN` à l'absence totale de preuve. `RawNmapResult.returncode` étant `Optional[int]`, deux causes supplémentaires doivent rester non concluantes : `returncode is None` sans indicateur plus précis, et `runstats/finished` sans attribut `exit`. La propriété `completeness` les projette donc sur `Completeness.UNKNOWN`.

C'est une **interprétation conservatrice**, pas une réouverture de décision : elle ne certifie rien et n'invente ni succès ni échec. Si le propriétaire préférait `INCOMPLETE` pour l'attribut `exit` absent, la seule surface concernée est la propriété `RunCertificate.completeness` ; aucune autre règle du lot 2 ne dépend de ce choix.

---

## 10. Métadonnées de livraison

**Document produit** : `agent-exchange/tool-01/TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`

**Fichiers consultés** :
- `agent-exchange/tool-01/TOOL-01-L3-IMPLEMENTATION-PLAN.md` (rév. 3.2)
- `agent-exchange/tool-01/TOOL-01-L3-AUDIT-Freebuff-3.3-CLEAN-R2.2.md` (§C.7, §C.7.1–C.7.3)
- `agent-exchange/tool-01/TOOL-01-L3-IMPLEMENTATION-DECISIONS.md` (§5)
- `agent-exchange/tool-01/TOOL-01-L3-ARCHITECTURE-TARGETED-AUDIT.md` (FU-01, FU-04)
- `core/scan_context.py` (602 lignes, lot 1 complet)
- `tests/test_scan_context.py` (lot 1)
- `core/process_control.py` (lignes 127–185, `run_process_raw`, `ScanInterrupted`)
- `detect/tcp_scan.py` (lignes 1–80, 480–640, constantes et helpers existants)

**Modèle utilisé** : Auto (sélection dynamique Kiro) pour la rédaction initiale ; révision 2 (corrections B1–B8, P7, N01–N11) par l'agent correcteur de spécification.

**Opérations effectuées** : READ-ONLY sur le code et les documents de référence. Seul ce document a été modifié, par révision 2. Aucun code modifié, aucun commit, aucun push, aucun scan réseau.

### Révision 2 — corrections intégrées

| Défaut | Correction |
|---|---|
| B1 | `raw.returncode == 0` exigé pour `process_finished`; `None` => `RC_UNKNOWN`, jamais succès ni échec certain |
| B2 | unique `runstats/finished` avec `exit="success"` **présent**; `RUNSTATS_EXIT_MISSING` distinct de `RUNSTATS_NOT_SUCCESS` |
| B3 | `state="up"`/`"down"` explicites seuls; tout le reste => `TARGET_STATE_UNKNOWN`, `TargetPresence.UNKNOWN` |
| B4 | scope TCP valide, `scope_contains(...) is True`, `numservices == _cert_scope_port_count(...)`, `@services` présent/valide/égal |
| B5 | aucun retour anticipé; `per_target` exhaustif; faits locaux conservés; absence dans un XML incomplet = UNKNOWN |
| B6 | `coverage_certified=True` refuse `per_target` vide, cible non certifiée et dégradations; égalité exacte des clés vérifiée par la fabrique (RC-6) |
| B7 | quatre états de `scaninfo/@type` distingués; technique effective non confirmée représentée par `Technique.UNKNOWN` au lot 3 (voir A4) |
| B8 | protocole, `portid`, appartenance certaine, doublons, cardinalité exacte de chaque entrée `<port>`; agrégat sans état individuel |
| P7 | jetons exacts de `@args` via `shlex.split`, jamais de sous-chaîne |
| N01–N11 | T41–T51 ajoutés; T01–T40 conservés |

---

*Fin de spécification. L'implémenteur commence par lire ce document en entier, vérifie les types lot 1 dans `core/scan_context.py`, puis implémente dans l'ordre : `InvocationEvidence` → `RunCertificate` → helpers → `certify_tcp_run` → tests.*

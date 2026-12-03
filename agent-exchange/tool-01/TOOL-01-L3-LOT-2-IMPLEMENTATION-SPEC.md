# SENTINELX — TOOL-01 L3 — Lot 2
## Spécification d'implémentation : certification TCP

**Destinataire** : implémenteur (Claude Sonnet 5.5)  
**Statut** : spécification technique, READ-ONLY avant autorisation formelle  
**Contrat de base** : R2.2 §C.7, TOOL-01-L3-IMPLEMENTATION-DECISIONS.md §5  
**Lot 1 déjà livré** : `core/scan_context.py` (602 lignes, tous types, invariants I1–I8, scopes, `origin_matches_context`)  
**Fichier cible du lot 2** : `core/scan_context.py` (extensions) + `tests/test_scan_context.py` (extensions)

---

## 0. Ce que le lot 2 doit et ne doit pas faire

### Doit faire

- Ajouter `InvocationEvidence` dans `core/scan_context.py`
- Ajouter `RunCertificate` dans `core/scan_context.py`
- Ajouter `certify_tcp_run()` dans `core/scan_context.py`
- Étendre `tests/test_scan_context.py` avec les cas F01–F24 et les tests T01–T35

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
        # targets: defensive copy, each element non-empty str
        raw_targets = tuple(self.requested_targets)
        for i, t in enumerate(raw_targets):
            _require_str(t, f"requested_targets[{i}]")
        if not raw_targets:
            raise ValueError("requested_targets must not be empty")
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

- **`process_finished`** : le processus Nmap a terminé normalement (rc=0, XML parsable, un seul `runstats/finished` avec `exit="success"` présent).
- **`coverage_certified`** : tous les critères de couverture globale sont satisfaits (tous les targets certifiés, comptabilité cohérente, technique confirmée).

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
        # degradation: defensive copy
        object.__setattr__(
            self, "degradation",
            _tuple_of(self.degradation, "degradation", _require_defect),
        )
        # Consistency invariants
        if self.coverage_certified:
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
        return Completeness.INCOMPLETE
```

### 2.3 Invariants de `RunCertificate`

| ID | Condition | Erreur |
|---|---|---|
| RC-1 | `coverage_certified` => `process_finished` | `ValueError` |
| RC-2 | `coverage_certified` => tous `per_target[t].certified == True` | `ValueError` |
| RC-3 | `coverage_certified` => `degradation == ()` | `ValueError` |
| RC-4 | `per_target` : MappingProxyType, clés str, valeurs `TargetCoverage` | `TypeError` |
| RC-5 | `degradation` : tuple immuable de `CertificationDefect` | `TypeError` |

### 2.4 Codes de défaut normalisés

`target=None` pour un défaut global ; `target=<adresse>` pour un défaut par cible.  
Déduplication et tri par `(code, target or "")`.

| Code | G/L | Signification |
|---|---|---|
| `CANCELLED` | G | `raw.cancelled is True` |
| `LAUNCH_ERROR` | G | `raw.launch_error is not None` |
| `TIMEOUT` | G | `raw.timed_out is True` |
| `RC_NONZERO` | G | `raw.returncode != 0` (et non None) |
| `XML_UNPARSEABLE` | G | XML absent, malformé, ou racine non `nmaprun` |
| `XML_MISSING_ROOT_ATTRS` | G | `scanner`, `version`, `xmloutputversion` manquants |
| `RUNSTATS_MISSING` | G | `runstats/finished` absent ou présent plusieurs fois |
| `RUNSTATS_NOT_SUCCESS` | G | `finished/@exit` présent et différent de `"success"` |
| `RUNSTATS_HOSTS_MISSING` | G | `runstats/hosts` absent |
| `RUNSTATS_HOSTS_INCONSISTENT` | G | `total != up+down` ou valeurs non entières >= 0 |
| `SCANINFO_MISSING` | G | Aucun `scaninfo[@protocol="tcp"]` |
| `SCANINFO_TYPE_MISMATCH` | G | `scaninfo/@type` incohérent avec technique demandée |
| `SCANINFO_NUMSERVICES_CONFLICT` | G | Plusieurs `scaninfo` TCP avec `numservices` discordants |
| `SCANINFO_NUMSERVICES_INVALID` | G | `numservices` absent, non entier ou hors 1..65535 |
| `ARGS_CONTRADICTION` | G | `nmaprun/@args` présent et contredit l'argv attesté |
| `SCOPE_SERVICES_MISMATCH` | G | `scaninfo/@services` ne correspond pas au scope demandé |
| `TARGET_ABSENT` | L | Adresse demandée absente du document XML |
| `TARGET_AMBIGUOUS` | L | Adresse demandée présente plusieurs fois |
| `TARGET_DOWN` | L | `host/status/@state="down"` |
| `TARGET_TIMEDOUT` | L | `host/@timedout="true"` |
| `PORT_COUNT_EXCESSIVE` | L | `n_ports + extraports_count > numservices` |
| `PORT_COUNT_INSUFFICIENT` | L | `n_ports + extraports_count < numservices` |
| `PORT_DUPLICATED` | L | Même `portid` TCP présent deux fois |
| `PORT_OUT_OF_SCOPE` | L | `portid` hors `requested_scope` |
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
Ne lève jamais d'exception non contractuelle : tous les cas dégradés produisent un `RunCertificate` avec `process_finished=False, coverage_certified=False`.  
`TypeError` levé immédiatement pour types incorrects de `raw` ou `invocation`.  
**Ne propage jamais `ScanInterrupted`** : `certify_tcp_run` ne peut pas la recevoir car `run_process_raw` la propage avant de retourner un résultat.

**Restriction du lot 2** : uniquement `TCP_CONNECT` et `TCP_SYN`. Pour UDP/OS/DISCOVERY => `ValueError`.

### 3.2 Helpers internes requis

Ajouter dans `core/scan_context.py` (fonctions privées préfixées `_cert_`) :

```python
def _cert_parse_int_attr(elem: "ET.Element", attr: str, minimum: int = 0) -> Optional[int]:
    """Parse an integer XML attribute; return None if absent or invalid."""
    raw = elem.get(attr)
    if raw is None:
        return None
    raw = raw.strip()
    if not raw.isdigit():
        return None
    value = int(raw)
    return value if value >= minimum else None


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
```

Note : `_parse_canonical_scope` est déjà définie dans `scan_context.py` (ligne 268).  
`ET` : `import xml.etree.ElementTree as ET` à ajouter en tête de fichier si absent.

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

**Étape 1 — défauts de processus (retour immédiat)**

Ces défauts sont évalués en priorité, avant tout parsing XML.

```python
    defects: list = []

    # Interruption explicitement capturée (ne devrait pas arriver, mais défensif)
    if raw.cancelled:
        defects.append(CertificationDefect("CANCELLED", None))
        return RunCertificate(False, False, {}, _cert_sort_defects(defects))

    if raw.launch_error is not None:
        defects.append(CertificationDefect("LAUNCH_ERROR", None))
        return RunCertificate(False, False, {}, _cert_sort_defects(defects))

    if raw.timed_out:
        defects.append(CertificationDefect("TIMEOUT", None))
        return RunCertificate(False, False, {}, _cert_sort_defects(defects))

    if raw.returncode is not None and raw.returncode != 0:
        defects.append(CertificationDefect("RC_NONZERO", None))
        return RunCertificate(False, False, {}, _cert_sort_defects(defects))
```

**Étape 2 — parsing XML**

```python
    try:
        root = ET.fromstring(raw.stdout or "")
    except ET.ParseError:
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))
        return RunCertificate(False, False, {}, _cert_sort_defects(defects))

    if root.tag != "nmaprun":
        defects.append(CertificationDefect("XML_UNPARSEABLE", None))
        return RunCertificate(False, False, {}, _cert_sort_defects(defects))
```

**Étape 3 — attributs racine**

```python
    for attr in ("scanner", "version", "xmloutputversion"):
        if not root.get(attr):
            defects.append(CertificationDefect("XML_MISSING_ROOT_ATTRS", None))
            break  # un seul défaut suffit
```

**Étape 4 — `runstats/finished`**

```python
    finished_elems = root.findall("runstats/finished")
    process_finished: bool
    if len(finished_elems) != 1:
        defects.append(CertificationDefect("RUNSTATS_MISSING", None))
        process_finished = False
    elif (finished_elems[0].get("exit") is not None
          and finished_elems[0].get("exit") != "success"):
        defects.append(CertificationDefect("RUNSTATS_NOT_SUCCESS", None))
        process_finished = False
    else:
        process_finished = True
```

**Étape 5 — `runstats/hosts`**

```python
    hosts_elem = root.find("runstats/hosts")
    if hosts_elem is None:
        defects.append(CertificationDefect("RUNSTATS_HOSTS_MISSING", None))
    else:
        total = _cert_parse_int_attr(hosts_elem, "total", minimum=0)
        up    = _cert_parse_int_attr(hosts_elem, "up",    minimum=0)
        down  = _cert_parse_int_attr(hosts_elem, "down",  minimum=0)
        if total is None or up is None or down is None or total != up + down:
            defects.append(CertificationDefect("RUNSTATS_HOSTS_INCONSISTENT", None))
```

**Étape 6 — `scaninfo` TCP**

```python
    scaninfo_tcp = [e for e in root.findall("scaninfo") if e.get("protocol") == "tcp"]
    numservices: Optional[int] = None

    if not scaninfo_tcp:
        defects.append(CertificationDefect("SCANINFO_MISSING", None))
        # pas de certification possible sans numservices
        return RunCertificate(
            process_finished, False,
            _cert_per_target_from_xml(root, invocation, defects),
            _cert_sort_defects(defects),
        )

    # numservices: tous les scaninfo TCP doivent s'accorder
    ns_values = set()
    for e in scaninfo_tcp:
        ns = _cert_parse_int_attr(e, "numservices", minimum=1)
        if ns is None:
            defects.append(CertificationDefect("SCANINFO_NUMSERVICES_INVALID", None))
            break
        ns_values.add(ns)
    else:
        if len(ns_values) > 1:
            defects.append(CertificationDefect("SCANINFO_NUMSERVICES_CONFLICT", None))
        elif len(ns_values) == 1:
            numservices = ns_values.pop()

    # scaninfo/@type vs technique demandée
    expected_type = "connect" if invocation.technique == Technique.TCP_CONNECT else "syn"
    for e in scaninfo_tcp:
        t = e.get("type", "")
        if t == "ping":
            defects.append(CertificationDefect("SCANINFO_TYPE_MISMATCH", None))
            break
        if t and t != expected_type:
            defects.append(CertificationDefect("SCANINFO_TYPE_MISMATCH", None))
            break

    # scaninfo/@services vs requested_scope
    # Chaque scaninfo TCP doit avoir @services correspondant au scope demandé
    scope_sig = invocation.requested_scope
    for e in scaninfo_tcp:
        svc = e.get("services", "")
        if svc and normalize_ports(svc) != scope_sig:
            defects.append(CertificationDefect("SCOPE_SERVICES_MISMATCH", None))
            break
```

**Étape 7 — corroboration `nmaprun/@args`**

```python
    args_str = root.get("args", "")
    if args_str:
        # Conservative check: only flag explicit contradictions.
        # TCP_SYN should NOT appear in a TCP_CONNECT invocation's args.
        if (invocation.technique == Technique.TCP_CONNECT and "-sS" in args_str):
            defects.append(CertificationDefect("ARGS_CONTRADICTION", None))
        elif (invocation.technique == Technique.TCP_SYN and "-sT" in args_str):
            defects.append(CertificationDefect("ARGS_CONTRADICTION", None))
```

**Étape 8–9 — per-target (via helper)**

```python
    global_defect_codes = {d.code for d in defects if d.target is None}
    per_target = _cert_per_target_from_xml(
        root, invocation, defects, numservices, global_defect_codes
    )
```

**Étape 10 — `coverage_certified`**

```python
    has_global_defect = any(d.target is None for d in defects)
    coverage_certified = (
        process_finished
        and not has_global_defect
        and numservices is not None
        and bool(invocation.requested_targets)
        and all(per_target.get(t, TargetCoverage(TargetPresence.UNKNOWN, False,
                (CertificationDefect("TARGET_ABSENT", t),))).certified
                for t in invocation.requested_targets)
    )

    return RunCertificate(
        process_finished=process_finished,
        coverage_certified=coverage_certified,
        per_target=per_target,
        degradation=_cert_sort_defects(defects),
    )
```

### 3.4 Helper `_cert_per_target_from_xml`

Ce helper interne est appelé dans les étapes 8–9. Il construit le `dict[str, TargetCoverage]` pour chaque adresse dans `invocation.requested_targets`.

```python
def _cert_per_target_from_xml(
    root: "ET.Element",
    invocation: InvocationEvidence,
    defects: list,
    numservices: Optional[int] = None,
    global_defect_codes: Optional[set] = None,
) -> dict:
    """Build per-target TargetCoverage from parsed nmaprun XML.

    For each requested target:
    - Find matching <host> elements by address.
    - Determine presence: UP / DOWN / ABSENT / AMBIGUOUS / UNKNOWN.
    - If UP and no global defect and numservices known: attempt local certification.
    - Add local defects to the shared defects list.
    Returns a plain dict; RunCertificate.__post_init__ will wrap it.
    """
    if global_defect_codes is None:
        global_defect_codes = set()

    per_target: dict = {}

    for target in invocation.requested_targets:
        # Find <host> elements whose <address> matches
        matches = [
            h for h in root.findall("host")
            if any(a.get("addr") == target for a in h.findall("address"))
        ]

        if len(matches) == 0:
            per_target[target] = TargetCoverage(
                presence=TargetPresence.ABSENT,
                certified=False,
                defects=(CertificationDefect("TARGET_ABSENT", target),),
            )
            defects.append(CertificationDefect("TARGET_ABSENT", target))
            continue

        if len(matches) > 1:
            per_target[target] = TargetCoverage(
                presence=TargetPresence.AMBIGUOUS,
                certified=False,
                defects=(CertificationDefect("TARGET_AMBIGUOUS", target),),
            )
            defects.append(CertificationDefect("TARGET_AMBIGUOUS", target))
            continue

        host_elem = matches[0]
        status = host_elem.find("status")
        state = status.get("state", "") if status is not None else ""

        if state == "down":
            per_target[target] = TargetCoverage(
                presence=TargetPresence.DOWN,
                certified=False,
                defects=(CertificationDefect("TARGET_DOWN", target),),
            )
            defects.append(CertificationDefect("TARGET_DOWN", target))
            continue

        # Hôte UP
        presence = TargetPresence.UP
        local_defects: list = []

        # Timedout
        if host_elem.get("timedout") == "true":
            local_defects.append(CertificationDefect("TARGET_TIMEDOUT", target))

        # Défaut global bloque la certification même si UP
        if global_defect_codes:
            local_defects.append(CertificationDefect("GLOBAL_DEFECT_PRESENT", target))

        # Comptabilité locale si numservices connu et pas de défaut bloquant
        if numservices is not None and not local_defects:
            local_defects.extend(
                _cert_check_port_table(host_elem, invocation, numservices, target)
            )

        certified = not local_defects
        defects.extend(local_defects)
        per_target[target] = TargetCoverage(
            presence=presence,
            certified=certified,
            defects=tuple(local_defects),
        )

    return per_target
```

### 3.5 Helper `_cert_check_port_table`

```python
def _cert_check_port_table(
    host_elem: "ET.Element",
    invocation: InvocationEvidence,
    numservices: int,
    target: str,
) -> list:
    """Validate the port table of one UP host. Returns list of local defects."""
    local: list = []
    ports_elem = host_elem.find("ports")
    if ports_elem is None:
        # 0 ports + 0 extraports; will fail count check below
        pass

    # Count explicit TCP ports and validate each
    seen_portids: set = set()
    n_explicit = 0
    if ports_elem is not None:
        for port in ports_elem.findall("port"):
            if port.get("protocol") != "tcp":
                continue
            portid_raw = port.get("portid", "")
            try:
                portid = int(portid_raw)
            except ValueError:
                local.append(CertificationDefect("PORT_STATE_INCOMPLETE", target))
                continue
            # scope membership
            in_scope = scope_contains(invocation.requested_scope, portid)
            if in_scope is False:
                local.append(CertificationDefect("PORT_OUT_OF_SCOPE", target))
                continue
            # duplicate
            if portid in seen_portids:
                local.append(CertificationDefect("PORT_DUPLICATED", target))
                continue
            seen_portids.add(portid)
            n_explicit += 1
            # state element: requires state, reason, reason_ttl attributes
            state_elem = port.find("state")
            if state_elem is None:
                local.append(CertificationDefect("PORT_STATE_INCOMPLETE", target))
            else:
                for attr in ("state", "reason", "reason_ttl"):
                    if state_elem.get(attr) is None:
                        local.append(CertificationDefect("PORT_STATE_INCOMPLETE", target))
                        break

        # Count extraports
        n_extra = 0
        for ep in ports_elem.findall("extraports"):
            count = _cert_parse_int_attr(ep, "count", minimum=0)
            st = ep.get("state")
            if count is None or not st:
                local.append(CertificationDefect("EXTRAPORTS_INVALID", target))
            else:
                n_extra += count

        total = n_explicit + n_extra
        if total > numservices:
            local.append(CertificationDefect("PORT_COUNT_EXCESSIVE", target))
        elif total < numservices:
            local.append(CertificationDefect("PORT_COUNT_INSUFFICIENT", target))
    else:
        # No <ports> element: 0 states recorded
        if numservices > 0:
            local.append(CertificationDefect("PORT_COUNT_INSUFFICIENT", target))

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

`certify_tcp_run` gère le cas défensif `raw.cancelled=True` (retour immédiat avec défaut `CANCELLED`). C'est une protection contre une frontière de capture externe qui fabriquerait un contexte `CANCELLED`. Elle ne tente pas de parser le XML dans ce cas.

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

| ID | Scénario | Résultat attendu | Invariant |
|---|---|---|---|
| **T01** | XML nominal, run certifiable (F01) | `process_finished=True, coverage_certified=True`, `per_target["10.0.0.1"].certified=True`, `degradation=()` | RC-1..3 |
| **T02** | Extraports seul, compte exact (F02) | `coverage_certified=True` ; aucun état individuel déduit | Agrégat suffit pour cardinalité |
| **T03** | Deux scaninfo concordants (F16) | `coverage_certified=True` | Accord multi-scaninfo |
| **T04** | Extrareasons sans ports (F03) | `coverage_certified=True` | `extrareasons` sans `ports` ne suffit pas pour CLOSED individuel |
| **T05** | Compte excessif (F05) | `coverage_certified=False`, `degradation` contient `PORT_COUNT_EXCESSIVE` | Comptabilité exacte |
| **T06** | Compte insuffisant (F06) | `coverage_certified=False`, `PORT_COUNT_INSUFFICIENT` | Comptabilité exacte |
| **T07** | Adresse absente (F08) | `per_target["10.0.0.1"].presence=ABSENT, certified=False` | ABSENT != CLOSED |
| **T08** | Hôte down (F09) | `per_target["10.0.0.1"].presence=DOWN, certified=False` | DOWN != ports fermés |
| **T09** | XML tronqué (F10) | `process_finished=False`, `XML_UNPARSEABLE` | UNKNOWN != FAILED |
| **T10** | XML malformé (F11) | `process_finished=False`, `XML_UNPARSEABLE` | |
| **T11** | `rc=1` | `process_finished=False`, `RC_NONZERO`, retour avant parsing | Priorité des défauts globaux |
| **T12** | `launch_error` non None | `process_finished=False`, `LAUNCH_ERROR`, retour avant parsing | |
| **T13** | `timed_out=True` | `process_finished=False`, `TIMEOUT`, retour avant parsing | |
| **T14** | `cancelled=True` | `process_finished=False`, `CANCELLED` | ScanInterrupted jamais converti |
| **T15** | `runstats/finished` absent (F22) | `process_finished=False`, `RUNSTATS_MISSING` | |
| **T16** | Deux `<finished>` | `process_finished=False`, `RUNSTATS_MISSING` | Un seul runstats/finished |
| **T17** | `exit="error"` | `process_finished=False`, `RUNSTATS_NOT_SUCCESS` | |
| **T18** | `total != up+down` (F24) | `RUNSTATS_HOSTS_INCONSISTENT`, `coverage_certified=False` | |
| **T19** | `runstats/hosts` absent | `RUNSTATS_HOSTS_MISSING`, `coverage_certified=False` | |
| **T20** | Scaninfo `type="syn"` pour technique TCP_CONNECT (F12) | `SCANINFO_TYPE_MISMATCH`, `coverage_certified=False` | Corroboration technique |
| **T21** | Scaninfo `type="ping"` | `SCANINFO_TYPE_MISMATCH` (ping jamais valide) | |
| **T22** | Deux scaninfo numservices discordants (F17) | `SCANINFO_NUMSERVICES_CONFLICT` | |
| **T23** | Attributs racine manquants | `XML_MISSING_ROOT_ATTRS`, `coverage_certified=False` | |
| **T24** | Port hors scope (F14) | `PORT_OUT_OF_SCOPE` local | |
| **T25** | Port dupliqué (F13) | `PORT_DUPLICATED` local | |
| **T26** | `<state>` sans `reason_ttl` (F15) | `PORT_STATE_INCOMPLETE` local | |
| **T27** | Deux targets : première UP certifiée, seconde absente (F23) | `coverage_certified=False`, `per_target["10.0.0.1"].certified=True`, `per_target["10.0.0.2"].presence=ABSENT` | Isolation par cible |
| **T28** | Défaut local isolé : n'affecte pas l'autre cible | deux targets, seconde a `PORT_DUPLICATED` | première certifiée, seconde non | |
| **T29** | Défaut global (SCANINFO_TYPE_MISMATCH) + hôte UP avec bonne comptabilité | `per_target[...].certified=False`, `GLOBAL_DEFECT_PRESENT` | Défaut global bloque certification locale |
| **T30** | `invocation.technique=UDP` passé à `certify_tcp_run` | `ValueError` levée | Restriction lot 2 |
| **T31** | Immuabilité `RunCertificate` | `cert.process_finished = True` => `FrozenInstanceError` | |
| **T32** | Immuabilité `InvocationEvidence` | `inv.technique = Technique.UDP` => `FrozenInstanceError` | |
| **T33** | Copie défensive `per_target` | Muter le dict source après construction => `per_target` inchangé | Pas de vue vivante |
| **T34** | Idempotence | Deux appels identiques => résultats `==` | Pureté |
| **T35** | `InvocationEvidence` refuse `technique=UNKNOWN` | `ValueError` | IE-1 |
| **T36** | `InvocationEvidence` refuse cibles vides | `ValueError` | IE-7 |
| **T37** | Déduplication défauts | Même défaut provoqué deux fois => présent une seule fois, ordre déterministe | `_cert_sort_defects` |
| **T38** | `nmaprun/@args` contradiction (TCP_CONNECT mais `-sS` dans args) | `ARGS_CONTRADICTION` | Corroboration conservative |
| **T39** | `RC-2` : construction `RunCertificate` avec `coverage_certified=True` et une cible `certified=False` | `ValueError` | Invariant RC-2 |
| **T40** | Test de régression F01 rejoué avec `invocation.technique=TCP_SYN` et `type="syn"` | `coverage_certified=True` | SYN valide |

### 5.5 Non-régression lot 1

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
| `core/scan_context.py` | `InvocationEvidence`, `RunCertificate`, `certify_tcp_run`, `_cert_parse_int_attr`, `_cert_sort_defects`, `_cert_scope_port_count`, `_cert_per_target_from_xml`, `_cert_check_port_table` |
| `tests/test_scan_context.py` | `NOMINAL_XML`, `make_raw`, `make_inv`, classes `TestInvocationEvidence`, `TestRunCertificate`, `TestCertifyTcpRun` avec T01–T40 |

### Non modifiés dans ce lot

```
detect/tcp_scan.py, detect/udp_scan.py, recon/device_fingerprint.py
cli.py, core/scan_comparability.py, tests/test_verify.py
```

---

## 7. Dépendances pour le lot suivant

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

## 8. Ambiguïtés contractuelles identifiées

### A1 — Corroboration `nmaprun/@args` : granularité

R2.2 §C.7.2 indique que `nmaprun/@args` doit corroborer l'argv attesté. Il ne précise pas la granularité (scope exact, cibles, ou flags de technique).

**Décision prise** : vérification conservative uniquement. Une contradiction n'est déclarée que si elle est certaine (`-sS` dans args pour TCP_CONNECT, `-sT` pour TCP_SYN). En cas de doute, ne pas déclarer `ARGS_CONTRADICTION`.

### A2 — Valeurs acceptées pour `scaninfo/@type`

Nmap produit `type="connect"` pour TCP CONNECT et `type="syn"` pour SYN.

**Décision prise** : `TCP_CONNECT` => `type ∈ {"connect"}` ; `TCP_SYN` => `type ∈ {"syn"}`. Valeur absente => pas de contradiction (absence n'est pas une preuve de contradiction). `type="ping"` est toujours refusé.

### A3 — `scope_contains` sur `scaninfo/@services`

`normalize_ports(scaninfo.get("services"))` peut produire une signature différente de `invocation.requested_scope` si Nmap réordonne les intervalles. La comparaison est faite sur les formes canoniques.

**Décision prise** : comparer `normalize_ports(svc_raw)` vs `invocation.requested_scope`. Si `normalize_ports` retourne `None` pour l'un ou l'autre, ne pas déclarer de défaut (scope inconnu plutôt que contradiction).

---

## 9. Métadonnées de livraison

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

**Modèle utilisé** : Auto (sélection dynamique Kiro). Cette spécification est une proposition technique à relire par l'implémenteur avant tout démarrage.

**Opérations effectuées** : READ-ONLY. Seul ce document a été créé. Aucun code modifié, aucun commit, aucun scan réseau.

---

*Fin de spécification. L'implémenteur commence par lire ce document en entier, vérifie les types lot 1 dans `core/scan_context.py`, puis implémente dans l'ordre : `InvocationEvidence` → `RunCertificate` → helpers → `certify_tcp_run` → tests.*

# NETLAB-SCAN-MODES-DESIGN-01 — Design technique

**Ticket :** NETLAB-SCAN-MODES-IMPL-01  
**Branche :** `feature/scan-modes-01`  
**Base de référence :** `origin/a4-arena` HEAD `b7add93`  
**Date :** 2026-12-25  
**Stack verrouillée :** Python 3.11+, Typer, Rich, SQLite stdlib, nmap

---

## Vue d'ensemble

Le changement central est la suppression de `-sV` et `--version-intensity` des profils par défaut de `detect/tcp_scan.py::PROFILE_FLAGS`, rendue nécessaire par D-SCAN-MODES-01. Cette suppression est minime (3-4 lignes) mais a des effets en cascade sur la certification SCAN-01, les tests, et l'enrichissement CVE par défaut. Autour de ce noyau, on ajoute deux options Typer à `scan()` (`--services`, `--os`) qui déclenchent des passes supplémentaires après le pipeline standard, et une nouvelle commande `auto_scan()` qui orchestre le même workflow de façon interactive. Dans les deux cas, le principe est identique : le pipeline standard s'exécute et persiste ses résultats en base avant que la moindre étape approfondie ne soit proposée ou exécutée. Aucune passe approfondie ne peut effacer ni remplacer ce qui a déjà été sauvegardé.

---

## 1. Modification de `PROFILE_FLAGS` dans `detect/tcp_scan.py`

### Décision : Option A — suppression de `-sV` du scan standard

L'étude STUDY-01 présentait trois options. D-SCAN-MODES-01 tranche explicitement : « Scan standard TCP : sans `-sV` ». L'Option A est donc la seule conforme.

**Avant :**

```python
PROFILE_FLAGS = {
    "normal":     ["-sV", "--version-intensity", "5", "-T3"],
    "stealth":    ["-sS", "-sV", "--version-intensity", "3", "-T2"],
    "aggressive": ["-sV", "--version-intensity", "7", "-T4"],
}
```

**Après :**

```python
PROFILE_FLAGS = {
    "normal":     ["-T3"],
    "stealth":    ["-sS", "-T2"],
    "aggressive": ["-T4"],
}
```

Les flags de timing et de technique (`-sS`) sont inchangés. Le flag `--version-intensity` est lui aussi retiré puisqu'il n'a de sens qu'avec `-sV`.

**Conséquences sur la certification SCAN-01 :**  
`certify_tcp_run()` examine le `RunCertificate` sur la base de la technique (SYN/CONNECT), du scope de ports, et de la complétude XML. Il n'examine pas la présence de `-sV`. La suppression de `-sV` est transparente pour la certification. `build_tcp_command()` ajoute `-sT` quand aucune technique n'est présente (`force_connect=True`) : pour `normal` et `aggressive` (sans `-sS`), `-sT` sera ajouté, ce qui est correct et certifiable.

**Conséquences sur `enrich_findings()` :**  
Sans `-sV`, les `Finding` TCP ont `service_version = ""` ou une valeur minimale dérivée du port number par nmap. `enrich_findings()` accepte des versions vides — les règles CVE avec `version_gte`/`version_lte` ne matcheront pas, ce qui est correct (moins de faux positifs). Les règles CVE qui matchent uniquement sur le service (`target_service`) sans version continueront de fonctionner.

**Conséquences sur les fixtures de test :**  
Les fixtures XML de `test_pipeline_integration.py` qui contiennent des attributs `version="…"` sur les éléments `<service>` doivent être revues. La modification de `PROFILE_FLAGS` ne change pas la structure XML que nmap produit (nmap sans `-sV` retourne quand même `<service>` avec une valeur par défaut), mais les attributs `product` et `version` seront absents ou vides. Les fixtures devront être alignées.

---

## 2. Nouvelle fonction `run_service_detection_pass()` dans `detect/tcp_scan.py`

Pour la passe `-sV` supplémentaire, on ajoute une fonction publique à `detect/tcp_scan.py` plutôt que de dupliquer la logique dans `cli.py`. Cette fonction exécute un scan TCP ciblé avec `-sV` sur une liste de ports connus.

```python
def run_service_detection_pass(
    target: str,
    session_id: str,
    open_ports: List[int],
    profile: str = "normal",
    auto_confirm: bool = False,
) -> List[Finding]:
    """Run a targeted -sV pass on already-known open ports.

    Uses -sV --version-intensity <n> restricted to the given ports.
    Does not rescan the full port range.

    Caller is responsible for obtaining user consent before calling this
    function. The pipeline always passes auto_confirm=True after batch consent
    at the _run_pipeline() level. This function does NOT contain an internal
    typer.confirm() prompt to avoid double-prompting when called from the
    pipeline.

    Args:
        target:       IP address.
        session_id:   Current audit session ID.
        open_ports:   List of open TCP port numbers from the standard scan.
        profile:      Scan profile — controls version-intensity level.
        auto_confirm: Unused — present for API compatibility only.
                      Consent must be obtained by the caller before this call.

    Returns:
        List[Finding]: One Finding per port with updated service_version.
                       Empty if open_ports is empty or no service info found.

    Raises:
        TcpScanFailed: If nmap fails or returns no valid XML.
        TcpScanCancelled: If the user cancels this scan.
    """
```

**Comportement interne :**

1. Si `open_ports` est vide : retourner `[]` immédiatement (pas de subprocess).
2. Construire la chaîne de ports : `ports_str = ",".join(str(p) for p in sorted(open_ports))`.
3. Choisir l'intensité `-sV` selon le profil : `normal` → `5`, `stealth` → `3`, `aggressive` → `7`.
4. Construire la commande : `nmap -sV --version-intensity <n> -oX - -p <ports_str> <target>`.
5. Cette commande n'utilise pas `PROFILE_FLAGS` (qui ne contient plus `-sV`) mais un flag dict dédié `SERVICE_DETECTION_FLAGS`.
6. Parser le XML avec `_parse_tcp_xml_with_states()` existant.
7. Retourner les findings avec `service_version` rempli.

**Pas de certification SCAN-01 sur cette passe :**  
La passe `-sV` est un enrichissement, pas un scan de couverture. Elle ne produit pas de `ScanPhaseResult` certifiée. Elle produit un `ScanPhaseResult` avec `phase="services_detection"` pour la traçabilité `scan_run_details`, mais sans `certify_tcp_run`. Les findings de cette passe ne sont pas la source de vérité pour les états de ports (c'est le scan standard qui l'est).

**Dict dédié :**

```python
SERVICE_DETECTION_FLAGS: Dict[str, List[str]] = {
    "normal":     ["-sV", "--version-intensity", "5"],
    "stealth":    ["-sV", "--version-intensity", "3"],
    "aggressive": ["-sV", "--version-intensity", "7"],
}
```

---

## 3. Ajout des options `--services` et `--os` à `scan()` dans `cli.py`

### Signature étendue

```python
@app.command(epilog=SCAN_EXAMPLES)
def scan(
    target:   str           = typer.Option(..., "--target",  "-t", ...),
    profile:  str           = typer.Option("normal", "--profile", "-p", ...),
    session:  Optional[str] = typer.Option(None, "--session", "-s", ...),
    yes:      bool          = typer.Option(False, "--yes", "-y", ...),
    strict_exit: bool       = typer.Option(False, "--strict-exit", ...),
    services: bool          = typer.Option(False, "--services", help="Activer la détection des versions de services (-sV)."),
    os_detect: bool         = typer.Option(False, "--os", help="Activer la détection du système d'exploitation (-O)."),
) -> None:
```

**Note sur le nom du paramètre :** `--os` comme flag Typer, mais le paramètre Python est `os_detect` (pas `os`, qui est un module stdlib). Typer résout le nom du flag indépendamment du nom du paramètre Python.

### Passage des flags au pipeline

`scan()` passe `services` et `os_detect` à `_run_pipeline()`. La signature de `_run_pipeline()` est étendue :

```python
def _run_pipeline(
    target: str,
    profile: str,
    session: Optional[str],
    auto_confirm: bool,
    result: PipelineResult,
    enable_service_detection: bool = False,
    enable_os_detection: bool = False,
) -> List[Finding]:
```

### Étape `services_detection` dans `_run_pipeline()`

Cette étape est insérée après l'étape UDP (`udp_scan`, step 4), avant l'enrichissement CVE (step 5). L'emplacement est délibéré : les findings TCP du scan standard sont tous disponibles et déjà persistés par `persist_findings()`.

```
Step 4 — UDP scan      (inchangé)
Step 4b — services_detection  (nouveau, conditionnel)
Step 5 — CVE enrichment       (inchangé, maintenant enrichi par service_version)
```

**Logique :**

```python
if enable_service_detection and active_ips:
    active_step = "services_detection"
    from detect.tcp_scan import run_service_detection_pass, TcpScanFailed, TcpScanCancelled
    svc_ok, svc_fail, svc_failed_hosts = 0, 0, []
    
    # Collecter les ports ouverts par hôte depuis all_tcp_findings
    open_ports_by_ip: Dict[str, List[int]] = {}
    for f in all_tcp_findings:
        if f.target_ip and f.target_port is not None:
            open_ports_by_ip.setdefault(f.target_ip, []).append(f.target_port)
    
    # Un seul consentement batch pour tous les hôtes avec ports ouverts
    svc_targets = [ip for ip in active_ips if open_ports_by_ip.get(ip)]
    if not svc_targets:
        result.add("services_detection", "empty", "no open ports to rescan")
    else:
        try:
            svc_accepted = auto_confirm or _confirm_batch_scan(
                "services_detection", svc_targets,
                _format_port_summary(open_ports_by_ip, svc_targets), profile,
            )
            # Note: _SCAN_CONFIRM_LABELS must include "services_detection":
            # "Identification des services" so the batch prompt shows a
            # human-readable label instead of the raw internal name.
        except (KeyboardInterrupt, typer.Abort):
            raise
        
        if not svc_accepted:
            result.add("services_detection", "cancelled", "user cancelled")
        else:
            svc_findings = []
            for ip in svc_targets:
                ports = open_ports_by_ip[ip]
                try:
                    findings = run_service_detection_pass(
                        ip, session_id, open_ports=ports,
                        profile=profile, auto_confirm=True,
                    )
                    svc_findings.extend(findings)
                    svc_ok += 1
                    record_outcome(ip, "services_detection", SCAN_OUTCOME_COMPLETED)
                except TcpScanFailed:
                    svc_fail += 1
                    svc_failed_hosts.append(ip)
                    record_outcome(ip, "services_detection", SCAN_OUTCOME_FAILED)
                except TcpScanCancelled:
                    record_outcome(ip, "services_detection", SCAN_OUTCOME_CANCELLED)
                except (KeyboardInterrupt, typer.Abort):
                    record_outcome(ip, "services_detection", SCAN_OUTCOME_CANCELLED)
                    raise
            
            # Mettre à jour all_tcp_findings avec les versions détectées
            if svc_findings:
                _merge_service_versions(all_tcp_findings, svc_findings)
                # Ne pas appeler persist_findings(svc_findings) ici :
                # svc_findings contient des findings avec des UUIDs neufs
                # (créés par _parse_tcp_xml_with_states), distincts des IDs
                # des findings TCP originaux dans all_tcp_findings. Persister
                # svc_findings créerait des enregistrements orphelins non-scorés
                # que le persist final (step 9) ne remplacerait jamais.
                # _merge_service_versions met à jour all_tcp_findings en mémoire
                # (via dataclasses.replace) ; le persist final step 9 persiste
                # les objets all_tcp_findings avec leurs IDs originaux et les
                # service_version maintenant enrichies.
            
            svc_detail = (
                f"{svc_ok}/{len(svc_targets)} hosts enriched"
                + (f" — {svc_fail} failed" if svc_fail else "")
            )
            result.add(
                "services_detection",
                "ok" if svc_fail == 0 else "partial",
                svc_detail,
                failed_hosts=svc_failed_hosts,
            )
```

**Fonction helper `_merge_service_versions()`** dans `cli.py` :

```python
def _merge_service_versions(
    base_findings: List[Finding],
    svc_findings: List[Finding],
) -> None:
    """Update service_version and confidence in base_findings from svc_findings.
    
    Matches by (target_ip, target_port). Creates a new Finding via
    dataclasses.replace() for each match where the svc pass found a non-empty
    version. Replaces the corresponding element in base_findings (the list
    itself is updated, not mutated in object fields). Never downgrades
    confidence.
    """
```

Cette fonction enrichit les findings TCP existants avec les résultats de la passe `-sV`. Elle n'ajoute pas de nouveaux findings — elle met à jour ceux qui existent dans `base_findings`.

**Décision : utiliser `dataclasses.replace()`.** Le type `Finding` est un `dataclass` non-frozen, mais on évite la mutation directe de champs pour la cohérence avec le reste du code. `dataclasses.replace()` crée un nouvel objet `Finding` pour chaque match ; `base_findings` est mis à jour en remplaçant les éléments correspondants (mise à jour de la liste, pas des objets eux-mêmes).

### Étape `os_detection` dans `_run_pipeline()`

Cette étape est insérée après `services_detection` et avant l'enrichissement CVE.

```python
if enable_os_detection and active_ips:
    active_step = "os_detection"
    from recon.device_fingerprint import run_os_detection
    os_ok, os_fail, os_failed_hosts = 0, 0, []
    
    for ip in active_ips:
        try:
            os_xml = run_os_detection(ip)   # returns None on any failure, never raises
            if os_xml:
                # Parser et mettre à jour le Finding device_fingerprint existant
                _update_os_findings(host_findings, ip, os_xml, session_id)
                os_ok += 1
                record_outcome(ip, "os_detection", SCAN_OUTCOME_COMPLETED)
            else:
                os_fail += 1
                os_failed_hosts.append(ip)
                record_outcome(ip, "os_detection", SCAN_OUTCOME_FAILED)
        except (KeyboardInterrupt, typer.Abort):
            record_outcome(ip, "os_detection", SCAN_OUTCOME_CANCELLED)
            raise
    
    result.add(
        "os_detection",
        "ok" if os_fail == 0 else ("failed" if os_ok == 0 else "partial"),
        f"{os_ok}/{len(active_ips)} OS detected",
        failed_hosts=os_failed_hosts,
    )
```

**`run_os_detection()` dans `device_fingerprint.py` :** `run_os_detection()` est la fonction publique définie ci-dessous (§3, wrapper). Elle catches `DiscoveryFailed` et retourne `None` sur tout échec — le caller n'a jamais besoin de gérer l'exception. Le block ci-dessus n'a donc pas de `except DiscoveryFailed` : seuls `KeyboardInterrupt` et `typer.Abort` propagent vers le handler principal.

```python
def run_os_detection(ip: str) -> Optional[str]:
    """Run an OS detection pass and return raw XML, or None on any failure.
    
    Public wrapper around _run_nmap_os for use by the pipeline's optional
    --os step. Timeout is 60 seconds (D-SCAN-MODES-04, fixed, non-configurable).
    Never raises — all failures (timeout, sudo unavailable, nmap error) are
    caught internally and produce None. The caller never needs to handle
    DiscoveryFailed.
    
    Args:
        ip: Single IP address (already validated).
    
    Returns:
        str: Raw XML from nmap, or None if detection failed or timed out.
    """
    try:
        return _run_nmap_os(ip)
    except DiscoveryFailed:
        # _run_nmap already displayed the timeout/error message.
        # Callers receive None; they never parse a partial result.
        return None
```

**Parsing de l'OS :** les fonctions `_parse_host()`, `_detect_os()`, `_has_os_match()` existent dans `device_fingerprint.py`. La fonction `_update_os_findings()` dans `cli.py` appelle `_detect_os()` (en l'important depuis `device_fingerprint`) pour extraire le nom d'OS, puis met à jour le Finding `device_fingerprint` existant pour cet IP. Si aucun Finding `device_fingerprint` n'existe pour cet IP (cas inhabituel), le finding est créé.

**Consentement pour `--os` :** contrairement à la passe `-sV`, la passe `-O` ne requiert pas de prompt supplémentaire si `--os` a été fourni explicitement par l'utilisateur sur la commande `scan`. L'utilisateur a consenti par sa commande. Le consentement batch DISCOVER couvre la découverte des hôtes ; `--os` est une extension de cette phase. Pas de prompt supplémentaire pour `netlab scan --os`.

---

## 4. Nouvelle commande `auto_scan()` dans `cli.py`

### Principe d'implémentation

`auto_scan()` est une commande Typer distincte qui réutilise le maximum du code existant. Elle ne réimplemente pas le pipeline — elle appelle `_run_pipeline()` pour le scan standard, puis exécute les étapes supplémentaires avec les prompts interactifs.

```python
@app.command("auto_scan")
def auto_scan(
    target:  str           = typer.Option(..., "--target", "-t", help="Cible obligatoire."),
    profile: str           = typer.Option("normal", "--profile", "-p", help="Profil de scan."),
    session: Optional[str] = typer.Option(None, "--session", "-s", help="SESSION_ID du scan."),
    yes:     bool          = typer.Option(False, "--yes", "-y", help="Exécuter toutes les étapes sans prompt."),
    strict_exit: bool      = typer.Option(False, "--strict-exit", help="Codes de sortie stricts."),
) -> None:
    """Scanner une cible de façon progressive : scan standard, puis proposer -sV et -O interactivement."""
```

**Remarque :** `--services` et `--os` ne sont pas des options de `auto_scan`. Dans le mode auto, l'interactivité les remplace.

### Structure de `auto_scan()`

```
1. validate_target()
2. require_persistent_operation()          [refus root]
3. privilege_notice_required()             [avertissement sudo]
4. Affichage panneau "NetLab Auto Scan"
5. confirm_discovery() [sauf --yes]
6. result = PipelineResult()
7. findings = _run_pipeline(target, profile, session, yes, result,
       enable_service_detection=False, enable_os_detection=False)
   [scan standard complet, findings persistés]
8. _render_scan_summary(result, findings)  [affichage résultats scan standard]
9. active_ips = result.active_ips         [extraire de result]
10. open_ports_by_ip = _extract_open_ports(findings)

11. — ÉTAPE -sV —
    if active_ips and not yes:
        svc_accepted = typer.confirm("Voulez-vous identifier les services ? (-sV)")
    elif yes:
        svc_accepted = True
    else:
        svc_accepted = False
    
    if svc_accepted:
        [exécuter passe -sV, persist, re-scoring partiel]
    else:
        result.add("services_detection", "cancelled", ...)

12. — ÉTAPE -O — (toujours proposée, indépendamment de l'étape 11)
    if active_ips and not yes:
        os_accepted = typer.confirm("Voulez-vous identifier les systèmes d'exploitation ? (-O)")
    elif yes:
        os_accepted = True
    else:
        os_accepted = False
    
    if os_accepted:
        [exécuter passe -O, persist]
    else:
        result.add("os_detection", "cancelled", ...)

13. _render_scan_summary(result, all_findings)  [résumé final — all_findings est la collection
    fusionnée et re-scorée : findings du scan standard + findings svc enrichis et re-scorés +
    findings OS, réunis en une liste unique avant l'appel]
```

### Accès à `active_ips` depuis `result`

`PipelineResult` ne stocke pas `active_ips` actuellement. Deux options :

- **Option A** : ajouter `active_ips: List[str]` à `PipelineResult`.
- **Option B** : reconstruire `active_ips` depuis les findings retournés par `_run_pipeline()`.

**Décision : Option A.** `_run_pipeline()` popule `result.active_ips` après l'étape DISCOVER. C'est plus propre et évite une reconstruction fragile. `PipelineResult` reçoit un nouveau champ :

```python
@dataclass
class PipelineResult:
    # ... champs existants ...
    active_ips: List[str] = field(default_factory=list)
```

Dans `_run_pipeline()`, après la détermination de `active_ips` :

```python
result.active_ips = active_ips
```

### Gestion du re-scoring après `-sV` dans `auto_scan`

Après la passe `-sV`, les `Finding` TCP ont des `service_version` mis à jour. L'enrichissement CVE et le scoring ont déjà été calculés sur la version sans `-sV`. Il faut re-enrichir et re-scorer les findings mis à jour.

**Décision :** après la passe `-sV` dans `auto_scan`, appeler `enrich_findings()` et `score_findings()` sur les findings enrichis, puis `persist_findings()` et `update_finding_risk_score()`. Le code est identique aux étapes 5 et 9 du pipeline standard, appliqué uniquement aux findings de la passe `-sV`.

Ce re-scoring est minimal (scope limité aux findings TCP mis à jour) et ne touche pas les findings UDP ou misconfig.

### Gestion Ctrl-C dans `auto_scan()`

```python
try:
    findings = _run_pipeline(...)
    # étapes supplémentaires
except (KeyboardInterrupt, typer.Abort):
    try:
        _render_scan_summary(result, result.current_findings)
    except Exception:
        pass
    raise typer.Exit(code=130) from None
except Exception:
    # propagate
    raise
```

Le pattern est identique à celui de `scan()`. Les findings persistés avant l'interruption sont conservés en base. `session_close_status = "partial"` est géré dans `_run_pipeline()` via le `finally` existant.

---

## 5. Gestion des états partiels — invariant de non-destruction

**Règle fondamentale :** `persist_findings()` est appelé dans `_run_pipeline()` à deux moments :

1. Après chaque hôte TCP (persist immédiat des findings TCP).
2. Après chaque hôte UDP (persist immédiat des findings UDP).
3. Après le scoring final (persist des findings enrichis et scorés).

Cette structure existante garantit que les findings sont en base avant que `auto_scan` ne propose les étapes supplémentaires. Les nouvelles étapes (`services_detection`, `os_detection`) appellent leur propre `persist_findings()` uniquement sur leurs résultats propres. Elles ne modifient pas les findings TCP déjà en base — elles en ajoutent ou enrichissent.

**Comportement de persistence — étape `services_detection` :**

L'étape `services_detection` (step 4b) **ne persiste pas** `svc_findings` directement. `svc_findings` sont les objets produits par `_parse_tcp_xml_with_states()` lors de la passe `-sV` : ils ont des UUIDs neufs, distincts des IDs des findings TCP originaux dans `all_tcp_findings`. Persister `svc_findings` créerait des enregistrements orphelins non-scorés que le persist final (step 9) ne remplacerait jamais, puisque step 9 opère sur les objets de `all_tcp_findings` (IDs originaux).

À la place, `_merge_service_versions()` enrichit les objets `all_tcp_findings` en mémoire (via `dataclasses.replace()`) avec les `service_version` extraites de `svc_findings`. Ces objets conservent leurs IDs originaux. Le persist final (step 9) persiste l'ensemble `all_tcp_findings` enrichis et scorés avec leurs IDs d'origine.

Si le pipeline échoue entre step 4b et step 9, les findings TCP originaux déjà persistés lors des per-host persist steps (antérieurs à step 4b) restent en base avec `service_version = ""` — aucun enregistrement orphelin n'est créé, ce qui est le comportement partial-state correct.

**Cas d'échec d'une étape approfondie :**

| Étape | Échec | Résultats préservés |
|---|---|---|
| `services_detection` échoue pour hôte A | `StepResult("services_detection", "partial")` | Findings TCP/UDP de A en base (IDs originaux, `service_version=""`) |
| `services_detection` échoue pour tous | `StepResult("services_detection", "failed")` | Tous les findings TCP/UDP en base |
| `os_detection` timeout | `StepResult("os_detection", "failed")` | Tous findings précédents en base |
| Ctrl-C pendant prompt `-sV` | exit(130), session partial | Findings TCP/UDP en base |
| Ctrl-C pendant passe `-O` | exit(130), session partial | Findings TCP/UDP en base |

---

## 6. Comportement Ctrl-C et mode non-interactif

### Ctrl-C

Toutes les étapes de `auto_scan()` et `scan()` sont enveloppées dans `try/except (KeyboardInterrupt, typer.Abort)`. La séquence invariante est :

1. Annuler l'étape en cours via `record_outcome(..., SCAN_OUTCOME_CANCELLED)`.
2. Laisser propager l'exception vers le handler principal de `scan()` / `auto_scan()`.
3. Le handler principal appelle `_render_scan_summary()` et lève `typer.Exit(code=130)`.

`typer.confirm()` lève `typer.Abort` sur Ctrl-C, ce qui est capturé identiquement.

**Ctrl-C pendant la boucle d'exécution `-sV` (pas au prompt) :** si Ctrl-C survient pendant la boucle sur `svc_targets` dans `auto_scan`, les `svc_findings` partiellement persistés (pour les hôtes déjà traités) sont en base mais ne sont pas reflétés dans `result.current_findings` (qui ne contient que la sortie du pipeline standard). Le résumé affiché à l'exit(130) est donc basé sur les findings du scan standard uniquement. Ce comportement est acceptable — l'utilisateur peut exécuter `netlab findings list --session <id>` pour voir l'état complet de la base. L'implémenteur ne doit pas tenter de construire un chemin de récupération plus complexe pour ce cas.

### Mode non-interactif (stdin non-TTY)

`typer.confirm()` lève `typer.Abort` si stdin n'est pas un TTY. Sans `--yes`, `auto_scan` dans un pipe retournera exit(130) au premier prompt. L'utilisateur doit utiliser `--yes` explicitement pour le mode non-interactif. Ce comportement est documenté dans l'aide de la commande.

### `--yes` sur `auto_scan`

Avec `--yes`, les deux étapes supplémentaires (`-sV`, `-O`) sont exécutées sans prompt. `svc_accepted = True`, `os_accepted = True`. Équivalent fonctionnel de `netlab scan --target <t> --profile <p> --services --os --yes`.

---

## 7. Validation des entrées et gestion d'erreurs

### Validation de `open_ports`

La liste `open_ports` passée à `run_service_detection_pass()` est construite depuis les `Finding` TCP déjà validés (chaque `finding.target_port` est un entier). Pas de validation supplémentaire nécessaire. Si la liste est vide, la fonction retourne `[]` immédiatement.

### Validation du `profile` pour `--services`

`run_service_detection_pass()` accepte les mêmes profils que `tcp_scan()` : `normal`, `stealth`, `aggressive`. Si un profil inconnu est passé, `SERVICE_DETECTION_FLAGS.get(profile, SERVICE_DETECTION_FLAGS["normal"])` est utilisé (fallback `normal`).

### Erreurs de subprocess pour `run_service_detection_pass()`

| Condition | Récupérable | Comportement |
|---|---|---|
| `FileNotFoundError` (nmap absent) | Non | `TcpScanFailed("nmap not found")`, loggé via `display()` |
| `subprocess.TimeoutExpired` | Non | `TcpScanFailed("nmap timed out")`, loggé |
| Returncode non-zéro avec stdout non-vide | Acceptable | Retourner stdout (nmap `-sV` exit 1 quand des services ne répondent pas, mais produit un XML valide pour ceux qui ont répondu) |
| Returncode non-zéro avec stdout vide | Non | `TcpScanFailed("nmap error — no output")`, loggé |
| XML vide ou invalide | Non | `TcpScanFailed("no valid XML")`, loggé |
| `SudoUnavailable` (passe `-sV` ne requiert pas sudo normalement) | N/A | Pas attendu pour `-sV` sans `-sS` |

### Erreurs pour `run_os_detection()`

| Condition | Récupérable | Comportement |
|---|---|---|
| `SudoUnavailable` | Non | `display("[red]sudo unavailable[/red]")`, retourne `None` |
| Timeout 60 s | Non | `display("[yellow]OS detection timed out[/yellow]")`, retourne `None` |
| `FileNotFoundError` | Non | `display("[red]nmap not found[/red]")`, retourne `None` |
| XML tronqué | N/A | `run_os_detection()` retourne `None` si `_run_nmap_os` lève `DiscoveryFailed` ; parsing uniquement si retour non-None |

**Règle D-SCAN-MODES-04 :** `run_os_detection()` catches `DiscoveryFailed` (levée par `_run_nmap_os` sur timeout) et retourne `None`. Le caller (`cli.py`) vérifie `if os_xml is not None` avant tout parsing. Le XML tronqué n'est jamais parsé.

### Erreurs au niveau `_run_pipeline()` et `auto_scan()`

Les exceptions `TcpScanFailed` des étapes supplémentaires sont capturées par les boucles d'hôtes dans `_run_pipeline()` / `auto_scan()`, transformées en `StepResult` avec statut `"failed"`, et n'interrompent pas l'ensemble du pipeline. Seuls `KeyboardInterrupt` et `typer.Abort` propagent vers le handler principal.

---

## 8. Traçabilité `scan_run_details`

Les phases supplémentaires utilisent des noms distincts pour éviter les collisions dans `scan_run_details` (index UNIQUE sur `(session_id, phase, target_ip, protocol, run_ref)`).

| Phase existante | Phase nouvelle |
|---|---|
| `tcp_scan` | `services_detection` |
| `device_fingerprint.os` | `os_detection` |

La passe `-sV` supplémentaire produit une `ScanPhaseResult` avec `phase="services_detection"`. Elle est enregistrée via `record_run_detail(ip, "services_detection", phase_result)`.

La passe `-O` supplémentaire n'utilise pas la certification SCAN-01 (c'est une passe de détection OS, pas TCP). Elle est tracée via `record_outcome(ip, "os_detection", ...)` mais sans `ScanPhaseResult`.

---

## 9. Testabilité

### Tests unitaires

| Composant | Test | Méthode |
|---|---|---|
| `PROFILE_FLAGS` sans `-sV` | Vérifier que les profils ne contiennent plus `-sV` | Assert direct |
| `run_service_detection_pass()` avec `open_ports=[]` | Retourne `[]` sans subprocess | Mock nmap, assert no call |
| `run_service_detection_pass()` avec ports | Construit la bonne commande | Mock `run_process`, assert argv |
| `run_os_detection()` timeout | Retourne `None`, `DiscoveryFailed` catchée | Mock `_run_nmap` pour lever `DiscoveryFailed` |
| `_merge_service_versions()` | Met à jour correctement via `dataclasses.replace()` | Findings en mémoire, assert |
| `auto_scan` step 4b avant step -sV | findings TCP persistés avant prompt | Mock DB, assert call order |

### Tests d'intégration

| Test | Fichier | Ce qui est vérifié |
|---|---|---|
| `test_scan_no_services_flag` | `test_cli.py` | `-sV` absent de la commande nmap |
| `test_scan_services_flag_targets_open_ports` | `test_cli.py` | Passe `-sV` sur ports ouverts seulement |
| `test_scan_os_flag_timeout_preserves_findings` | `test_cli.py` | Timeout OS → findings TCP intacts |
| `test_auto_scan_step3_independent_of_step4` | `test_cli.py` | Refus `-sV` → prompt `-O` quand même |
| `test_auto_scan_ctrl_c_at_sv_prompt` | `test_cli.py` | exit(130), findings TCP en base |
| `test_auto_scan_yes_executes_all_steps` | `test_cli.py` | Toutes étapes, aucun prompt |
| `test_pipeline_integration_no_sv` | `test_pipeline_integration.py` | Pipeline standard fonctionne sans `-sV` |

### Tests de non-régression

Tous les tests existants dans `test_cli.py`, `test_pipeline_integration.py`, `test_tcp_scan.py`, `test_device_fingerprint.py` doivent passer. Les fixtures XML de `test_pipeline_integration.py` doivent être mises à jour pour refléter l'absence de `-sV` dans le scan standard si elles incluaient des attributs `version` issus de `-sV`.

---

## 10. Fichiers à modifier et créer

| Fichier | Type | Changement |
|---|---|---|
| `detect/tcp_scan.py` | Modifier | Retirer `-sV`/`--version-intensity` de `PROFILE_FLAGS` ; ajouter `SERVICE_DETECTION_FLAGS` ; ajouter `run_service_detection_pass()` |
| `recon/device_fingerprint.py` | Modifier | Ajouter `run_os_detection()` (wrapper public de `_run_nmap_os`, catches `DiscoveryFailed`) |
| `cli.py` | Modifier | Étendre `scan()` avec `--services`/`--os` ; étendre `_run_pipeline()` avec `enable_service_detection`/`enable_os_detection` ; ajouter `auto_scan()` ; ajouter `active_ips` à `PipelineResult` ; ajouter helpers `_extract_open_ports()`, `_merge_service_versions()`, `_update_os_findings()`, `_format_port_summary()` ; ajouter `"services_detection"` à `_SCAN_CONFIRM_LABELS` |
| `tests/test_cli.py` | Modifier | Nouveaux tests (§9) ; adapter les tests impactés par la suppression de `-sV` |
| `tests/test_tcp_scan.py` | Modifier | Adapter les tests de `PROFILE_FLAGS` et de `build_tcp_command` |
| `tests/test_pipeline_integration.py` | Modifier | Mettre à jour les fixtures XML sans attributs `-sV` si nécessaire |
| `detect/README.md` *(tcp_scan)* | Modifier | Mettre à jour la section sur `-sV` optionnel |
| `recon/README.md` *(device_fingerprint)* | Modifier | Documenter `run_os_detection()` |
| `README_auto_scan.md` *(nouveau)* | Créer | README pédagogique `auto_scan` (français, règle SentinelX §O) |

---

## 11. Ce qui ne change pas

- Schéma SQLite : aucune modification de table. `scan_outcomes` et `scan_run_details` absorbent les nouvelles phases sans changement de schéma.
- Contrat `Finding` : aucun nouveau champ. `service_version` existant est utilisé par la passe `-sV`.
- `risk_scorer.py` : inchangé.
- `core/database.py` : inchangé.
- `enrich_findings()` : inchangé. Elle accepte nativement les `service_version` vides.
- `misconfig_detection.py` : inchangé.
- `knowledge_base.py` : inchangé.
- `udp_scan.py` : inchangé (pas de `-sV` dans UDP, déjà conforme à la philosophie).
- `reports/generator.py` : inchangé. Les rapports consomment des `Finding` existants.
- Profils `normal`, `stealth`, `aggressive` : les timing flags et `-sS` sont préservés.

---

## 12. Réponses aux findings de la revue NETLAB-SCAN-MODES-DESIGN-01-REVIEW.md

| ID | Sévérité | Traitement |
|---|---|---|
| F-01 | HIGH | **Adressé.** Le wrapper `run_os_detection()` (§3) attrape maintenant `DiscoveryFailed` et retourne `None`. Le docstring indique explicitement "Never raises". |
| F-02 | HIGH | **Adressé.** Le block `os_detection` dans `_run_pipeline()` (§3) utilise maintenant `run_os_detection(ip)` depuis `recon.device_fingerprint` — plus de référence à `_run_nmap_os` dans `cli.py`. |
| F-03 | HIGH | **Adressé.** La section §5 documente maintenant explicitement la fenêtre d'état partiel entre persist intermédiaire (step 4b, non-scoré) et persist final (step 9, scoré). Le comportement est déclaré acceptable. |
| F-04 | MEDIUM | **Adressé.** Le docstring de `_merge_service_versions()` (§3) et la prose associée ne disent plus "in-place mutation". La décision `dataclasses.replace()` est maintenant la seule formulation présente. |
| F-05 | MEDIUM | **Adressé.** Le tableau d'erreurs §7 distingue maintenant returncode non-zéro avec stdout non-vide (acceptable) de returncode non-zéro avec stdout vide (fatal). |
| F-06 | MEDIUM | **Adressé.** La section §6 documente maintenant le cas Ctrl-C pendant la boucle post-pipeline `-sV` : DB peut contenir plus que `result.current_findings`, comportement acceptable, implémenteur ne doit pas construire de récupération complexe. |
| F-07 | MEDIUM | **Adressé.** Step 13 de la structure `auto_scan()` (§4) précise maintenant que `all_findings` est la collection fusionnée et re-scorée avant l'appel à `_render_scan_summary()`. |
| F-08 | NIT | **Adressé dans TASKS.md.** T03 supprime le prompt interne de `run_service_detection_pass()` et documente que le caller est responsable du consentement. |
| F-09 | NIT | **Adressé.** Le block de consentement `services_detection` (§3) note maintenant que `_SCAN_CONFIRM_LABELS` doit inclure `"services_detection": "Identification des services"`. La liste `§10 Fichiers à modifier` mentionne aussi cet ajout pour `cli.py`. |
| F-10 | NIT | **Adressé dans TASKS.md.** T08 inclut maintenant le test `test_auto_scan_os_proposed_even_if_discover_has_os`. |
| NF-01 | MEDIUM | **Adressé.** `persist_findings(svc_findings)` supprimé de step 4b. `svc_findings` ont des UUIDs neufs incompatibles avec l'hypothèse "même IDs". `_merge_service_versions()` enrichit `all_tcp_findings` en mémoire ; le persist final step 9 persiste les findings originaux avec leurs IDs et les `service_version` enrichies. §5 mis à jour pour documenter ce comportement correct. |
| NF-02 | NIT | **Adressé.** `active_step = "services_detection"` ajouté avant le bloc `services_detection` et `active_step = "os_detection"` ajouté avant le bloc `os_detection` dans le pseudocode §3. T05 mis à jour en conséquence. |

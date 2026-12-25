# NETLAB-SCAN-MODES-DESIGN-01 — Tâches d'implémentation

**Ticket :** NETLAB-SCAN-MODES-IMPL-01  
**Branche :** `feature/scan-modes-01`  
**Base de référence :** `origin/a4-arena` HEAD `b7add93`  
**Date :** 2026-12-25

---

## Ordre d'exécution

Les tâches sont ordonnées par dépendances. Les tâches sans dépendance entre elles peuvent être réalisées en parallèle (marquées).

```
T01 → T02 → T03 → T04 → T05 → T06 → T07 → T08 → T09 → T10
         ↘                ↗
          T02b (parallèle avec T02)
```

---

## T01 — Modifier `PROFILE_FLAGS` dans `detect/tcp_scan.py`

**Fichier :** `detect/tcp_scan.py`  
**Dépendances :** aucune  
**Risque :** ★★★ — casse les tests existants qui vérifient la présence de `-sV` dans les profils

### Changement

Remplacer :

```python
PROFILE_FLAGS = {
    "normal":     ["-sV", "--version-intensity", "5", "-T3"],
    "stealth":    ["-sS", "-sV", "--version-intensity", "3", "-T2"],
    "aggressive": ["-sV", "--version-intensity", "7", "-T4"],
}
```

Par :

```python
PROFILE_FLAGS = {
    "normal":     ["-T3"],
    "stealth":    ["-sS", "-T2"],
    "aggressive": ["-T4"],
}
```

Ajouter immédiatement après :

```python
# Flags pour la passe -sV optionnelle (enable_service_detection / auto_scan)
SERVICE_DETECTION_FLAGS: Dict[str, List[str]] = {
    "normal":     ["-sV", "--version-intensity", "5"],
    "stealth":    ["-sV", "--version-intensity", "3"],
    "aggressive": ["-sV", "--version-intensity", "7"],
}
```

Mettre à jour le docstring de tête du module pour refléter que la commande nmap standard est maintenant :  
`nmap -T3 -oX - -p <ports> <target>` (sans `-sV`).

### Critères de validation

- `grep -n "\-sV" detect/tcp_scan.py` : retourne uniquement les lignes de `SERVICE_DETECTION_FLAGS` et les commentaires, pas `PROFILE_FLAGS`.
- `python -c "from detect.tcp_scan import PROFILE_FLAGS; assert '-sV' not in PROFILE_FLAGS['normal']"` : passe.
- `python -c "from detect.tcp_scan import SERVICE_DETECTION_FLAGS; assert '-sV' in SERVICE_DETECTION_FLAGS['normal']"` : passe.

---

## T02 — Adapter les tests impactés par T01 dans `test_tcp_scan.py`

**Fichier :** `tests/test_tcp_scan.py`  
**Dépendances :** T01  
**Risque :** ★★☆

### Changement

Identifier tous les tests qui vérifient la présence de `-sV` dans `PROFILE_FLAGS` ou dans la commande nmap construite. Pour chaque test :

1. Si le test vérifie que `-sV` est dans la commande standard : corriger l'assertion pour vérifier son absence.
2. Si le test mocke nmap avec une fixture XML contenant des attributs `product`/`version` issus de `-sV` : la fixture reste valide (nmap sans `-sV` peut quand même retourner `<service name="ssh">`  sans `version` — vérifier que le parser ne plante pas sur un `version=""` absent).
3. Vérifier que `build_tcp_command()` pour le profil `normal` produit `-sT -T3 -oX - -p <ports> <target>` (sans `-sV`, avec `-sT` ajouté par `force_connect=True`).

### Critères de validation

- `pytest tests/test_tcp_scan.py -v` : tous les tests passent.
- Aucun test marqué `xfail` ou `skip` que l'on aurait ajouté pour masquer un échec.

---

## T02b — Adapter les fixtures XML de `test_pipeline_integration.py` (parallèle avec T02)

**Fichier :** `tests/test_pipeline_integration.py`  
**Dépendances :** T01  
**Risque :** ★★☆

### Changement

Identifier les fixtures XML TCP qui incluent des attributs `version="…"` ou `product="…"` issus de `-sV`. Vérifier pour chacune que le parser `_parse_tcp_xml_with_states()` gère correctement l'absence de ces attributs (il doit déjà le faire puisque `service_version` est un champ optionnel dans `Finding`).

Si des tests vérifient que `finding.service_version != ""` après un scan standard : corriger ces assertions pour refléter que `service_version` peut être vide sans `-sV`. Ce changement est intentionnel (D-SCAN-MODES-01).

### Critères de validation

- `pytest tests/test_pipeline_integration.py -v` : tous les tests passent.
- Aucun test forcé à `skip`.

---

## T03 — Ajouter `run_service_detection_pass()` dans `detect/tcp_scan.py`

**Fichier :** `detect/tcp_scan.py`  
**Dépendances :** T01  
**Risque :** ★☆☆

### Changement

Ajouter après les fonctions publiques existantes (`tcp_scan`, `tcp_scan_port_state`, `build_tcp_command`, `tcp_scan_with_context`) :

```python
def run_service_detection_pass(
    target: str,
    session_id: str,
    open_ports: List[int],
    profile: str = "normal",
    auto_confirm: bool = False,
) -> List[Finding]:
    """Run a targeted -sV pass on already-known open ports.
    
    Does not rescan the full port range — only the ports provided.
    Uses SERVICE_DETECTION_FLAGS for version-intensity per profile.
    Does not run SCAN-01 certification (enrichment pass, not coverage proof).
    
    Caller is responsible for obtaining user consent before calling this
    function. The pipeline always passes auto_confirm=True after batch consent
    at the _run_pipeline() level. This function does NOT contain an internal
    typer.confirm() prompt to avoid double-prompting when called from the
    pipeline.
    
    Args:
        target:       IP address (already validated by the pipeline).
        session_id:   Current audit session ID.
        open_ports:   Sorted list of open TCP port numbers.
        profile:      Scan profile — controls version-intensity.
        auto_confirm: Unused — present for API compatibility only.
                      Consent must be obtained by the caller before this call.
    
    Returns:
        List[Finding]: Findings with service_version populated.
                       Empty list if open_ports is empty.
    
    Raises:
        TcpScanFailed:    If nmap fails or returns no valid XML.
        TcpScanCancelled: If the user cancels this scan.
    """
    if not open_ports:
        return []
    
    if profile not in SERVICE_DETECTION_FLAGS:
        display(f"[yellow]Unknown profile '{profile}' for service detection. Using 'normal'.[/yellow]")
        profile = "normal"
    
    ports_str = ",".join(str(p) for p in sorted(open_ports))
    
    display(f"[cyan]Identification des services en cours sur {target} (ports : {ports_str})...[/cyan]")
    
    svc_flags = SERVICE_DETECTION_FLAGS[profile]
    cmd = build_nmap_command(
        ["nmap"] + svc_flags + ["-oX", "-", "-p", ports_str, target],
        privileged=False,  # -sV does not require raw packets
    )
    
    with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}[/cyan]"), transient=True) as progress:
        progress.add_task(f"Identification services sur {target}", total=None)
        xml_output = _run_nmap_svc(cmd)
    
    if not xml_output:
        display(f"[yellow]Aucun résultat d'identification de services pour {target}.[/yellow]")
        raise TcpScanFailed(f"Service detection returned no result for {target}")
    
    findings, _ = _parse_tcp_xml_with_states(xml_output, target, session_id)
    
    display(f"[green]Identification des services terminée — {len(findings)} résultat(s).[/green]")
    return findings
```

Ajouter une fonction privée `_run_nmap_svc(cmd: List[str]) -> Optional[str]` qui wrape `run_process` avec timeout 300 s. Contrairement à `_run_nmap_tcp_strict`, un returncode non-zéro n'est pas systématiquement fatal pour `-sV` : nmap exit 1 quand certains services ne répondent pas, mais produit un XML valide pour ceux qui ont répondu. La politique est :

- Returncode non-zéro **avec** stdout non-vide → retourner stdout (XML partiel valide).
- Returncode non-zéro **avec** stdout vide → retourner `None` (nmap a échoué sans produire de résultat).

```python
def _run_nmap_svc(cmd: List[str]) -> Optional[str]:
    """Run nmap -sV and return stdout as XML string, or None on hard failure.
    
    Unlike _run_nmap_tcp_strict, a non-zero exit code is NOT a hard failure:
    nmap -sV exits 1 when some service probes don't respond, but still
    produces valid XML with the services it did identify. Return the output
    if stdout is non-empty, regardless of exit code. Only return None when
    stdout is empty (nmap produced no usable output).
    """
```

### Critères de validation

- `run_service_detection_pass("192.168.1.1", "s1", open_ports=[], profile="normal")` retourne `[]` sans appeler nmap.
- `run_service_detection_pass("192.168.1.1", "s1", open_ports=[22, 80], profile="normal", auto_confirm=True)` construit une commande contenant `-sV --version-intensity 5 -p 22,80`.
- `pytest tests/test_tcp_scan.py -k "service_detection"` : nouveaux tests passent.

---

## T04 — Ajouter `run_os_detection()` dans `recon/device_fingerprint.py`

**Fichier :** `recon/device_fingerprint.py`  
**Dépendances :** aucune (parallèle avec T01-T03)  
**Risque :** ★☆☆

### Changement

Ajouter après `build_os_command()` et `build_discovery_command()` :

```python
def run_os_detection(ip: str) -> Optional[str]:
    """Run an OS detection pass and return raw XML, or None on any failure.
    
    Public wrapper for the pipeline's optional --os step and auto_scan.
    Timeout is fixed at 60 seconds (D-SCAN-MODES-04 — non-configurable in V1).
    Never raises — DiscoveryFailed (timeout, nmap error) is caught here.
    The caller receives None and handles it without needing to import
    DiscoveryFailed.
    
    If nmap times out: returns None, displays a clear timeout message.
    If sudo is unavailable: returns None, displays a clear error message.
    Never parses truncated XML — the caller receives None and handles it.
    
    Args:
        ip: Single IP address (already validated by the pipeline).
    
    Returns:
        str: Raw XML from nmap OS detection, or None on any failure.
    """
    try:
        return _run_nmap_os(ip)
    except DiscoveryFailed:
        # _run_nmap already displayed the timeout/error message.
        # Callers receive None; they never parse a partial result.
        return None
```

Mettre à jour `_run_nmap_os()` pour afficher un message de timeout explicite distinct du message d'absence de sudo. Actuellement `_run_nmap_os` retourne `None` silencieusement dans certains cas. Vérifier que les deux cas suivants produisent un message `display()` distinct :

- `SudoUnavailable` : `[red]Identification OS impossible : sudo requis mais indisponible.[/red]`
- Timeout 60 s : `[yellow]Identification OS : timeout (60 s) pour {ip} — résultats précédents conservés.[/yellow]`

### Critères de validation

- `from recon.device_fingerprint import run_os_detection` : import sans erreur.
- Avec un mock qui fait timeout sur `_run_nmap` (lève `DiscoveryFailed`) : `run_os_detection("192.168.1.1")` retourne `None` sans propager l'exception et affiche le message timeout.
- Avec un mock `SudoUnavailable` : retourne `None` et affiche le message sudo.
- `pytest tests/test_device_fingerprint.py` : tous les tests existants passent.

---

## T05 — Étendre `_run_pipeline()` et `PipelineResult` dans `cli.py`

**Fichier :** `cli.py`  
**Dépendances :** T03, T04  
**Risque :** ★★☆

### Changement 1 — `PipelineResult`

Ajouter le champ `active_ips` :

```python
@dataclass
class PipelineResult:
    # ... champs existants ...
    active_ips: List[str] = field(default_factory=list)
```

Dans `_run_pipeline()`, après la détermination de `active_ips` (après step DISCOVER) :

```python
result.active_ips = active_ips
```

### Changement 2 — Signature de `_run_pipeline()`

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

### Changement 3 — Étape `services_detection` dans `_run_pipeline()`

Insérer après le bloc UDP (step 4) et avant CVE enrichment (step 5), conditionnellement sur `enable_service_detection`. Voir le design §3 pour le code complet. Points clés :

- **Ajouter `active_step = "services_detection"` avant ce bloc** (NF-02 : pour que le handler Ctrl-C affiche le bon label).
- Collecter `open_ports_by_ip` depuis `all_tcp_findings`.
- Si `open_ports_by_ip` est vide pour tous les hôtes : `result.add("services_detection", "empty", ...)`, ne pas lancer nmap.
- Un seul consentement batch (via `_confirm_batch_scan` ou consentement spécifique), sauf `auto_confirm=True`.
- Ajouter `"services_detection": "Identification des services"` à `_SCAN_CONFIRM_LABELS` pour que le prompt affiche un libellé lisible (pas le nom interne brut).
- Après la passe : appeler `_merge_service_versions(all_tcp_findings, svc_findings)` pour mettre à jour les findings en mémoire via `dataclasses.replace()` (pas de mutation directe des champs).
- **Ne pas appeler `persist_findings(svc_findings)`** (NF-01 : `svc_findings` ont des UUIDs neufs créés par `_parse_tcp_xml_with_states`, distincts des IDs des findings TCP originaux. Persister ces objets créerait des enregistrements orphelins non-scorés jamais remplacés par le persist final step 9. `_merge_service_versions` enrichit `all_tcp_findings` en mémoire ; step 9 persiste les findings originaux avec leurs IDs et `service_version` à jour).
- `record_outcome()` pour chaque hôte.
- `record_run_detail()` si `phase_result` disponible (avec `phase="services_detection"`).

### Changement 4 — Étape `os_detection` dans `_run_pipeline()`

Insérer après `services_detection`, conditionnellement sur `enable_os_detection`. Voir design §3. Points clés :

- **Ajouter `active_step = "os_detection"` avant ce bloc** (NF-02 : pour que le handler Ctrl-C affiche le bon label).
- Itérer sur `active_ips`.
- Appeler `run_os_detection(ip)` depuis `recon.device_fingerprint` — jamais `_run_nmap_os` directement.
- Si `os_xml is not None` : appeler `_update_os_findings(host_findings, ip, os_xml, session_id)`.
- Si `os_xml is None` : `record_outcome(ip, "os_detection", SCAN_OUTCOME_FAILED)` (run_os_detection a déjà affiché le message d'erreur).
- Pas de `except DiscoveryFailed` — `run_os_detection` ne propage jamais cette exception.
- Pas de consentement supplémentaire (l'utilisateur a fourni `--os` explicitement ou `auto_scan` gère son propre prompt).

### Changement 5 — Helpers dans `cli.py`

Ajouter ces quatre fonctions helper (privées, préfixées `_`) :

```python
def _extract_open_ports(findings: List[Finding]) -> Dict[str, List[int]]:
    """Group open TCP port numbers by IP from a list of TCP findings."""

def _merge_service_versions(
    base_findings: List[Finding],
    svc_findings: List[Finding],
) -> None:
    """Update service_version and confidence in base_findings from svc_findings.
    Matches by (target_ip, target_port). Uses dataclasses.replace() — does
    not mutate object fields; updates the list in place by replacing matching
    elements with new Finding instances. Never downgrades confidence.
    """

def _update_os_findings(
    host_findings: List[Finding],
    ip: str,
    os_xml: str,
    session_id: str,
) -> None:
    """Update or create device_fingerprint findings for ip from OS XML.
    Calls _detect_os() (imported from device_fingerprint) to extract OS name.
    Updates the first device_fingerprint Finding for ip, or creates one if absent.
    """

def _format_port_summary(
    open_ports_by_ip: Dict[str, List[int]],
    targets: List[str],
) -> str:
    """Build a human-readable port summary for the consent prompt.
    Example: "22,80,443 (3 ports)" for single host, or "N ports total" for multi.
    """
```

### Critères de validation

- `pytest tests/test_cli.py -k "scan" -v` : les tests scan existants passent avec les nouvelles signatures.
- `netlab scan --target 127.0.0.1 --yes` (avec nmap mocké) : `PipelineResult.active_ips` est rempli.
- `netlab scan --target 127.0.0.1 --services --yes` : `services_detection` apparaît dans le résumé.
- `netlab scan --target 127.0.0.1 --os --yes` : `os_detection` apparaît dans le résumé.

---

## T06 — Étendre la commande `scan()` dans `cli.py` avec `--services` / `--os`

**Fichier :** `cli.py`  
**Dépendances :** T05  
**Risque :** ★☆☆

### Changement

Ajouter les deux options à `scan()` :

```python
services: bool = typer.Option(False, "--services", help="Activer la détection des versions de services (-sV)."),
os_detect: bool = typer.Option(False, "--os", help="Activer la détection du système d'exploitation (-O)."),
```

Passer les flags à `_run_pipeline()` :

```python
findings = _run_pipeline(
    target, profile, session, yes, result,
    enable_service_detection=services,
    enable_os_detection=os_detect,
)
```

Mettre à jour `SCAN_EXAMPLES` (ou la constante `epilog`) pour inclure les nouveaux exemples :

```
netlab scan --target 192.168.1.1 --services
netlab scan --target 192.168.1.1 --os
netlab scan --target 192.168.1.1 --services --os
```

### Critères de validation

- `netlab scan --help` : `--services` et `--os` apparaissent dans la liste des options.
- `netlab --os 192.168.1.1` : erreur Typer `No such option: --os` (pas d'option globale).
- `netlab scan --target 192.168.1.1 --services --yes` (nmap mocké) : `enable_service_detection=True` transmis.
- `pytest tests/test_cli.py -k "services or os_detect"` : nouveaux tests passent.

---

## T07 — Ajouter la commande `auto_scan()` dans `cli.py`

**Fichier :** `cli.py`  
**Dépendances :** T05, T06  
**Risque :** ★★☆

### Changement

Ajouter après la commande `scan()` (ou avant — l'ordre n'affecte pas Typer) :

```python
@app.command("auto_scan")
def auto_scan(
    target:      str           = typer.Option(..., "--target", "-t", help="Cible obligatoire."),
    profile:     str           = typer.Option("normal", "--profile", "-p", help="Profil de scan."),
    session:     Optional[str] = typer.Option(None, "--session", "-s", help="SESSION_ID du scan."),
    yes:         bool          = typer.Option(False, "--yes", "-y", help="Exécuter toutes les étapes sans prompt interactif."),
    strict_exit: bool          = typer.Option(False, "--strict-exit", help="Codes de sortie stricts."),
) -> None:
    """Scanner de façon progressive : scan standard, puis proposer -sV et -O interactivement."""
```

Le corps de la fonction suit la structure décrite dans le design §4 :

1. Validation, refus root, avertissement sudo, panneau.
2. Consentement DISCOVER (sauf `--yes`).
3. Appel `_run_pipeline(..., enable_service_detection=False, enable_os_detection=False)`.
4. Affichage résumé scan standard via `_render_scan_summary()`.
5. Extraction `active_ips = result.active_ips`, `open_ports_by_ip = _extract_open_ports(findings)`.
6. Prompt `-sV` (sauf `--yes`) ou exécution directe.
7. Si accepté : boucle sur `active_ips`, appel `run_service_detection_pass()` (avec `auto_confirm=True`), `_merge_service_versions()`, `persist_findings()`, re-scoring minimal.
8. Prompt `-O` (sauf `--yes`) ou exécution directe — toujours proposé indépendamment de l'étape `-sV`.
9. Si accepté : boucle sur `active_ips`, appel `run_os_detection()`, `_update_os_findings()`, `persist_findings()`.
10. `result.add("services_detection", ...)` et `result.add("os_detection", ...)` selon les résultats.
11. Résumé final via `_render_scan_summary(result, all_findings)` — `all_findings` est la collection fusionnée et re-scorée : findings du scan standard + findings svc enrichis et re-scorés + findings OS, réunis avant l'appel. Ne pas passer `result.current_findings` ici (il ne reflète que la sortie du pipeline standard).

Envelopper le tout dans `try/except (KeyboardInterrupt, typer.Abort)` avec exit(130).

**Re-scoring après `-sV` :**  
Après `_merge_service_versions()`, appeler `enrich_findings()` sur les findings mis à jour, puis `score_findings()`, puis `persist_findings()` et `update_finding_risk_score()`. Limiter le scope aux findings TCP modifiés (ceux dont `service_version` a changé), pas à l'ensemble.

### Critères de validation

- `netlab auto_scan --help` : commande présente, options listées.
- `netlab auto_scan --target 127.0.0.1 --yes` (nmap mocké) : toutes les étapes exécutées, exit(0).
- `netlab auto_scan --target 127.0.0.1` suivi d'un `n` au prompt `-sV` : prompt `-O` affiché quand même.
- Ctrl-C simulé au prompt `-sV` : exit(130), findings TCP du scan standard en base.
- `pytest tests/test_cli.py -k "auto_scan"` : nouveaux tests passent.

---

## T08 — Écrire les nouveaux tests dans `test_cli.py`

**Fichier :** `tests/test_cli.py`  
**Dépendances :** T05, T06, T07  
**Risque :** ★☆☆

### Tests à écrire

| Identifiant | Description |
|---|---|
| `test_scan_no_sv_in_profile_flags` | `PROFILE_FLAGS["normal"]` ne contient pas `-sV` |
| `test_scan_services_flag_present_in_help` | `--services` dans `netlab scan --help` |
| `test_scan_os_flag_present_in_help` | `--os` dans `netlab scan --help` |
| `test_scan_global_os_flag_rejected` | `netlab --os 127.0.0.1` retourne erreur Typer |
| `test_scan_services_calls_run_service_detection_pass` | Mock `run_service_detection_pass`, vérifier l'appel avec ports ouverts |
| `test_scan_services_empty_when_no_open_ports` | Aucun port ouvert → `services_detection = empty` |
| `test_scan_os_calls_run_os_detection` | Mock `run_os_detection`, vérifier l'appel sur chaque IP |
| `test_scan_os_timeout_preserves_tcp_findings` | `run_os_detection` retourne `None` (timeout) → findings TCP en base, `os_detection = failed` |
| `test_scan_services_failure_does_not_erase_tcp` | Échec `-sV` → findings TCP en base |
| `test_scan_services_os_combined_order` | `-sV` avant `-O` dans le pipeline |
| `test_auto_scan_command_present` | `netlab auto_scan --help` sans erreur |
| `test_auto_scan_yes_executes_all_steps` | `--yes` → toutes étapes, aucun prompt, exit(0) |
| `test_auto_scan_step3_independent_of_step4` | Refus `-sV` → prompt `-O` quand même |
| `test_auto_scan_ctrl_c_at_sv_prompt` | `KeyboardInterrupt` au prompt `-sV` → exit(130), findings TCP en base |
| `test_auto_scan_ctrl_c_at_os_prompt` | `KeyboardInterrupt` au prompt `-O` → exit(130), findings TCP + svc en base |
| `test_auto_scan_empty_discover_no_prompts` | 0 hôtes → aucun prompt `-sV` ni `-O` |
| `test_auto_scan_session_id_propagated` | `--session <id>` → session réutilisée pour toutes les étapes |
| `test_pipeline_result_active_ips_populated` | `result.active_ips` rempli après DISCOVER |
| `test_auto_scan_os_proposed_even_if_discover_has_os` | `fingerprint()` retourne des findings avec OS déjà renseigné → `auto_scan` propose quand même `-O` (hypothèse A4) |

### Critères de validation

- `pytest tests/test_cli.py -v` : tous les nouveaux tests et les tests existants passent.
- Couverture des branches Ctrl-C, `--yes`, refus interactif, échec partiel.

---

## T09 — Mettre à jour les READMEs des modules modifiés

**Fichiers :** `detect/README.md` (section tcp_scan), `recon/README.md` (section device_fingerprint)  
**Dépendances :** T03, T04  
**Risque :** ★☆☆

### Changement

**`detect/README.md`** — section tcp_scan :

- Mettre à jour la description de `PROFILE_FLAGS` : préciser que `-sV` est optionnel.
- Documenter `run_service_detection_pass()` : signature, comportement, cas limite ports vides.
- Documenter `SERVICE_DETECTION_FLAGS`.
- Expliquer pourquoi `-sV` est optionnel : scan plus rapide, CVE enrichment moins précis sans version, usage de `--services` ou `auto_scan` pour l'activer.

**`recon/README.md`** — section device_fingerprint :

- Documenter `run_os_detection()` : wrapper public, timeout 60 s fixe, `None` sur tout échec (never raises).
- Préciser la distinction entre l'OS detection du DISCOVER (`fingerprint()`) et la passe OS supplémentaire (`run_os_detection()` via `--os` ou `auto_scan`).

### Critères de validation

- Les deux fichiers README existent et ont des sections à jour sur les fonctions nouvelles ou modifiées.
- Lecture par le développeur et compréhension confirmée (critère SentinelX §U).

---

## T10 — Créer le README pédagogique `auto_scan` et commit final

**Fichiers :** `detect/README_scan_modes.md` (ou intégré dans `detect/README.md`)  
**Dépendances :** T07, T08, T09  
**Risque :** ★☆☆

### Changement

Créer un README pédagogique en français expliquant :

1. **Pourquoi un scan sans `-sV` par défaut ?** Performance, moindre visibilité réseau, CVE enrichment dégradé comme trade-off conscient.
2. **Quand utiliser `--services` ?** Quand on veut identifier précisément les versions de services pour le matching CVE.
3. **Quand utiliser `--os` ?** Pour identifier le système d'exploitation des cibles (requiert sudo sur Linux).
4. **`auto_scan` vs `scan --services --os` ?** `auto_scan` est progressif et interactif, `scan` avec flags est déclaratif. Utiliser `auto_scan` pour explorer, `scan` avec flags pour l'automatisation.
5. **Pourquoi le timeout OS est-il fixe à 60 s ?** Décision propriétaire D-SCAN-MODES-04. Comportement sécurisé : résultats précédents conservés, message clair.
6. **Que contient un Finding TCP sans `-sV` ?** `service_version` vide ou basé sur le numéro de port uniquement. `confidence = Confidence.POSSIBLE`.
7. **Ce que les modes de scan ne font pas :** pas de `-A`, pas de NSE automatique, pas de traceroute.

### Commit final

Une fois T01 à T10 implémentés et validés, effectuer un commit de travail sur `feature/scan-modes-01` :

```bash
git add detect/tcp_scan.py recon/device_fingerprint.py cli.py \
        tests/test_cli.py tests/test_tcp_scan.py tests/test_pipeline_integration.py \
        detect/README.md recon/README.md detect/README_scan_modes.md
git commit -m "feat(scan-modes): implement --services, --os flags and auto_scan command

- Remove -sV from default PROFILE_FLAGS (D-SCAN-MODES-01)
- Add SERVICE_DETECTION_FLAGS for optional service detection pass
- Add run_service_detection_pass() in detect/tcp_scan.py
- Add run_os_detection() public wrapper in recon/device_fingerprint.py
- Extend _run_pipeline() with enable_service_detection / enable_os_detection
- Add --services and --os flags to netlab scan (D-SCAN-MODES-02)
- Add auto_scan command with interactive -sV/-O workflow (D-SCAN-MODES-03)
- OS timeout fixed at 60s, no truncated XML parsing (D-SCAN-MODES-04)
- Prior scan results always preserved on deep-scan step failure
- Tests: new and updated for all scan modes"
```

### Critères de validation finale (tous les tickets)

```bash
# Tests complets
venv/bin/python -m pytest tests/test_cli.py tests/test_tcp_scan.py \
    tests/test_pipeline_integration.py tests/test_device_fingerprint.py \
    --tb=short -q

# Vérifications architecturales (zéro violation)
grep -rn "print(" detect/tcp_scan.py recon/device_fingerprint.py cli.py
# → aucun résultat

grep -rn "import sqlite3" detect/tcp_scan.py recon/device_fingerprint.py cli.py
# → aucun résultat

grep -rn "risk_score\s*=" detect/tcp_scan.py recon/device_fingerprint.py
# → aucun résultat (hors commentaires)

# Vérification profils sans -sV
python -c "from detect.tcp_scan import PROFILE_FLAGS; \
    assert all('-sV' not in v for v in PROFILE_FLAGS.values()), \
    'PROFILE_FLAGS contains -sV'"

# Vérification CLI
venv/bin/python cli.py scan --help | grep -E "\-\-services|\-\-os"
venv/bin/python cli.py auto_scan --help
venv/bin/python cli.py --help | grep auto_scan

# Pas de syntaxe globale --os
venv/bin/python cli.py --os 127.0.0.1 2>&1 | grep -i "no such option\|error"

# Intégrité git
git diff --check
git status --porcelain=v1 | grep -v "^??"
```

---

## Récapitulatif des dépendances

```
T01 (PROFILE_FLAGS)
├── T02 (test_tcp_scan.py)
├── T02b (test_pipeline_integration.py)  [parallèle avec T02]
└── T03 (run_service_detection_pass)
    └── T05 (étendre _run_pipeline + PipelineResult)
        ├── T06 (étendre scan() avec --services / --os)
        └── T07 (auto_scan)
            └── T08 (nouveaux tests)
                └── T10 (README + commit final)

T04 (run_os_detection)  [parallèle avec T01-T03]
└── T05 (ci-dessus)

T09 (READMEs modules)   [parallèle avec T07-T08]
└── T10
```

---

## Vérifications de non-régression obligatoires après chaque tâche

Après **T01** : `pytest tests/test_tcp_scan.py` (attendu : certains tests échouent → à corriger en T02).  
Après **T02** : `pytest tests/test_tcp_scan.py tests/test_pipeline_integration.py` → zéro échec.  
Après **T05** : `pytest tests/test_cli.py` → zéro régression sur les tests existants.  
Après **T07** : `pytest tests/test_cli.py` → zéro régression + nouveaux tests passent.  
Après **T10** : suite complète → zéro échec, zéro violation architecturale.

---

## Réponses aux findings de la revue NETLAB-SCAN-MODES-DESIGN-01-REVIEW.md

| ID | Sévérité | Traitement |
|---|---|---|
| F-01 | HIGH | **Adressé.** T04 : `run_os_detection()` attrape maintenant `DiscoveryFailed` et retourne `None`. Critères de validation mis à jour pour vérifier l'absence de propagation d'exception. |
| F-02 | HIGH | **Adressé dans DESIGN.md.** T05 Changement 4 appelle `run_os_detection(ip)` depuis `recon.device_fingerprint` — pas de référence à `_run_nmap_os`. Note explicite : pas de `except DiscoveryFailed` dans le caller. |
| F-03 | HIGH | **Adressé dans DESIGN.md §5.** |
| F-04 | MEDIUM | **Adressé dans DESIGN.md §3.** |
| F-05 | MEDIUM | **Adressé.** T03 : `_run_nmap_svc()` est maintenant spécifiée avec la politique "returncode non-zéro avec stdout non-vide → acceptable". |
| F-06 | MEDIUM | **Adressé dans DESIGN.md §6.** |
| F-07 | MEDIUM | **Adressé.** T07 step 11 précise maintenant que `all_findings` est la collection fusionnée et re-scorée, et que `result.current_findings` ne doit pas être passé à la place. |
| F-08 | NIT | **Adressé.** T03 : le prompt interne `typer.confirm()` a été supprimé de `run_service_detection_pass()`. Le docstring indique que le caller est responsable du consentement. `auto_confirm` est conservé comme paramètre d'API mais marqué "Unused". |
| F-09 | NIT | **Adressé dans DESIGN.md §3 et T05 Changement 3.** `_SCAN_CONFIRM_LABELS` doit inclure `"services_detection": "Identification des services"`. |
| F-10 | NIT | **Adressé.** T08 : ajout du test `test_auto_scan_os_proposed_even_if_discover_has_os`. |
| NF-01 | MEDIUM | **Adressé dans T05 Changement 3.** `persist_findings(svc_findings)` supprimé de step 4b. `svc_findings` ont des UUIDs neufs créés par `_parse_tcp_xml_with_states` ; step 9 opère sur `all_tcp_findings` (IDs originaux). `_merge_service_versions` enrichit `all_tcp_findings` en mémoire ; step 9 persiste les findings originaux enrichis. Aucun enregistrement orphelin. |
| NF-02 | NIT | **Adressé dans T05 Changements 3 et 4.** `active_step = "services_detection"` ajouté avant le bloc services_detection. `active_step = "os_detection"` ajouté avant le bloc os_detection. Le handler Ctrl-C existant affiche le bon label pour ces étapes. |

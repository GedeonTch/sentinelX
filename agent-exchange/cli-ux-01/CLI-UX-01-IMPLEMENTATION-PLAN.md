# CLI-UX-01 — Plan d'implémentation : Harmonisation globale de la CLI SentinelX

**Branche de référence :** `a4-arena`  
**HEAD connu :** `73303f0472b64cf8595cb0c3481374893605d2a6`  
**Date :** 2026-12-23  
**Statut :** READ ONLY — Plan pour approbation propriétaire

> **Provenance des constats.** Les numéros de ligne et citations ont été vérifiés sur l'arbre de travail courant, dont `cli.py`, `detect/smb_enum.py`, `detect/tcp_scan.py` et `recon/device_fingerprint.py` sont **identiques** au commit de référence `73303f0` (`git diff --stat 73303f0 HEAD -- <ces fichiers>` → vide ; les quatre fichiers sont également identiques entre `104c8d3` et `73303f0`). Aucun fichier source n'a été modifié pendant cette analyse. CLI-UX-01-B est déjà intégré dans `a4-arena` (merge `6d051a4`, ancêtre de `73303f0`) et n'est pas réimplémenté ; le plan ne touche que des libellés ciblés encore présents.

---

## 1. Diagnostic des problèmes confirmés

### Axe A — Présentation des résultats

| # | Problème | Localisation | Preuve actuelle |
|---|----------|--------------|-----------------|
| A1 | `_is_inventory_observation()` ne reconnaît que `device_fingerprint` | `cli.py:3140-3142` | `return finding.module == _INVENTORY_MODULE` où `_INVENTORY_MODULE = "device_fingerprint"` |
| A2 | `smb_enum` produit des Findings INFO qui sont des observations d'inventaire (domaine, users, partages, accès anonyme refusé) mais ne sont pas classés comme tels | `detect/smb_enum.py:349-354, 356-360, 362-368, 446-458` | Findings `severity=Severity.INFO`, `category=Category.NETWORK` (domaine, `smb_access_refused`, `smb_users_enumerated`) ou `Category.SERVICE` (partages) |
| A3 | `_render_smb_results()` fait sa propre classification manuelle (lignes 688-692) au lieu d'utiliser `_is_inventory_observation()` | `cli.py:688-692` | `security = [f for f in findings if f.severity.value not in ("info",) or f.target_service in (...)]` |
| A4 | `_render_smb_results()` n'affiche pas de décomptes dynamiques "Security Findings (N)" / "Inventory Observations (M)" | `cli.py:680-696` | Panel "SMB Inventory" sans compteur ; table "Findings (N total)" sans séparation explicite |
| A4b | `_render_smb_results()` perd silencieusement le Finding `smb_access_refused` (INFO/NETWORK) | `cli.py:628-631, 663-667, 688-696` | `smb_access_refused` est exclu de `domain_names`, n'est pas dans `share_findings` (catégorie NETWORK, pas SERVICE/CREDENTIAL), et n'entre pas dans `security` (INFO hors exceptions) → présent dans les Findings persistés mais jamais rendu |
| A5 | `findings show` n'explique pas **Finding State (Status)** dans la ligne d'aide | `cli.py:3329` | Ligne dim : `Severity: ... | Confidence: ... | CVSS max ... | Score (SentinelX): ...` — **State absent** |

### Axe B — Identité produit

| # | Problème | Localisation | Preuve actuelle |
|---|----------|--------------|-----------------|
| B1 | Prompt de confirmation `device_fingerprint` expose le nom de module interne | `recon/device_fingerprint.py:88` | `[device_fingerprint] Démarrer la découverte d'hôtes sur {target}?` |
| B2 | Chemin context `device_fingerprint` affiche message anglais | `recon/device_fingerprint.py:294` | `display("[yellow]Host discovery cancelled.[/yellow]")` |
| B3 | Prompt de confirmation `tcp_scan` expose le nom de module interne | `detect/tcp_scan.py:369` | `[tcp_scan] Analyser les ports TCP {ports} sur {target} (profil : {profile})?` |
| B4 | Chemin context `tcp_scan` utilise anglais + nom module interne | `detect/tcp_scan.py:562, 565` | `[tcp_scan] Scan TCP ports {ports} on {target} (profile: {profile})?` + `TCP scan cancelled.` |
| B5 | Messages `tcp_scan` exposent "nmap" dans des textes de progression/résultat | `detect/tcp_scan.py:386, 886` | `No response from nmap TCP scan on {target}.` (386) ; `Host {target} is DOWN or was not reported by nmap.` (886) |
| B5b | Messages `tcp_scan` conservent "nmap" dans des diagnostics d'erreur (conforme CA-3) | `detect/tcp_scan.py:705, 709, 712, 715, 736, 739, 742, 746, 870, 973, 997` | `nmap not found`, `nmap error`, `timed out`, `failed (exit N)`, `Failed to parse nmap TCP XML output`, `nmap XML ... invalid TCP portid` — **à conserver tels quels** (exceptions CA-3) |
| B6 | `_report_failure` dans `smb_enum` affiche message anglais | `detect/smb_enum.py:188-191` | `SMB enumeration FAILED on {target}: {reason}. No result...` |

> **Note CA-3** : Les messages d'erreur technique (`nmap not found`, `enum4linux-ng not found`, timeouts, parsing XML) **doivent conserver** le nom de l'outil. Seuls les messages **utilisateur normaux** (progression, confirmation, résultats) sont concernés.

---

## 2. Tableau problème → fichier/fonction → comportement attendu

### Axe A — Présentation

| Problème | Fichier / Fonction | Comportement attendu |
|----------|-------------------|---------------------|
| A1, A2 | `cli.py:_is_inventory_observation()` | Étendre selon une règle unique vérifiant **module + catégorie + sévérité** :<br>`True` si `module == "device_fingerprint"` ;<br>`True` si `module == "smb_enum"` ET `severity == INFO` ET `category IN (NETWORK, SERVICE)` ;<br>`False` sinon.<br>Conséquence vérifiée sur le code réel : les Findings de sécurité `smb_enum` sont tous MEDIUM/HIGH (`SMBv1`=HIGH, `smb_signing_not_required`=MEDIUM, `smb_anonymous_share_access`=MEDIUM, `smb_share_writable`=HIGH/MEDIUM, `smb_weak_password_policy`=HIGH/MEDIUM, `ADMIN$` accessible=CREDENTIAL/MEDIUM) et restent donc Security. Les observations INFO (`shares`, domaine, `smb_access_refused`, `smb_users_enumerated`) deviennent Inventory. `smb_weak_password_policy` est de catégorie `CONFIG`, donc exclu par la catégorie même si un test le forçait à INFO. |
| A3 | `cli.py:_render_smb_results()` | Remplacer la classification manuelle (l.688-692) par `security = [f for f in findings if not _is_inventory_observation(f)]` et `inventory = [f for f in findings if _is_inventory_observation(f)]`. |
| A4 | `cli.py:_render_smb_results()` | Afficher :<br>1. Panel `SMB Inventory — {target} (M observations)` avec M = `len(inventory)`<br>2. Table `Security Findings (N)` avec N = `len(security)`<br>3. Bloc `Inventory Observations (M)` stylé comme `_render_inventory_block()` |
| A4b | `cli.py:_render_smb_results()` | Dériver `security` et `inventory` via `_is_inventory_observation()` puis rendre **tous** les Findings d'inventaire dans le bloc Inventory (y compris `smb_access_refused`, `smb_users_enumerated`, domaine, partages). Plus aucun Finding persisté ne doit être silencieusement omis. |
| A5 | `cli.py:_render_finding_detail()` | Ajouter `Finding State` dans la ligne dim : `... | Score (SentinelX): ... | State: {f.status.value} — OPEN=actif, VERIFIED=confirmé par rescan, REMEDIATED=corrigé et vérifié, ACCEPTED=risque accepté`. Libellés alignés sur `FindingStatus` (`core/finding.py:85-98`). |

### Axe B — Identité produit

| Problème | Fichier / Fonction | Comportement attendu |
|----------|-------------------|---------------------|
| B1 | `recon/device_fingerprint.py:confirm_discovery()` | Prompt : `[Découverte] Démarrer la découverte d'hôtes sur {target}?` (sans `[device_fingerprint]`) |
| B2 | `recon/device_fingerprint.py:discovery_with_context()` l.294 | Message : `Découverte des hôtes annulée.` (français, cohérent avec CLI-UX-01-B) |
| B3 | `detect/tcp_scan.py:tcp_scan()` l.369 | Prompt : `[Analyse TCP] Analyser les ports TCP {ports} sur {target} (profil : {profile})?` |
| B4 | `detect/tcp_scan.py:tcp_scan_with_context()` l.562, 565 | Prompt : `[Analyse TCP] Scanner les ports TCP {ports} sur {target} (profil : {profile})?`<br>Message annulation : `Analyse TCP annulée.` |
| B5 | `detect/tcp_scan.py` messages de progression/résultat | Remplacer les fuites non diagnostiques : `No response from nmap TCP scan on {target}.` → `Aucune réponse de l'analyse TCP sur {target}.` ; `Host {target} is DOWN or was not reported by nmap.` → `Hôte {target} hors ligne ou non rapporté par l'analyse.` Conserver tel quel tout message d'erreur technique (voir B5b). |
| B5b | `detect/tcp_scan.py` diagnostics d'erreur | **Ne pas modifier** : `nmap not found`, `nmap error`, `timed out`, `failed (exit N)`, `Failed to parse nmap TCP XML output`, `nmap warning`. Exceptions CA-3 explicites. |
| B6 | `detect/smb_enum.py:_report_failure()` | Message : `Énumération SMB ÉCHOUÉE sur {target} : {reason}. Aucun résultat : ce n'est pas une absence de partages ou d'infos domaine.` |

---

## 3. Périmètre minimal des modifications

### Fichiers à modifier (READ ONLY — liste pour l'implémentation)

| Fichier | Fonctions concernées | Axe |
|---------|---------------------|-----|
| `cli.py` | `_is_inventory_observation()`, `_render_smb_results()`, `_render_finding_detail()` | A |
| `recon/device_fingerprint.py` | `confirm_discovery()`, `discovery_with_context()` | B |
| `detect/tcp_scan.py` | `tcp_scan()`, `tcp_scan_with_context()`, `_run_nmap_tcp()`, `_run_nmap_tcp_strict()`, `_check_tcp_xml()` | B |
| `detect/smb_enum.py` | `_report_failure()` | B |

### Fichiers **PAS** à modifier
- `core/logger.py` (display) — inchangé
- `core/finding.py` — modèle Finding inchangé
- `detect/udp_scan.py` — hors périmètre CLI-UX-01 (pas de commande standalone)
- `recon/passive_recon.py`, `recon/dns_enum.py` — pas de noms d'outils exposés
- `netlab doctor` — sorties conservées (CA-3 exception)

---

## 4. Découpage en lots d'implémentation indépendants

### Lot A1 — Classification inventaire unifiée (`_is_inventory_observation`)
- **Fichier** : `cli.py`
- **Changements** : Étendre `_is_inventory_observation()` pour couvrir `smb_enum` avec catégorie NETWORK/SERVICE et sévérité INFO (règle module + catégorie + sévérité)
- **Indépendance** : Aucune — base pour Lot A2 et A3

### Lot A2 — `_render_smb_results()` aligné sur T21
- **Fichier** : `cli.py`
- **Changements** : Utiliser `_is_inventory_observation()` pour séparer security/inventory ; afficher les deux blocs avec compteurs dynamiques ; réutiliser `_render_inventory_block()` pour l'inventaire
- **Dépendance** : Lot A1

### Lot A3 — `findings show` explique Finding State
- **Fichier** : `cli.py:_render_finding_detail()`
- **Changements** : Ajouter `State` dans la ligne dim explicative
- **Indépendance** : Oui (peut être fait en parallèle)

### Lot B1 — Messages `device_fingerprint` (confirmation + context)
- **Fichier** : `recon/device_fingerprint.py`
- **Changements** : Prompt sans `[device_fingerprint]` ; message annulation français dans `discovery_with_context()`
- **Indépendance** : Oui

### Lot B2 — Messages `tcp_scan` (confirmation + context + résultat)
- **Fichier** : `detect/tcp_scan.py`
- **Changements** : Prompts sans `[tcp_scan]` → `[Analyse TCP]` ; message d'annulation context en français ; reformuler les messages de résultat l.386 et l.886 sans `nmap` ; **conserver** tous les diagnostics d'erreur (`nmap not found`, timeouts, parsing XML)
- **Indépendance** : Oui (mais gros fichier — attention régressions)

### Lot B3 — Message d'échec `smb_enum` en français
- **Fichier** : `detect/smb_enum.py:_report_failure()`
- **Changements** : Traduire le message d'échec explicite
- **Indépendance** : Oui

---

## 5. Tests précis pour chaque lot

### Lot A1 — Classification
```python
# tests/test_cli.py
def test_is_inventory_observation_device_fingerprint():
    f = Finding(module="device_fingerprint", severity=Severity.INFO, ...)
    assert _is_inventory_observation(f) is True

def test_is_inventory_observation_smb_enum_domain():
    f = Finding(module="smb_enum", category=Category.NETWORK, severity=Severity.INFO, target_service="WORKGROUP", ...)
    assert _is_inventory_observation(f) is True

def test_is_inventory_observation_smb_enum_users():
    f = Finding(module="smb_enum", category=Category.NETWORK, severity=Severity.INFO, target_service="smb_users_enumerated", ...)
    assert _is_inventory_observation(f) is True

def test_is_inventory_observation_smb_enum_access_refused():
    f = Finding(module="smb_enum", category=Category.NETWORK, severity=Severity.INFO, target_service="smb_access_refused", ...)
    assert _is_inventory_observation(f) is True

def test_is_inventory_observation_smb_enum_shares_info():
    f = Finding(module="smb_enum", category=Category.SERVICE, severity=Severity.INFO, target_service="ADMIN$", ...)
    assert _is_inventory_observation(f) is True

def test_is_inventory_observation_smb_enum_security_excluded():
    # Tous les Findings de sécurité réels sont MEDIUM/HIGH et restent Security.
    cases = [
        ("SMBv1", Category.SERVICE, Severity.HIGH),
        ("smb_signing_not_required", Category.CONFIG, Severity.MEDIUM),
        ("smb_anonymous_share_access", Category.SERVICE, Severity.MEDIUM),
        ("smb_share_writable", Category.CONFIG, Severity.MEDIUM),
        ("smb_weak_password_policy", Category.CONFIG, Severity.HIGH),
    ]
    for svc, cat, sev in cases:
        f = Finding(module="smb_enum", category=cat, severity=sev, target_service=svc, ...)
        assert _is_inventory_observation(f) is False, f"{svc} should be security"

def test_is_inventory_observation_smb_enum_config_info_stays_security():
    # Garde-fou : un Finding CONFIG/INFO ne doit PAS devenir Inventory par la seule sévérité.
    f = Finding(module="smb_enum", category=Category.CONFIG, severity=Severity.INFO, target_service="smb_weak_password_policy", ...)
    assert _is_inventory_observation(f) is False

def test_is_inventory_observation_tcp_scan_not_inventory():
    f = Finding(module="tcp_scan", severity=Severity.INFO, ...)
    assert _is_inventory_observation(f) is False
```

### Lot A2 — `_render_smb_results()`
```python
# tests/test_cli.py (mock display)
def test_render_smb_results_shows_security_and_inventory_counts():
    findings = [security_finding, inventory_finding_domain, inventory_finding_users]
    with mock_display() as captured:
        _render_smb_results("192.168.1.10", findings, "session-abc")
    assert "Security Findings (1)" in captured.output
    assert "Inventory Observations (2)" in captured.output
    assert "SMB Inventory — 192.168.1.10 (2 observations)" in captured.output

def test_render_smb_results_no_findings():
    with mock_display() as captured:
        _render_smb_results("192.168.1.10", [], "session-abc")
    assert "No SMB findings" in captured.output

def test_render_smb_results_inventory_not_dropped():
    # smb_access_refused (INFO/NETWORK) doit apparaître dans Inventory Observations.
    findings = [access_refused_finding, domain_finding, security_finding]
    with mock_display() as captured:
        _render_smb_results("192.168.1.10", findings, "session-abc")
    assert "Inventory Observations (2)" in captured.output
    assert "smb_access_refused" in captured.output
```

### Lot A3 — `findings show`
```python
# tests/test_cli.py
def test_render_finding_detail_includes_state_explanation():
    f = Finding(status=FindingStatus.OPEN, ...)
    with mock_display() as captured:
        _render_finding_detail(f)
    assert "State:" in captured.output
    assert "OPEN=actif" in captured.output or "actif" in captured.output
```

### Lot B1 — `device_fingerprint` messages
```python
# tests/test_device_fingerprint.py (mock typer.confirm : le prompt est rendu par Typer)
def test_confirm_discovery_prompt_no_module_name():
    with mock_confirm(True) as confirm:
        confirm_discovery("192.168.1.0/24")
    prompt = confirm.call_args.args[0]
    assert "[device_fingerprint]" not in prompt
    assert "[Découverte]" in prompt

def test_discovery_with_context_cancelled_french():
    with mock_confirm(False), mock_display() as captured:
        discovery_with_context(...)
    assert "Découverte des hôtes annulée." in captured.output
    assert "Host discovery cancelled" not in captured.output
```

### Lot B2 — `tcp_scan` messages
```python
# tests/test_tcp_scan.py (mock display + typer.confirm : le prompt est rendu par Typer)
def test_tcp_scan_prompt_no_module_name():
    with mock_confirm(True) as confirm, mock_display(), mock_nmap_success():
        tcp_scan("192.168.1.10", "session-abc", auto_confirm=False)
    prompt = confirm.call_args.args[0]
    assert "[tcp_scan]" not in prompt
    assert "[Analyse TCP]" in prompt

def test_tcp_scan_progress_uses_product_language():
    with mock_confirm(True), mock_display() as captured, mock_nmap_success():
        tcp_scan("192.168.1.10", "session-abc", auto_confirm=False)
    assert "Analyse des ports TCP en cours" in captured.output

def test_tcp_scan_host_down_message_no_nmap():
    with mock_display() as captured, mock_nmap_down():
        with pytest.raises(TcpScanFailed):
            tcp_scan("192.168.1.10", "session-abc", auto_confirm=True)
    assert "nmap" not in "\n".join(captured.user_messages)
    assert "non rapporté par l'analyse" in captured.output

def test_tcp_scan_error_diagnostic_keeps_tool_name():
    # CA-3 : un diagnostic d'erreur conserve le nom de l'outil.
    with mock_display() as captured, mock_nmap_missing():
        tcp_scan("192.168.1.10", "session-abc", auto_confirm=True)
    assert "nmap not found" in captured.output

def test_tcp_scan_with_context_prompt_french():
    with mock_confirm(True), mock_display() as captured:
        tcp_scan_with_context(..., auto_confirm=False)
    assert "[Analyse TCP]" in captured.output
    assert "Scan TCP ports" not in captured.output
```

### Lot B3 — `smb_enum` échec
```python
# tests/test_smb_enum.py (mock display)
def test_report_failure_french():
    with mock_display() as captured:
        _report_failure("192.168.1.10", "timeout")
    assert "Énumération SMB ÉCHOUÉE" in captured.output
    assert "Aucun résultat" in captured.output
    assert "FAILED" not in captured.output  # English word removed
```

> **Tests existants à aligner (impact factuel vérifié sur `73303f0`).** Lot B1 change un prompt déjà asserté par les tests issus de CLI-UX-01-B : `tests/test_device_fingerprint.py:360-365`, `tests/test_scan_confirmations.py:27, 140, 150`, `tests/test_cli.py:777`. Lot B3 change le message d'échec asserté par `tests/test_cli.py:2267` (`SMB enumeration FAILED`) et `tests/test_smb_enum.py:1828` (`FAILED`). Ces assertions doivent être alignées dans le même lot ; aucune fonctionnalité CLI-UX-01-B n'est réimplémentée.

---

## 6. Risques de régression

| Risque | Probabilité | Impact | Mitigation |
|--------|-------------|--------|------------|
| Changement `_is_inventory_observation()` casse `_render_grouped_findings` (T21) | Moyenne | Élevé | Tests T21 existants (`TestFindingsListGroupedByMachine`) + nouveaux tests A1 |
| `_render_smb_results()` nouveau rendu casse `TestSmbEnumCliOutcomes` | Faible | Moyen | Tests mock `display` vérifiant structure, pas contenu exact |
| Messages `tcp_scan` : confusion erreurs techniques vs messages utilisateur | Moyenne | Moyen | Conserver "nmap not found", "netlab doctor" dans erreurs ; ne changer que progression/confirmation/résultats |
| `discovery_with_context` / `tcp_scan_with_context` : chemins Sentinel Monitor | Faible | Faible | Ces chemins sont internes (Sentinel) ; tests `test_sentinel_*` existants |
| Classification `smb_enum` : Findings `smb_weak_password_policy` (HIGH/MEDIUM) ne doivent PAS devenir inventory | Élevée si mal fait | Élevé | Règle catégorie+sévérité explicite (CONFIG exclu) ; tests A1 couvrent les cinq Findings de sécurité |

---

## 7. Estimation de complexité

| Lot | Fichiers | Lignes modifiées ~ | Complexité | Durée estimée |
|-----|----------|-------------------|------------|---------------|
| A1 | `cli.py` | 15-20 | Faible | 0.5 j |
| A2 | `cli.py` | 30-40 | Moyenne | 1 j |
| A3 | `cli.py` | 5-10 | Faible | 0.25 j |
| B1 | `recon/device_fingerprint.py` | 10-15 | Faible | 0.5 j |
| B2 | `detect/tcp_scan.py` | 40-60 | Moyenne-Élevée | 1.5 j |
| B3 | `detect/smb_enum.py` | 5-10 | Faible | 0.25 j |
| **Total** | **4 fichiers** | **~100-150** | **Moyenne** | **~4 j** |

> Note : Lot B2 est le plus risqué car `tcp_scan.py` est central et très testé. Prévoir temps pour vérification non-régression complète.

---

## 8. Ordre d'implémentation recommandé

1. **Lot A1** — Base de classification (requis pour A2)
2. **Lot A2** — `_render_smb_results()` aligné T21 (dépendance A1)
3. **Lot A3** — `findings show` State (indépendant, rapide)
4. **Lot B1** — `device_fingerprint` messages (indépendant)
5. **Lot B3** — `smb_enum` échec français (indépendant, rapide)
6. **Lot B2** — `tcp_scan` messages (dernier, plus risqué, tester en dernier)

> Rationale : Faire d'abord les changements structurels (Axe A) qui impactent la cohérence globale, puis les messages utilisateur (Axe B) du plus simple au plus complexe. Lot B2 en dernier pour isoler son risque.

---

## 9. Critères de validation finale

| CA | Critère | Comment vérifier |
|----|---------|------------------|
| CA-1 | `smb_enum` affiche `Security Findings (N)` et `Inventory Observations (M)` avec N,M calculés | `netlab smb_enum -t <target>` → vérifier panels/tables |
| CA-2 | `findings show <ID>` explique Severity, Confidence, **State**, Score | `netlab findings show <id> -s <session>` → vérifier ligne dim |
| CA-3 | Aucun nom d'outil interne (`nmap`, `enum4linux-ng`) dans messages utilisateur normaux | Grep `display(` sur fichiers modifiés ; **conserver** les diagnostics : `nmap not found`, `nmap error`, timeouts, `failed (exit N)`, `Failed to parse ... XML`, `enum4linux-ng not found` |
| CA-4 | `evidence.command` conserve la commande réelle | Vérifier `Finding.evidence.command` non modifié dans code |
| CA-5 | Tests mock `display()` vérifient absence noms outils | Nouveaux tests dans `test_cli.py`, `test_tcp_scan.py`, `test_device_fingerprint.py`, `test_smb_enum.py` |
| CA-6 | Aucune régression T21 / `_render_grouped_findings` | `pytest tests/test_cli.py -k "T21 or grouped"` → 11 passed |
| CA-7 | `_is_inventory_observation()` reste point unique de classification | Recherche `if.*severity.*info` ou classification manuelle → aucune hors `_is_inventory_observation()` |

---

## 10. Clarifications requises (ne pas inventer de règle)

Les points suivants ne sont pas tranchés par les sources existantes. Le plan propose une option par défaut, mais l'implémentation ne doit pas être lancée sur ces points sans confirmation propriétaire.

| # | Question | Option par défaut proposée | Impact |
|---|----------|---------------------------|--------|
| C1 | `No response from nmap TCP scan` (l.386) et `Host ... not reported by nmap` (l.886) sont-ils des « messages utilisateur normaux » (à reformuler) ou des « erreurs de diagnostic » (à conserver, CA-3) ? | Les traiter comme messages de résultat → reformuler sans `nmap` | Lot B2 uniquement |
| C2 | La classification `smb_enum` doit-elle reposer sur `severity == INFO AND category IN (NETWORK, SERVICE)` (règle générique) ou sur une liste explicite de services d'inventaire ? | Règle générique catégorie+sévérité (couvre le code réel, robuste aux nouveaux services) | Lot A1 |
| C3 | Faut-il conserver le Panel « SMB Inventory » (domaine/users/policy/partages) **en plus** du nouveau bloc « Inventory Observations », ou le fusionner pour éviter un doublon visuel ? | Conserver le Panel comme synthèse ET ajouter le bloc normalisé ; risque de redondance à arbitrer | Lot A2 |

> Aucune autre ambiguïté bloquante n'a été identifiée. Les CA-1 à CA-7 sont couverts une fois C1–C3 tranchés.

---

## 11. Recommandation finale

### ✅ **READY FOR OWNER APPROVAL**

**Justification :**
- Diagnostic complet basé sur examen du code réel (pas de suppositions), numéros de ligne vérifiés sur `73303f0`
- Périmètre minimal identifié (4 fichiers, ~120 lignes)
- Tous les critères d'acceptation (CA-1 à CA-7) couverts par des tests précis
- Lots indépendants permettant validation incrémentale
- Risques documentés avec mitigations
- Respect strict des contraintes : T21 préservé, `_is_inventory_observation()` point unique, `evidence.command` intact, CLI-UX-01-B non réouvert, aucun nom d'outil retiré des diagnostics techniques
- Aucune décision produit nouvelle — uniquement alignement sur spécifications existantes

**Réserve d'approbation :** trois clarifications (C1–C3, §10) restent à trancher par le propriétaire avant le lot concerné. Elles ont une option par défaut et ne bloquent pas la revue du plan.

**Prochaine étape après approbation :** trancher C1–C3, puis implémenter dans l'ordre recommandé, avec checkpoints après chaque lot.
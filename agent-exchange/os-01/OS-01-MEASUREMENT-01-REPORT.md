# OS-01-MEASUREMENT-01 — Rapport de diagnostic et de mesure

- **Date :** 2026-12-24
- **Dépôt :** `GedeonTch/sentinelX`
- **Branche de référence :** `a4-arena` (`origin/a4-arena`)
- **HEAD de référence vérifié :** `d9509ab83c22835de479ebefd37c9ebaa9981fd5` (`git ls-remote origin refs/heads/a4-arena`)
- **Branche de travail :** `os-01/measurement-01` (worktree isolé `.worktrees/os-01-measurement-01`)
- **Nature :** diagnostic et mesure uniquement — **aucune modification de code de production**
- **Résultat global :** **`BLOCKED`** (mesure réelle réseau impossible : aucune cible de laboratoire joignable sur interface dédiée et élévation non interactive indisponible). La perte de `stdout`/`stderr` partiels lors d'un `TimeoutExpired` dans `_run_nmap()` est en revanche **démontrée hors réseau** par tests synthétiques.

> Aucun verdict `PASS` n'est revendiqué pour OS-01 : cette mission ne corrige aucun défaut et n'implémente aucune décision. DEC-12 reste ouverte.

---

## 1. Préconditions et vérification Git

| Élément | Valeur observée |
|---|---|
| `origin/a4-arena` (vérifié via `git ls-remote origin refs/heads/a4-arena`) | `d9509ab83c22835de479ebefd37c9ebaa9981fd5` (`merge(T23-B): integrate silent event state for host_ports_initialized`) |
| `a4-arena` local du checkout principal (non modifié) | `5cd6716d2bfe51f19d4736dc010e26e7eb945feb` (en avance locale avec des merges non poussés ; diff limité à 2 libellés UX dans `recon/device_fingerprint.py` l.88 et l.294, sans décalage de lignes) |
| Base de `os-01/measurement-01` | `d9509ab83c22835de479ebefd37c9ebaa9981fd5` |
| Fichiers de production modifiés | Aucun (`recon/device_fingerprint.py`, `core/process_control.py`, `core/nmap_privileges.py`, `cli.py` intacts) |
| Branches `main` et `a4-arena` | Non touchées |
| Outils observés | Python `3.12.3`, Nmap `7.94SVN` (`x86_64-pc-linux-gnu`), `sudo` présent (`/usr/bin/sudo`) |

---

## 2. Documents lus

Dans l'ordre requis par `AGENTS.md` :

1. `docs/project-reference/README.md`
2. `docs/MASTER-REFERENCE.md` (DEC-12 listée comme « non instruite », §5bis)
3. `docs/IMPLEMENTATION-TRACKING.md` (mention d'une cible de laboratoire documentée, §SMB-02 / §SMB-05)
4. `sxag/AGENT-ROUTING.md`
5. `docs/project-reference/roadmap-v2.2-final/docs-proposees/PLAN-tickets-global.md` (§4.4, OS-01 et DEC-12)
6. `recon/device_fingerprint.py`, `core/process_control.py`, `core/nmap_privileges.py`
7. `tests/test_device_fingerprint.py`, `tests/test_process_control.py`
8. `cli.py` (l.1181–1233, intégration de `fingerprint()` et `os_detection_failures`)

> **Écart documentaire relevé :** `PLAN-tickets-global.md` (établi à `9034f01`) cite `_run_nmap_os` en l.181 et `timeout=60` en l.196, ainsi que « deux messages distincts sous un même libellé ». Sur `origin/a4-arena` (`d9509ab`), `_run_nmap_os` est en **l.469–490**, `timeout=60` en **l.490**, et `fingerprint()` affiche déjà deux messages distincts entre `os_xml is None` (l.173–178) et `not _has_os_match(os_xml)` (l.179–183).

---

## 3. Analyse statique du chemin d'exécution

Chemin principal examiné : `fingerprint()` → `_run_nmap_os()` → `_run_nmap()` → `run_process()`.

### 3.1 Application du timeout de 60 secondes

- `recon/device_fingerprint.py:469-490` (`_run_nmap_os`) :
  - construit `base_cmd = ["nmap", "-O", "--osscan-guess", "-oX", "-", ip]` (l.484) ;
  - applique `build_nmap_command(base_cmd, privileged=True)` (l.486) — sous Linux non-root, préfixe uniquement avec `/usr/bin/sudo` sans `-E` ni `-S` (`core/nmap_privileges.py:122-132`) ;
  - appelle `return _run_nmap(cmd, timeout=60)` (**l.490**), valeur **codée en dur**, non configurable, et sans `should_stop`.
- `recon/device_fingerprint.py:493-506` (`_run_nmap`) transmet `timeout=60` et `should_stop=None` à `run_process(cmd, timeout, should_stop)`.
- `core/process_control.py:78-85` (`run_process`) : lorsque `should_stop is None` et `env is None`, délègue exactement à `subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)`.
- **Chemin parallèle existant (TOOL-01 L3 lot 4, non branché sur `fingerprint()`)** : `os_with_context()` (`recon/device_fingerprint.py:347-430`) possède également un paramètre par défaut `timeout: int = 60` (l.352) et appelle `run_process_raw(argv, timeout)` (`core/process_control.py:127-170`).

### 3.2 Traitement de `subprocess.TimeoutExpired` et perte de données partielles

1. **Dans `run_process(..., should_stop=None)`** (`core/process_control.py:82`) : `subprocess.run(..., capture_output=True, text=True, timeout=timeout)` lève `subprocess.TimeoutExpired` en **peuplant `exc.stdout` et `exc.stderr`** avec les octets déjà émis par le processus fils (type observé sous Python 3.12.3 : `bytes`, même avec `text=True`).
2. **Dans `_run_nmap()`** (`recon/device_fingerprint.py:518-520`) :
   ```python
   except subprocess.TimeoutExpired as exc:
       display(f"[yellow]nmap timed out after {timeout}s — skipping.[/yellow]")
       raise DiscoveryFailed(f"nmap timed out after {timeout}s") from exc
   ```
   - `exc.stdout` et `exc.stderr` ne sont **ni lus, ni journalisés, ni décodés, ni retournés**.
   - **Toute sortie partielle (XML tronqué ou diagnostic stderr) est définitivement perdue.**
3. **Dans `fingerprint()`** (`recon/device_fingerprint.py:168-172`) :
   ```python
   try:
       os_xml = _run_nmap_os(ip)
   except DiscoveryFailed:
       # Operational OS failure only: ping discovery remains valid.
       os_xml = None
   ```
   - L'exception `DiscoveryFailed("nmap timed out after 60s") from exc` est **avalée** et convertie en `os_xml = None`.
   - En amont de ce point, le message terminal émis par `_run_nmap()` (`nmap timed out after 60s — skipping.`) est la **seule** trace distinguant un timeout d'une autre défaillance opérationnelle.
4. **Contraste — `_run_interruptible()`** (`core/process_control.py:89-124`, chemin avec `should_stop != None`, non utilisé par `_run_nmap_os`) : l.110 lève `subprocess.TimeoutExpired(cmd, timeout)` **sans** `output` ni `stderr` (`exc.stdout` et `exc.stderr` valent `None`).
5. **Contraste — `run_process_raw()`** (`core/process_control.py:147-154`, chemin `os_with_context()`) : récupère et décode `exc.stdout` et `exc.stderr` via `_decode_output()` (`bytes`/`str`/`None`) et retourne un `RawNmapResult(returncode=None, stdout=..., stderr_redacted=..., timed_out=True)`.

### 3.3 Validité XML d'une sortie partielle

Une sortie XML Nmap interrompue par timeout n'est pas fermée (`</os>`, `</host>`, `</nmaprun>` absents) : `xml.etree.ElementTree.fromstring()` lève `ET.ParseError`. Dans le code actuel :
- `_has_os_match()` (l.667-683) retourne `False` sur `ET.ParseError` ;
- `_detect_os()` (l.686-731) retourne `("", Confidence.CONFIRMED)` sur `ET.ParseError`.

Une sortie partielle ne peut donc **en aucun cas** être considérée comme une empreinte XML valide ou complète.

---

## 4. Distinction entre timeout, absence d'`osmatch` et erreurs d'exécution

| Scénario | Retour de `_run_nmap()` | Retour de `_run_nmap_os()` | Message terminal (`display()`) | `os_detection_failures` | Statut `discover` dans `cli.py` (l.1199-1212) | Hôte conservé ? | `[os]` dans `evidence.raw` ? |
|---|---|---|---|---|---|---|---|
| Timeout 60 s (`TimeoutExpired`) | `display(...)` puis `raise DiscoveryFailed("nmap timed out after 60s")` ; **`exc.stdout`/`exc.stderr` jetés** | Exception attrapée dans `fingerprint()` → `os_xml = None` | 1. `nmap timed out after 60s — skipping.`<br>2. `Identification du système indisponible pour <ip> ; hôte conservé sans empreinte du système (aucun système déduit).` | **+1** | `partial` (`discover_status="OK"`) | Oui (`service_version=""`) | Non |
| `returncode != 0` (ex. erreur privilèges) | `display("nmap command failed (exit N): <stderr[:200]>")` puis `return None` | `None` | 1. `nmap command failed (exit N): ...`<br>2. `Identification du système indisponible pour <ip> ; hôte conservé sans empreinte du système (aucun système déduit).` | **+1** | `partial` (`discover_status="OK"`) | Oui (`service_version=""`) | Non |
| `SudoUnavailable` (`sudo` absent) | non appelé | `display(exc)` puis `return None` | 1. `Opération Nmap privilégiée impossible : sudo est introuvable...`<br>2. `Identification du système indisponible pour <ip> ; hôte conservé sans empreinte du système (aucun système déduit).` | **+1** | `partial` (`discover_status="OK"`) | Oui (`service_version=""`) | Non |
| `returncode == 0`, `stdout` vide ou espaces | `return None` (l.514), **aucun message propre** | `None` | `Identification du système indisponible pour <ip> ; hôte conservé sans empreinte du système (aucun système déduit).` | **+1** | `partial` (`discover_status="OK"`) | Oui (`service_version=""`) | Non |
| `FileNotFoundError` / `OSError` / `UnicodeDecodeError` | `display(...)` puis `raise DiscoveryFailed(...)` | Exception attrapée dans `fingerprint()` → `os_xml = None` | 1. message d'erreur `_run_nmap`<br>2. `Identification du système indisponible pour <ip> ; hôte conservé sans empreinte du système (aucun système déduit).` | **+1** | `partial` (`discover_status="OK"`) | Oui (`service_version=""`) | Non |
| `returncode == 0`, XML non vide sans `<osmatch name="...">` | `return result.stdout` | XML string | `Aucune empreinte du système exploitable obtenue pour <ip> ; aucun système déduit.` | **0** (non incrémenté) | `ok` (`discover_status="OK"`) | Oui (`service_version=""`) | Oui (`[os]\n...`, sans `[os-confidence]`) |
| `returncode == 0`, XML valide avec `<osmatch>` | `return result.stdout` | XML string | Aucun avertissement OS | **0** | `ok` (`discover_status="OK"`) | Oui (`service_version=<os_name>`, `confidence=CONFIRMED`) | Oui (`[os]` + `[os-confidence]`) |

### Impact fonctionnel observé dans la chaîne de découverte

- **L'hôte découvert n'est jamais supprimé** en cas d'échec OS ou d'absence d'`osmatch` (`_parse_host()` produit toujours un `Finding` avec `confidence=Confidence.CONFIRMED` pour la présence de l'hôte).
- `cli.py:1193-1198` persiste `host_findings` et alimente `active_ips` : les phases suivantes (TCP, UDP, etc.) continuent normalement.
- En cas de timeout / erreur / `SudoUnavailable` / stdout vide, `os_detection_failures` est incrémenté et `cli.py:1202-1210` marque l'étape `discover` comme `partial` (tout en conservant `discover_status = "OK"`).
- En revanche, `result` ne distingue pas programmatiquement un timeout d'une erreur `sudo` ou d'un `exit 1` : tout est agrégé dans le seul entier `os_detection_failures`.
- Un `returncode == 0` sans `<osmatch>` (y compris si le XML était malformé mais non vide) n'incrémente pas `os_detection_failures` et produit `discover` = `ok`.

---

## 5. Preuves hors réseau

### 5.1 Suite de tests existante sur `origin/a4-arena` (`d9509ab`)

Commande exécutée (HOME isolé, `umask 022`) :

```bash
pytest tests/test_device_fingerprint.py tests/test_process_control.py --tb=short -q
```

Résultat : **`63 passed, 2 failed` (exit 1)** en 7,72 s.

Les 2 échecs préexistants concernent le rendu transitoire de `Rich Progress` dans `tests/test_device_fingerprint.py` (`TestOperationalMessages.test_pass_one_progress_label_is_operational` et `TestOperationalMessages.test_pass_two_progress_label_is_operational`) lorsque les mocks retournent instantanément ; aucun fichier n'a été modifié.

### 5.2 Tests synthétiques dédiés OS-01 (hors réseau, sans Nmap)

Exécutés contre le code non modifié de `os-01/measurement-01` via un script pytest hors dépôt (`scratch/test_os01_synthetic.py`, Python `3.12.3`, `pytest 9.1.1`) :

**Résultat : `8 passed, 1 warning` (exit 0) en 3,01 s.**

| Test | Scénario | Preuve observée |
|---|---|---|
| `test_01` | Sous-processus réel émettant du XML partiel puis dépassant le timeout (`should_stop=None`) | `run_process()` lève `TimeoutExpired` avec `exc.stdout` de type **`bytes`** contenant la sortie partielle ; `ET.fromstring()` lève `ET.ParseError` ; `_has_os_match()` retourne `False` ; `_detect_os()` retourne `("", Confidence.CONFIRMED)`. `_run_nmap()` affiche uniquement `nmap timed out after 0.25s — skipping.`, lève `DiscoveryFailed`, et **jette `exc.stdout`**. |
| `test_02` | Sous-processus réel émettant du texte sur `stderr` puis dépassant le timeout | `run_process()` peuple `exc.stderr` (`bytes`) avec le diagnostic ; `_run_nmap()` **jette `exc.stderr`** et n'en affiche rien. |
| `test_03` | Contraste : `run_process(..., should_stop=lambda: False)` | `_run_interruptible()` lève `TimeoutExpired` avec `exc.stdout is None` et `exc.stderr is None`. |
| `test_04` | Contraste : `run_process_raw()` (chemin TOOL-01) | Retourne `RawNmapResult(timed_out=True, returncode=None)` en **conservant et décodant** `stdout` et `stderr_redacted`. |
| `test_05` | `fingerprint()` sur timeout OS avec `stdout` partiel | 1 `Finding` conservé, `service_version=""`, `confidence=CONFIRMED`, `[os]` absent de `evidence.raw`, `os_detection_failures == 1`, les deux messages (timeout puis indisponible) émis. |
| `test_06` | `fingerprint()` sur fin normale `exit 0` sans `<osmatch>` | 1 `Finding` conservé, `service_version=""`, `[os]` présent dans `evidence.raw`, `[os-confidence]` absent, `os_detection_failures == 0`, message distinct `Aucune empreinte du système exploitable...`. |
| `test_07` | `fingerprint()` sur fin normale `exit 0` avec `<osmatch accuracy="100">` | 1 `Finding` conservé, `service_version="Linux 2.6.9 - 2.6.33"`, `confidence=CONFIRMED`, `[os-confidence]\nprobable` dans `evidence.raw`, `os_detection_failures == 0`. |
| `test_08` | `fingerprint()` sur `exit 1` (erreur privilèges) | 1 `Finding` conservé, `os_detection_failures == 1`, même branche `os_xml is None` que le timeout après le message `nmap command failed (exit 1): ...`. |

---

## 6. Mesure réelle sur le réseau autorisé

**Statut : `BLOCKED — no authorized target reachable and non-interactive privileged execution unavailable`.**

Vérifications factuelles effectuées (sans scan de plage, sans cible externe, sans élévation interactive, aucune adresse interne publiée) :

| Condition requise | Observation agrégée |
|---|---|
| Cible de laboratoire documentée | Une cible de laboratoire (VM Metasploitable 2) est mentionnée dans `docs/IMPLEMENTATION-TRACKING.md` (tests propriétaires SMB-02/SMB-05 antérieurs). |
| Disponibilité réseau de la cible | L'interface dédiée de laboratoire (host-only) est **DOWN** ; aucune VM VirtualBox n'est en cours d'exécution (`VBoxManage list runningvms` vide). La route système vers la cible documentée retombe sur la passerelle par défaut sans fil — **aucun paquet n'a été envoyé**. |
| Privilèges pour `nmap -O` | Utilisateur courant non-root (`uid=1000`). `sudo -n true` échoue (`code 1` : mot de passe requis ; aucune élévation interactive autorisée). `/usr/bin/nmap` ne possède aucune capability POSIX (`getcap` vide). |
| Version locale de Nmap | `7.94SVN` (`x86_64-pc-linux-gnu`). |
| Durée réelle / statut / `osmatch` / validité XML | **NON MESURÉ** (`BLOCKED`). Aucune comparaison 60 s vs 120 s n'a été exécutée. |

---

## 7. Synthèse des résultats

| Dimension | Verdict | Justification |
|---|---|---|
| Perte de `exc.stdout`/`exc.stderr` partiels sur timeout dans `_run_nmap()` | **REPRODUCED (hors réseau)** | `test_01` et `test_02` montrent que Python 3.12 remplit `exc.stdout` et `exc.stderr` (`bytes`) mais `_run_nmap()` (l.518-520) les ignore intégralement. |
| Distinction des messages entre timeout et absence d'`osmatch` | **Déjà présente** sur `d9509ab` | `_run_nmap()` affiche `nmap timed out after 60s — skipping.` puis `fingerprint()` affiche `Identification du système indisponible...` (`os_detection_failures += 1`), distinct de `Aucune empreinte du système exploitable...` (`os_detection_failures == 0`). En revanche, timeout, `exit != 0`, `SudoUnavailable` et stdout vide partagent tous la même agrégation `os_detection_failures`. |
| Le timeout de 60 s est-il réellement atteint en conditions réelles ? | **`BLOCKED`** | Aucune cible de laboratoire active/joignable sur interface dédiée et pas de privilèges non interactifs pour `nmap -O`. |
| Une sortie partielle perdue contient-elle un XML valide exploitable ? | **Non** | Un XML Nmap interrompu est malformé (`ET.ParseError`) et ne doit jamais être promu en empreinte confirmée. |

**Verdict mission : `BLOCKED`** (les causes structurelles côté code sont documentées et prouvées hors réseau, mais la mesure réelle de la durée `nmap -O` sur cible autorisée reste à exécuter par le propriétaire ou dans un environnement de laboratoire actif).

---

## 8. Recommandation technique (non implémentée)

Pour éclairer la décision propriétaire sur **OS-01** et **DEC-12** :

1. **Avant toute modification du timeout (DEC-12)** : exécuter la mesure réelle `nmap -O --osscan-guess -oX - <cible_lab>` depuis le poste propriétaire lorsque la VM de laboratoire est démarrée et avec `sudo` interactif, en relevant durée réelle, code retour, présence d'`osmatch` et validité XML (et en comparant 60 s vs 120 s **uniquement** si le plafond de 60 s est atteint).
2. **Décider s'il faut conserver `stderr` / diagnostic structuré lors d'un timeout** : `_run_nmap()` pourrait journaliser un extrait tronqué et décodé de `exc.stderr` (en réutilisant `_decode_output()` / `redact_diagnostic()` de `core/process_control.py`, ou en convergent vers `os_with_context()` / `run_process_raw()`) **sans** jamais parser un XML partiel comme empreinte OS confirmée.
3. **Clarifier le contrat de `FingerprintFindings` / `cli.py`** : décider si le compteur doit rester un compteur global `os_detection_failures` ou distinguer explicitement les causes (`timeout`, `privilege_error`, `process_error`, `empty_output`, `no_match`).
4. **Ne pas modifier le parsing XML pour accepter des sorties tronquées.** Un timeout doit rester un échec explicite (ou état `TIMEOUT` dans le chemin `os_with_context()`), jamais un succès silencieux.
5. **Reconcilier la référence documentaire `PLAN-tickets-global.md`** (§4.4 OS-01 cite d'anciennes lignes `l.181`/`l.196` et un état antérieur des messages).

---

## 9. Traçabilité SXAG

- **Skills chargés :** `verification-loop` (`sxag/core/skills/verification-loop/SKILL.md`, vérifications finales en lecture seule).
- **Skills non déclenchés :** `tdd-workflow`, `security-review` (mission de diagnostic pur, aucune modification de code de production ni de contrat).
- **Spécialistes :** `NOT SOLICITED` (aucune implémentation ni surface multi-modules modifiée).
- **Shared Memory :** `project_id="sentinelx-os-01-measurement-01"` (le `project_id="sentinelx"` historique échoue sur `origin/a4-arena` à cause d'une entrée antérieure dont `evidence_refs` est absent du commit `d9509ab` ; aucune entrée historique n'a été modifiée). Checkpoints : `START` `29b945c6-2c19-4529-830d-f036d0f192b4`, `END` `7d88fa54-76b0-4ab8-a38a-07a009c98b25`.
- **Contrôles finaux (`verification-loop` lecture seule) :** `git diff --check` propre, zéro fichier de production modifié, zéro adresse IP interne ou nom d'interface exposé dans le rapport, `mypy` et `ruff` absents du venv (`NOT PERFORMED`).

# SENTINELX — SCAN-01 : plan de validation propriétaire en laboratoire

**Document de préparation — aucun scan, aucun test, aucune implémentation n'a été exécuté pour le produire.**

- Dépôt : `/home/anonymous/sentinelX` (adapter `$REPO` si nécessaire).
- Branche : `a4-arena` — HEAD : `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`.
- Documents de référence : `ANTIGRAVITY-REVIEW.md`, `AGENT-EXCHANGE.md`, `CROSS-REVIEW.md` (conservés sans modification). Aucun fichier `DEEPSEEK-ANALYSIS.md` n'existait au moment de la préparation ; il n'a pas été recréé.
- Objectif : permettre au propriétaire d'exécuter les scénarios SCAN-01 dans son laboratoire VirtualBox, de capturer des preuves comparables et de décider ensuite du contrat de fiabilité, de l'interface et des budgets de temps.
- Règle de lecture : pour chaque scénario, **« Actuel (code) » n'est pas « cible »**. La colonne « Actuel » décrit ce que le code présent fait aujourd'hui ; la colonne « Cible » décrit une exigence à valider, pas une fonctionnalité déjà livrée.

---

## 0. Sécurité, périmètre et prérequis généraux

### 0.1 Règles non négociables

1. **Réseau isolé uniquement** : VirtualBox Host-only (`vboxnet0`) ou Internal Network. **Jamais Bridged**, jamais de cible publique, jamais de plage inconnue.
2. **Cibles uniquement les VM du laboratoire** : Kali, Metasploitable 2, Kioptrix, DVWA. Le propriétaire doit pouvoir citer l'IP et la VM pour chaque test.
3. **Ports limités** : un port ou une petite liste (≤ 32 ports) pour les tests ciblés. **Aucun `-p-`**, aucun scan 65 535 ports, aucun scan de plage `/16`.
4. **Pas d'agressivité gratuite** : `normal` par défaut ; `aggressive` seulement si un scénario le justifie ; pas de `-T5`.
5. **Snapshot avant toute modification** de service, de bannière ou de pare-feu. Restaurer après le bloc.
6. **Pare-feu** : règles temporaires et **ciblées** (port, protocole, IP source Kali). **Jamais `iptables -F`, `nft flush ruleset`, `ufw reset`**. Supprimer la règle avec la même spécification exacte.
7. **Ne pas désactiver** les protections de l'hôte Ubuntu, ni le pare-feu global de Kali.
8. **Pas de secrets** dans les preuves : aucune capture de mot de passe, clé, cookie ou contenu de vault.
9. **Ne pas lancer tous les scénarios d'un coup** : suivre les blocs §11 et restaurer les snapshots entre les blocs qui modifient les services.

### 0.2 Matériel et ordre de démarrage (8 Go RAM, HDD)

- Hôte Ubuntu + VirtualBox 7.2.16 : laisser au moins 2 Go à l'hôte.
- **Bloc réseau typique** : Kali (2 Go, 2 vCPU) + **une seule** cible (1–2 Go, 1 vCPU). Ne pas démarrer Metasploitable 2, Kioptrix et DVWA ensemble.
- Metasploitable 2 : ~1 Go ; Kioptrix : 512 Mo–1 Go ; DVWA : ~1 Go.
- Si la machine chauffe ou swappe, réduire à Kali + cible la plus légère et reporter les tests OS/timeouts.
- Snapshots : `VBoxManage snapshot "<VM>" take "scan01-<bloc>-avant"` (VM éteinte de préférence), restauration `VBoxManage snapshot "<VM>" restore "scan01-<bloc>-avant"`.

### 0.3 Variables de travail (à adapter après la découverte INV)

Créer un fichier `~/scan01-lab/lab_env.sh` :

```bash
export REPO="$HOME/sentinelX"          # chemin du dépôt
export PY="$REPO/venv/bin/python"     # interpréteur du venv
export CLI=("$PY" "$REPO/cli.py")     # commande CLI actuelle
export LAB="$HOME/scan01-lab"
export EVID="$LAB/evidence/$(date +%Y%m%d-%H%M%S)"
export LAB_PREFIX="192.168.56."       # préfixe du réseau isolé, à confirmer
export KALI_IP="192.168.56.10"        # à remplacer par l'IP réelle de Kali
export TARGET_IP="192.168.56.20"      # à remplacer par l'IP réelle de la cible
export TARGET_NAME="metasploitable2"  # ou kioptrix / dvwa / kali
mkdir -p "$EVID"

lab_assert_ip() {
  case "$1" in
    ${LAB_PREFIX}*) ;;
    *) echo "REFUS: $1 n'est pas dans le laboratoire ($LAB_PREFIX*)" >&2; return 1 ;;
  esac
}
```

**Chaque commande qui scanne doit être précédée de `lab_assert_ip "$TARGET_IP"`.** Les commandes de ce plan utilisent `$TARGET_IP` ; ne jamais remplacer par une IP publique.

---

## 1. Phase de découverte préalable (INV)

But : connaître l'état réel avant de fixer les procédures. **Ne pas modifier le réseau avant cette phase.**

### INV-01 — Identité réseau de Kali

- Priorité : bloquante.
- Prérequis : Kali démarrée, connectée au réseau Host-only/Internal.
- Commandes (dans Kali) :
  ```bash
  ip -br addr
  ip route
  hostname -I
  ```
- À noter : interface (ex. `eth0`), IPv4 de Kali, passerelle éventuelle, réseau CIDR.
- Preuve : `stdout.txt`, `date.txt`, `command.txt` dans `$EVID/INV-01/`.
- Décision : renseigner `KALI_IP` et `LAB_PREFIX` dans `lab_env.sh`.

### INV-02 — Identité et système de la cible

- Priorité : bloquante.
- Prérequis : une seule cible démarrée, même réseau que Kali.
- Commandes (console de la cible, ou SSH si déjà configuré) :
  ```bash
  hostname
  cat /etc/os-release 2>/dev/null || cat /etc/issue
  ip -br addr
  ip route
  ```
- À noter : nom, OS/version, interface, IPv4. Renseigner `TARGET_IP`, `TARGET_NAME`.
- Preuve : capture console/SSH dans `$EVID/INV-02/`.
- Incertitude : Metasploitable 2 est ancien ; `ip` peut manquer → essayer `ifconfig -a`, `cat /etc/network/interfaces`. Ne pas installer de paquet sans snapshot.

### INV-03 — Outils de Kali

- Priorité : bloquante.
- Commandes :
  ```bash
  nmap --version
  python3 --version
  ss -lntup
  command -v iptables && iptables --version
  command -v nft && nft --version
  command -v tcpdump && tcpdump --version
  id
  ```
- À noter : version Nmap, Python ≥ 3.11, présence de `ss`, `iptables`/`nft`, `tcpdump`, UID (root ou capabilities).
- Preuve : `$EVID/INV-03/`.
- Décision : si `nft` absent, utiliser les variantes `iptables` ; si `tcpdump` absent, capturer seulement stdout/XML.
- Ne pas utiliser `netlab doctor` comme unique contrôle : il vérifie aussi `enum4linux-ng`, qui n'est pas requis pour SCAN-01 et peut faire échouer le doctor sans rapport.

### INV-04 — Services TCP réellement en écoute sur la cible

- Priorité : haute.
- Prérequis : accès console/SSH à la cible ; root/sudo si possible.
- Commandes (cible) :
  ```bash
  ss -lntup
  # si ss absent :
  netstat -lntup 2>/dev/null || netstat -an
  ```
- À noter : ports TCP/UDP, processus, adresse d'écoute. **Ne pas supposer** que 22/80/445/161 existent ; les tests doivent choisir des ports réellement présents ou des ports hauts libres.
- Preuve : `$EVID/INV-04/`.
- Décision : choisir les ports des scénarios A/C/D (ex. SSH 22 si présent, sinon un port haut avec service contrôlé).

### INV-05 — Privilèges et capacités pour les scans privilégiés

- Priorité : haute.
- Commandes (Kali) :
  ```bash
  id
  getcap "$(command -v nmap)" 2>/dev/null || true
  sudo -n true 2>/dev/null && echo "sudo sans mot de passe: oui" || echo "sudo interactif ou absent"
  ```
- À noter : `-sS`, `-sU`, `-O` exigent généralement root/capabilities sur Linux. Un scan non privilégié peut échouer ou changer de technique ; le documenter.
- Preuve : `$EVID/INV-05/`.
- Décision : si seul l'utilisateur non-root est disponible, marquer les scénarios `-sS`/`-sU`/`-O` comme « à refaire en root » ; ne pas contourner les protections.

### INV-06 — Pare-feu et possibilité de règles temporaires

- Priorité : haute.
- Commandes (Kali et cible) :
  ```bash
  sudo nft list ruleset 2>/dev/null | sed -n '1,80p'
  sudo iptables -S 2>/dev/null | sed -n '1,80p'
  ```
- À noter : backend actif (`nft`/`iptables`), règles existantes, politique par défaut. **Ne rien modifier ici.**
- Preuve : `$EVID/INV-06/`.
- Décision : choisir `nft` si disponible ; sinon `iptables`. Prévoir un snapshot avant le premier scénario qui ajoute une règle.

### INV-07 — Réseau VirtualBox et absence de Bridged

- Priorité : bloquante.
- Commandes (hôte Ubuntu) :
  ```bash
  VBoxManage list bridgedifs | sed -n '1,40p'
  VBoxManage showvminfo "<VM>" --machinereadable | grep -E 'nic[0-9]+|hostonly|internal'
  VBoxManage list hostonlyifs
  ```
- À noter : chaque VM doit avoir un adaptateur Host-only ou Internal, **pas** Bridged. Vérifier aussi que l'hôte n'a pas d'IP publique sur l'interface VirtualBox.
- Preuve : `$EVID/INV-07/`.
- Décision : si une VM est en Bridged, l'arrêter et corriger **avant** tout scan ; ne pas scanner tant que ce n'est pas corrigé.

### INV-08 — État initial des services et snapshots

- Priorité : haute.
- Commandes (hôte) :
  ```bash
  VBoxManage snapshot "<VM>" list
  ```
- Préparation : snapshot `scan01-baseline` pour Kali et pour chaque cible utilisée.
- Preuve : `$EVID/INV-08/`.
- Décision : les blocs qui modifient un service ou un pare-feu partiront de `scan01-baseline` et restaureront ensuite.

---

## 2. Socle commun des tests

### 2.1 Répertoires d'évidence

Créer `$EVID` (voir §0.3). Pour chaque scénario :

```bash
D="$EVID/A01"; mkdir -p "$D"
```

Fichiers standard :

| Fichier | Contenu |
|---|---|
| `command.txt` | commande exacte (sans secret) |
| `date.txt` | date/heure ISO |
| `stdout.txt` / `stderr.txt` | sorties complètes |
| `exit_code.txt` | code retour |
| `nmap-version.txt` | `nmap --version` |
| `target.txt` | IP, nom, OS de la cible |
| `nmap-command.txt` | commande Nmap réellement exécutée (si connue) |
| `nmap.xml` | XML brut Nmap |
| `scan_outcomes.txt` | `db_dump.py` |
| `findings-before.txt` / `findings-after.txt` | Findings |
| `session.txt` | session et statut |
| `verify.txt` | sortie VERIFY |
| `notes.md` | observation, PASS/FAIL/INCONCLUSIVE |
| `*.pcap` | tcpdump si activé |

Fonction d'enveloppe (bash) :

```bash
cap() {
  local id="$1"; shift
  local d="$EVID/$id"; mkdir -p "$d"
  printf '%s\n' "$*" > "$d/command.txt"
  date -Is > "$d/date.txt"
  "$@" > "$d/stdout.txt" 2> "$d/stderr.txt"
  echo $? > "$d/exit_code.txt"
}
```

Pour les commandes interactives ou les pipes, utiliser `bash -c` et `printf` (jamais de secret dans la ligne de commande).

### 2.2 Harnais d'observation (scripts à copier dans `$LAB/scripts`)

> Ces scripts appellent **les fonctions actuelles du dépôt** (`detect.tcp_scan.tcp_scan`, `detect.udp_scan.udp_scan`). Ce ne sont pas de nouvelles options CLI publiques. Ils servent à limiter les ports et à imprimer les objets réels.

`$LAB/scripts/lab_scan.py` :

```python
#!/usr/bin/env python3
"""Appel direct contrôlé aux scanners actuels. Limiter les ports."""
import argparse, dataclasses, json, sys
from detect.tcp_scan import tcp_scan, TcpScanFailed
from detect.udp_scan import udp_scan, UdpScanFailed
from core import database as db

def dump(f):
    d = dataclasses.asdict(f)
    d.update(severity=f.severity.value, category=f.category.value,
             exposure=f.exposure.value, status=f.status.value,
             confidence=float(f.confidence))
    return d

p = argparse.ArgumentParser()
p.add_argument("--proto", choices=["tcp", "udp"], required=True)
p.add_argument("--target", required=True)
p.add_argument("--ports", required=True)
p.add_argument("--profile", default="normal")
p.add_argument("--session", default=None)
p.add_argument("--save", action="store_true")
p.add_argument("--out", default=None)
a = p.parse_args()
session = a.session or f"scan01-{a.proto}-{a.target.replace('.', '-')}"
if a.save:
    db.init_db(session)
    db.save_session(session, target=a.target, profile=a.profile,
                    status="completed")
try:
    if a.proto == "tcp":
        fs = tcp_scan(a.target, session, profile=a.profile,
                      ports=a.ports, auto_confirm=True)
        payload = {"findings": [dump(f) for f in fs],
                   "states": getattr(fs, "states", None)}
    else:
        fs = udp_scan(a.target, session, profile=a.profile,
                      ports=a.ports, auto_confirm=True)
        payload = {"findings": [dump(f) for f in fs]}
except (TcpScanFailed, UdpScanFailed) as exc:
    payload = {"error": type(exc).__name__, "detail": str(exc)}
    print(json.dumps(payload, indent=2, default=str))
    sys.exit(2)
print(json.dumps(payload, indent=2, default=str))
if a.save and fs:
    db.save_findings(list(fs))
    print("SAVED_IDS=" + ",".join(f.id for f in fs))
print("SESSION=" + session)
if a.out:
    with open(a.out, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, default=str)
```

`$LAB/scripts/db_dump.py` :

```python
#!/usr/bin/env python3
import argparse, dataclasses, json
from core import database as db

p = argparse.ArgumentParser()
p.add_argument("--session", required=True)
a = p.parse_args()
def fdump(f):
    d = dataclasses.asdict(f)
    d.update(severity=f.severity.value, category=f.category.value,
             exposure=f.exposure.value, status=f.status.value,
             confidence=float(f.confidence))
    return d
print(json.dumps({
    "session": db.get_session(a.session),
    "findings": [fdump(f) for f in db.get_findings(a.session)],
    "scan_outcomes": db.get_scan_outcomes(a.session),
}, indent=2, default=str))
```

`$LAB/scripts/parse_fixture.py` :

```python
#!/usr/bin/env python3
"""Observe le parser actuel sur un XML fourni. Aucun réseau."""
import argparse, dataclasses, json
from detect.tcp_scan import _check_tcp_xml, _parse_tcp_xml_with_states, TcpScanFailed
from detect.udp_scan import _parse_udp_xml

p = argparse.ArgumentParser()
p.add_argument("--proto", choices=["tcp", "udp"], required=True)
p.add_argument("--xml", required=True)
p.add_argument("--target", required=True)
a = p.parse_args()
xml = open(a.xml, encoding="utf-8").read()
if a.proto == "tcp":
    try:
        _check_tcp_xml(xml, a.target)
        findings, states = _parse_tcp_xml_with_states(xml, a.target, "scan01-fixture")
        print(json.dumps({"validation": "PASS", "states": states,
                          "findings": [dataclasses.asdict(f) for f in findings]},
                         indent=2, default=str))
    except TcpScanFailed as exc:
        print(json.dumps({"validation": "FAIL", "detail": str(exc)}, indent=2))
else:
    findings = _parse_udp_xml(xml, a.target, "scan01-fixture")
    print(json.dumps({"parser": "NO_SEMANTIC_VALIDATION",
                      "findings": [dataclasses.asdict(f) for f in findings]},
                     indent=2, default=str))
```

`$LAB/scripts/make_fixtures.py` : voir §9.1 (générateur de fixtures).

`$LAB/scripts/lab_service.py` : serveurs contrôlés (UDP echo, TCP bannière SSH/HTTP/silencieux) ; voir §9.2.

`$LAB/scripts/timeout_sim.py` : simulation instantanée des timeouts ; voir §9.3.

`$LAB/scripts/misconfig_collision.py` : collision TCP/UDP ; voir §9.4.

### 2.3 Règle « comportement actuel / observation / cible »

Pour chaque scénario, remplir `notes.md` avec trois sections :

```
ACTUEL (code)   : ...
OBSERVÉ (labo)  : ...
CIBLE (à décider): ...
VERDICT         : PASS | FAIL | INCONCLUSIVE
```

Un scénario n'est **PASS** que si l'observation correspond au critère d'acceptation du scénario. Un comportement cible non encore implémenté ne doit pas être marqué PASS ; il est **FAIL/INCONCLUSIVE** avec la mention « attendu après chantier ».

---

## 3. Groupe A — UDP (priorité critique)

### A01 — Service UDP répondant

- Priorité : P0.
- Objectif : établir le cas de référence `OPEN`.
- Prérequis : cible + Kali sur réseau isolé ; port haut libre (ex. 53530) ; Python3 sur la machine qui héberge le serveur.
- Préparation : lancer `lab_service.py --mode udp-echo --port 53530` sur la cible (ou sur Kali si la cible n'a pas Python3). Noter le PID.
- Commandes :
  ```bash
  lab_assert_ip "$TARGET_IP"
  nmap -sU -p 53530 --reason -oX "$EVID/A01/nmap.xml" "$TARGET_IP"
  "$PY" "$LAB/scripts/lab_scan.py" --proto udp --target "$TARGET_IP" --ports 53530 --out "$EVID/A01/result.json"
  ```
- Actuel (code) : `udp_scan` retourne un Finding si `state="open"` ; pipeline `completed` avec `open_ports=1`. Le Finding ne porte pas d'état de port séparé (D2).
- À observer : état Nmap, `reason`, Finding, `target_service`/`service_version`, `method`/`conf` dans le XML.
- Cible : `OPEN` explicite, Finding, service/version correctement qualifiés ; pas de confusion avec une simple entrée de table.
- Critère d'acceptation : Nmap `open` + Finding unique sur le port + preuve XML.
- Preuves : `nmap.xml`, `result.json`, `db_dump.py` si session sauvegardée, `tcpdump` si activé.
- Nettoyage : arrêter le serveur (`kill "$PID"`), supprimer le PID file.

### A02 — UDP sans écoute, ICMP port unreachable → CLOSED

- Priorité : P0.
- Prérequis : aucun service sur un port haut (ex. 53531) ; ICMP autorisé (pas de DROP) ; snapshot si une règle a été ajoutée.
- Préparation : vérifier `ss -lunp` ; aucun listener.
- Commandes :
  ```bash
  lab_assert_ip "$TARGET_IP"
  nmap -sU -p 53531 --reason -oX "$EVID/A02/nmap.xml" "$TARGET_IP"
  "$PY" "$LAB/scripts/lab_scan.py" --proto udp --target "$TARGET_IP" --ports 53531 --out "$EVID/A02/result.json"
  ```
- Actuel (code) : `udp_scan` retourne `[]` ; pipeline `completed`, `open_ports=0`. L'état `closed` n'est pas conservé (D2). Le résultat est « zéro Finding », pas « port fermé ».
- À observer : `state="closed"`, `reason="port-unreach"` (ou équivalent), absence de Finding.
- Cible : `CLOSED` explicite ; aucun Finding ; le scan peut être `COMPLETE` avec zéro port ouvert.
- Critère d'acceptation : Nmap `closed` + absence de Finding + preuve de l'état conservé (ou constat que l'état n'est pas conservé aujourd'hui).
- Preuves : XML, result.json, `notes.md`.
- Nettoyage : aucun (pas de règle).

### A03 — UDP silencieux (DROP) → OPEN|FILTERED

- Priorité : P0.
- Prérequis : cible + Kali ; backend pare-feu disponible ; snapshot `scan01-A03-avant`.
- Préparation (sur la cible) :
  ```bash
  # nft (préféré si disponible)
  sudo nft add table inet scan01
  sudo nft 'add chain inet scan01 input { type filter hook input priority -5 ; policy accept ; }'
  sudo nft add rule inet scan01 input ip saddr "$KALI_IP" udp dport 53531 drop
  # ou iptables
  sudo iptables -I INPUT 1 -s "$KALI_IP" -p udp --dport 53531 -j DROP
  ```
- Commande de contrôle Nmap (courte, retries limités pour le contrôle uniquement) :
  ```bash
  nmap -sU -p 53531 --reason --max-retries 1 -oX "$EVID/A03/nmap.xml" "$TARGET_IP"
  ```
- Commande SentinelX actuelle : `lab_scan.py --proto udp --ports 53531` (une seule fois ; peut durer plusieurs minutes ; encadrer avec `timeout 180s` si nécessaire).
- Actuel (code) : Nmap `open|filtered` → `_parse_udp_xml` filtre `state != "open"` → `[]` → pipeline `completed/0`. **C'est le faux « aucun port ouvert »** (D1/D2).
- À observer : `state="open|filtered"`, `reason="no-response"`, `[]` côté SentinelX, `completed/0`.
- Cible : `OPEN|FILTERED` explicite ; **aucune** conclusion d'absence ; statut `COMPLETE` avec ports non concluants.
- Critère d'acceptation : XML `open|filtered` + comportement actuel documenté ; après chantier, pas de « zéro » trompeur.
- Preuves : XML, result.json, `scan_outcomes` (si pipeline), tcpdump.
- Nettoyage :
  ```bash
  sudo nft delete table inet scan01
  # ou
  sudo iptables -D INPUT -s "$KALI_IP" -p udp --dport 53531 -j DROP
  ```
  Vérifier `nft list ruleset`/`iptables -S` et restaurer le snapshot si le backend est incertain.

### A04 — UDP filtré par un autre ICMP → FILTERED

- Priorité : P1.
- Prérequis : snapshot ; backend pare-feu.
- Préparation (cible) :
  ```bash
  sudo nft add table inet scan01
  sudo nft 'add chain inet scan01 input { type filter hook input priority -5 ; policy accept ; }'
  sudo nft add rule inet scan01 input ip saddr "$KALI_IP" udp dport 53531 reject with icmp type admin-prohibited
  # ou iptables :
  sudo iptables -I INPUT 1 -s "$KALI_IP" -p udp --dport 53531 -j REJECT --reject-with icmp-admin-prohibited
  ```
- Commandes :
  ```bash
  nmap -sU -p 53531 --reason -oX "$EVID/A04/nmap.xml" "$TARGET_IP"
  "$PY" "$LAB/scripts/lab_scan.py" --proto udp --target "$TARGET_IP" --ports 53531 --out "$EVID/A04/result.json"
  ```
- Actuel : `filtered` → `[]` → `completed/0` ; pas d'état filtré.
- À observer : `state="filtered"` et le type ICMP.
- Cible : `FILTERED` explicite, aucun Finding, pas d'absence.
- Critère : XML `filtered` + comportement documenté.
- Nettoyage : supprimer la règle exacte + table `scan01` ; restaurer snapshot.

### A05 — XML valide sans `runstats`

- Priorité : P0 (fixture, hors réseau).
- Préparation : `python "$LAB/scripts/make_fixtures.py"` puis fichier `$LAB/fixtures/udp_no_runstats.xml`.
- Commande :
  ```bash
  "$PY" "$LAB/scripts/parse_fixture.py" --proto udp --target 192.0.2.10 --xml "$LAB/fixtures/udp_no_runstats.xml"
  ```
- Actuel : `_parse_udp_xml` ne vérifie pas `runstats` ; retourne `[]` (ou les ports `open` présents).
- Cible : XML sans `runstats` → `INCOMPLETE/FAILED`, jamais `completed/0`.
- Critère : démonstration du `[]` actuel + XML conservé.
- Preuve : `result.json`, fixture.

### A06 — XML valide avec hôte `timedout`

- Priorité : P0.
- Préparation : fixture `udp_timedout.xml` ; optionnellement capturer un vrai XML avec `nmap -sU -p 53531 --host-timeout 1s` sur cible DROP.
- Commande : `parse_fixture.py --proto udp ...`
- Actuel : pas de contrôle de `timedout` ; `[]` si aucun port open.
- Cible : `TIMEOUT`/`FAILED`, pas `completed/0`.
- Preuve : fixture + XML réel si capturé ; noter la doc Nmap (hôte expiré = pas de table de ports).

### A07 — XML sans table `<ports>`

- Priorité : P1.
- Fixture : `udp_no_ports.xml`.
- Actuel : `_parse_udp_xml` `continue` si `ports_elem is None` → `[]`.
- Cible : `INCOMPLETE`, pas d'absence.
- Preuve : fixture + result.json.

### A08 — XML avec table partielle

- Priorité : P1.
- Fixture : `udp_partial.xml` (scaninfo `numservices=2`, un seul port enregistré).
- Actuel : aucun contrôle planifié/enregistré ; `[]` ou Finding si le port est open.
- Cible : `INCOMPLETE`, pas de conclusion.
- Preuve : fixture.

### A09 — Incohérence `scaninfo`/`numservices`/états

- Priorité : P1.
- Fixture : `udp_bad_scanjson.xml` (numservices=5, un port).
- Actuel : `scaninfo` ignoré ; `[]`/Finding.
- Cible : rejet `INCOMPLETE`.
- Preuve : fixture.

### A10 — UDP multi-hôtes

- Priorité : P1.
- Fixture : `udp_multi_host.xml` (deux `<host>`, un port open chacun).
- Commande : `parse_fixture.py --proto udp --target 192.0.2.10`.
- Actuel : `_parse_udp_xml` parcourt **tous** les hosts ; Findings pour les deux ; aucune vérification d'adresse/unicité (D11).
- Cible : un seul hôte cible ou attribution par hôte ; XML multi-hôtes refusé/incomplété selon contrat.
- Preuve : result.json + adresses des Findings.

---

## 4. Groupe B — VERIFY (priorité critique)

Préparation commune :

1. Créer une session d'observation :
   ```bash
   SESSION="scan01-verify-$(date +%H%M%S)"
   "$PY" "$LAB/scripts/lab_scan.py" --proto udp --target "$TARGET_IP" --ports 53530 --session "$SESSION" --save
   ```
   (adapter le port/proto au scénario ; `--save` crée la session et persiste le Finding).
2. Récupérer l'ID :
   ```bash
   "$PY" "$LAB/scripts/db_dump.py" --session "$SESSION" > "$EVID/B01/findings-before.json"
   FID="$(python -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["findings"][0]["id"])' "$EVID/B01/findings-before.json")"
   ```
3. Lancer VERIFY :
   ```bash
   printf 'y\n' | "$PY" "$REPO/cli.py" findings rescan --session "$SESSION" --finding "$FID" | tee "$EVID/B01/verify.txt"
   "$PY" "$LAB/scripts/db_dump.py" --session "$SESSION" > "$EVID/B01/findings-after.json"
   ```
4. Capturer aussi `findings show` avant/après.

### B01 — UDP toujours ouvert après contrôle

- Priorité : P0.
- Préparation : serveur UDP echo actif ; Finding initial capturé.
- Actuel : `_verify_control` UDP → `udp_scan` → Finding ; si `target_service` identique, `still_present` → Finding reste `OPEN` ; VERIFY `SUCCESS`.
- Cible : `OPEN` inchangé, VERIFY `SUCCESS`.
- Critère : Finding OPEN avant/après, même identité, même port.
- Preuve : before/after JSON, verify.txt.

### B02 — UDP silencieux (open|filtered) après contrôle

- Priorité : P0.
- Préparation : arrêter le serveur ; ajouter DROP sur le port (comme A03) ; Finding initial capturé.
- Actuel : `udp_scan` retourne `[]` (open|filtered) → `SUCCESS` → **Finding passe `VERIFIED`** (D6). C'est le faux « disparu ».
- Cible : `PARTIAL`, Finding reste `OPEN` ; aucune conclusion d'absence.
- Critère : statut VERIFY PARTIAL + Finding OPEN après.
- Preuve : before/after, verify.txt, XML Nmap du contrôle.

### B03 — UDP fermé avec ICMP port unreachable

- Priorité : P0.
- Préparation : arrêter le serveur ; pas de DROP ; vérifier `nmap -sU -p 53530` → `closed`.
- Actuel : `udp_scan` `[]` → `SUCCESS` → `VERIFIED`. Ici la conclusion est correcte, mais le code ne distingue pas closed vs open|filtered (D2/D6).
- Cible : `VERIFIED` uniquement si contrôle `COMPLETE` + `CLOSED` explicite.
- Critère : Nmap `closed` + Finding `VERIFIED` + preuve XML.
- Preuve : XML, before/after.

### B04 — Expiration du scan de contrôle UDP

- Priorité : P0 (simulation, pas d'attente 600 s).
- Commande : `timeout_sim.py --proto udp` (§9.3) ou patch de `detect.udp_scan.subprocess.run` avec `TimeoutExpired`.
- Actuel : `UdpScanFailed` → `_verify_control` `FAILED` → Finding reste `OPEN` ; VERIFY `FAILED` (si tous échouent).
- Cible : `TIMEOUT`/`FAILED` explicite, Finding `OPEN`, jamais `VERIFIED`.
- Critère : statut non-SUCCESS + Finding OPEN.
- Preuve : sortie du harnais, before/after.

### B05 — TCP devient filtré

- Priorité : P0.
- Préparation : Finding TCP initial (port 22 ou port contrôlé) ; ajouter DROP sur ce port depuis Kali ; snapshot.
- Actuel : `tcp_scan_port_state` retourne `filtered` → `_verify_control` `PARTIAL` → Finding `OPEN` ; VERIFY `PARTIAL`.
- Cible : identique (comportement correct).
- Critère : statut PARTIAL + Finding OPEN + XML `filtered`.
- Preuve : XML, verify.txt, before/after.
- Nettoyage : supprimer la règle exacte.

### B06 — TCP devient explicitement fermé

- Priorité : P0.
- Préparation : arrêter le service (ou choisir un port fermé) ; Finding initial sur un port qui était ouvert.
- Actuel : `tcp_scan_port_state` `closed` → `SUCCESS`, `findings=[]` → Finding `VERIFIED` ; VERIFY `SUCCESS`.
- Cible : `VERIFIED` autorisé si `COMPLETE` + `CLOSED` explicite.
- Critère : XML `closed` + Finding VERIFIED + aucun nouveau Finding.
- Preuve : before/after, verify.txt.

### B07 — Version du service modifiée

- Priorité : P0.
- Préparation : serveur TCP contrôlé `lab_service.py --mode ssh-old --port 2222` ; capturer un Finding initial ; puis arrêter et relancer `--mode ssh-new`.
- Commandes : capture initiale `lab_scan.py --proto tcp --ports 2222 --save` ; changement ; `findings rescan`.
- Actuel : le fingerprint inclut `target_service` ("ssh") et matche ; `_run_verify` conserve `original.severity`, `cve_refs`, `cvss_score`, `evidence`, `explanation`, mais **le `service_version` frais reste** (remplacement partiel). Les CVE anciennes ne sont pas recalculées (D13).
- Cible : identité stable ; version fraîche ; CVE/sévérité/explication réévaluées.
- Critère : montrer le décalage version/CVE avant/après ; décision Owner.
- Preuve : `findings show` avant/après (version, sévérité, CVE, evidence), XML des deux scans.

### B08 — Service devient impossible à identifier / nom changé

- Priorité : P0.
- Préparation : initial `--mode ssh-old` sur 2222 ; puis `--mode http` ou `--mode silent` sur le même port.
- Actuel : `target_service` change → fingerprint différent → ancien Finding `VERIFIED` + nouveau Finding `OPEN` (D13), même si le port est toujours ouvert.
- Cible : identité stable (port) ; mise à jour du service sans faux « disparu + nouveau ».
- Critère : comparer IDs, statuts, services avant/après.
- Preuve : before/after JSON, verify.txt.

### B09 — Nouvelle version ne correspondant plus aux anciennes CVE

- Priorité : P0 (Finding de démonstration).
- Préparation : créer un Finding initial synthétique avec `target_service="ssh"`, `service_version="OpenSSH 7.4"`, `severity=high`, `cve_refs=["CVE-2018-15473"]` (script `make_finding.py` à ajouter au socle, voir §9.5) ; puis `ssh-new` (8.9) sur le port.
- Actuel : si le fingerprint matche, l'ancien CVE/sévérité/evidence est recopié ; la version fraîche peut être 8.9. **L'ancienne CVE reste affichée** (D13).
- Cible : réévaluer la KB ; retirer/downgrader ou marquer historique la CVE qui ne s'applique plus.
- Critère : capture `findings show` avant/après (CVE, sévérité, version, confidence).
- Preuve : before/after, XML.

### B10 (optionnel) — SNMP misconfiguration UDP

- Priorité : P1.
- Préparation : Finding `misconfig_detection.snmp_exposed` ou service UDP 161 ; `_verify_control` utilise `udp_scan` port 161.
- Actuel : même défaut que B02/B03 (SUCCESS sur `[]`).
- Cible : règle stricte COMPLETE+CLOSED.
- Preuve : before/after.

---

## 5. Groupe C — TCP

### C01 — Port TCP ouvert

- Priorité : P0.
- Préparation : port réellement ouvert (22, 80, 445, ou serveur contrôlé 53533).
- Commande : `lab_scan.py --proto tcp --ports 22` (adapter).
- Actuel : `tcp_scan` valide le XML, retourne un Finding ; `TcpScanFindings.states` contient l'état du port explicite.
- Cible : `OPEN` explicite, Finding, service/version qualifiés.
- Critère : Nmap `open` + Finding + XML complet.
- Preuve : XML, result.json.

### C02 — Port TCP fermé

- Priorité : P0.
- Préparation : port haut sans listener (53534) ; pas de DROP.
- Commande : `lab_scan.py --proto tcp --ports 53534`.
- Actuel : `_check_tcp_xml` OK, `[]`, `states[53534]="closed"` ; pipeline `completed/0`.
- Cible : `CLOSED` explicite, aucun Finding.
- Critère : XML `closed` + `states` closed + aucun Finding.
- Preuve : XML, result.json (states).

### C03 — Port TCP filtré

- Priorité : P0.
- Préparation : règle DROP TCP sur 53534 depuis Kali ; snapshot.
- Commande : `lab_scan.py --proto tcp --ports 53534`.
- Actuel : `_check_tcp_xml` accepte un XML complet avec `filtered` ; `[]`, `states` filtered ; pipeline `completed/0`.
- Cible : `FILTERED` explicite, aucun Finding, pas d'absence.
- Critère : XML `filtered` + states filtered.
- Nettoyage : supprimer la règle exacte.

### C04 — Port TCP incertain (`open|filtered`)

- Priorité : P1 (fixture, car les profils actuels ne produisent pas cet état).
- Fixture : `tcp_uncertain.xml` (`state="open|filtered"`).
- Commande : `parse_fixture.py --proto tcp ...`.
- Actuel : `_check_tcp_xml` accepte le port ; parser ne produit pas de Finding ; `states` = "open|filtered" ; pipeline jette `states` (D5).
- Cible : `UNCERTAIN` explicite, pas d'absence.
- Preuve : fixture + result.json.

### C05 — XML sans `runstats`

- Priorité : P0.
- Fixture : `tcp_no_runstats.xml`.
- Actuel : `_check_tcp_xml` → `TcpScanFailed` ; `tcp_scan` échoue (bon comportement actuel).
- Cible : conserver ce refus.
- Preuve : result.json (validation FAIL).

### C06 — Hôte `timedout`

- Priorité : P0.
- Fixture : `tcp_timedout.xml` ; optionnel XML réel `nmap -sS -p 53534 --host-timeout 1s` sur cible filtrée.
- Actuel : `TcpScanFailed` (hôte `timedout` ou pas de table).
- Cible : `TIMEOUT`/`FAILED`, aucun Finding.
- Preuve : fixture/XML réel.

### C07 — Table partielle

- Priorité : P0.
- Fixture : `tcp_partial.xml` (planifié 2, enregistré 1).
- Actuel : `TcpScanFailed` (bon).
- Cible : conserver.
- Preuve : fixture.

### C08 — Ports non planifiés

- Priorité : P1.
- Fixture : `tcp_unplanned.xml` (planifié 1, port 2).
- Actuel : `_check_tcp_xml` compte 1 état ; parser inclut le port 2 ; `parse_sentinel_open_ports` refuserait, mais le pipeline non (D11/N10).
- Cible : refus/attribution stricte au port-set demandé.
- Preuve : fixture + result.json.

### C09 — `extraports`

- Priorité : P0.
- Préparation : scan réel d'une petite plage (ex. 53540-53545) avec un port ouvert (53540) ; Nmap groupe les fermés.
- Commande : `lab_scan.py --proto tcp --ports 53540-53545`.
- Actuel : `_check_tcp_xml` accepte ; `_parse_tcp_xml_with_states` ne lit que `<port>` ; `states` ne contient que 53540 ; le pipeline jette `states` (D5/N5).
- Cible : counts/states `extraports` conservés/affichés, sans inventer d'attribution.
- Critère : XML avec `<extraports>` + states partiels observés.
- Preuve : XML, result.json.

### C10 — `portid="x"`

- Priorité : P0 (fixture).
- Fixture : `tcp_bad_portid.xml`.
- Commande : `parse_fixture.py`.
- Actuel : `_check_tcp_xml` ne valide pas l'entier ; `_parse_tcp_xml_with_states` `int("x")` → `ValueError` non capturé ; en pipeline, exception générique → arrêt (D12).
- Cible : erreur typée de l'hôte, poursuite des autres hôtes.
- Preuve : traceback/result.json.

### C11 — Adresse XML différente de la cible

- Priorité : P0 (fixture).
- Fixture : `tcp_wrong_addr.xml` (adresse 192.0.2.99, cible 192.0.2.10).
- Actuel : `_check_tcp_xml` valide le premier hôte up ; parser utilise l'adresse XML ; Finding attribué à 192.0.2.99 (D11).
- Cible : refus/attribution à la cible demandée.
- Preuve : result.json.

### C12 — XML multi-hôtes

- Priorité : P0 (fixture).
- Fixture : `tcp_multi_host.xml`.
- Actuel : `_check_tcp_xml` ne valide que `up_hosts[0]` ; parser parcourt tous les hôtes ; Findings des deux (D11).
- Cible : un hôte cible ou attribution par hôte ; pas de mélange.
- Preuve : result.json.

---

## 6. Groupe D — Service / version detection

### D01 — Service connu avec version identifiable

- Priorité : P0.
- Préparation : SSH/HTTP existant (Metasploitable 2 : 22/80 ; Kali : 22) ; vérifier `ss -lntp`.
- Commande : `lab_scan.py --proto tcp --ports 22` (ou 80).
- Actuel : `method="probed"`, version renseignée, `confidence=CONFIRMED` ; `Evidence.raw` contient le `<port>` et `<service>`.
- Cible : nom + version `EXACT`/`PROBED` distincts de la certitude du port.
- Critère : XML `method="probed"`, `conf` capturé, Finding version non vide.
- Preuve : XML, result.json.

### D02 — Service connu sans version identifiable

- Priorité : P0.
- Préparation : service dont la bannière ne donne pas de version (ex. `lab_service.py --mode silent` ou service qui répond sans version).
- Actuel : `method="table"` ou nom seul → `confidence=POSSIBLE` ; `service_version` vide.
- Cible : `TABLE`/`NONE` explicites ; pas de version inventée ; port OPEN ne doit pas être confondu avec service confirmé.
- Preuve : XML, Finding.

### D03 — Bannière masquée / service inconnu

- Priorité : P1.
- Préparation : `lab_service.py --mode silent` sur un port haut ; Nmap peut classer `tcpwrapped`/unknown.
- Actuel : service vide ou `tcpwrapped` ; `confidence` POSSIBLE/CONFIRMED selon présence de `<service>` (D10).
- Cible : `UNKNOWN` explicite.
- Preuve : XML, Finding.

### D04 — Réponse de version lente

- Priorité : P1.
- Préparation : serveur qui retarde la bannière (`lab_service.py --mode slow --delay 5`) ; mesurer la durée.
- Actuel : `-sV` dans le profil ; pas de timeout par sonde ; budget global 300 s TCP ; une lenteur peut consommer le budget.
- Cible : budget différencié et résultat partiel qualifié.
- Critère : durée mesurée, XML, comportement observé.
- Preuve : `time`, XML, result.json.
- Ne pas dépasser 60 s de délai artificiel ; ne pas lancer plusieurs hôtes.

### D05 — Service qui change de version

- Priorité : P0.
- Préparation : deux VMs ou serveur contrôlé `ssh-old`/`ssh-new` (comme B07).
- Commande : deux captures `lab_scan.py --proto tcp --ports 2222`.
- Actuel : deux Findings distincts (ou même Finding si même service) ; versions différentes.
- Cible : distinction version/service, identité stable pour VERIFY.
- Preuve : deux XML/result.json.

### D06 — TCP et UDP sur le même numéro de port

- Priorité : P1.
- Préparation : port 53 (TCP et UDP) ou 161/TCP vs 161/UDP ; vérifier réellement.
- Commande : `lab_scan.py --proto tcp --ports 53` et `--proto udp --ports 53`.
- Actuel : Findings `module=tcp_scan` et `module=udp_scan` distincts ; mais `misconfig_detection` peut les confondre (voir G09).
- Cible : protocole explicite dans toutes les couches.
- Preuve : deux result.json + G09.

### D07 — Intérêt de `-sV` en UDP

- Priorité : P0 (mesure, pas activation).
- Préparation : port UDP silencieux (open|filtered) et port répondant.
- Commandes de contrôle (Nmap seul, pas SentinelX) :
  ```bash
  /usr/bin/time -f "elapsed=%e" nmap -sU -p 53531 --max-retries 1 -oX "$EVID/D07/without.xml" "$TARGET_IP"
  /usr/bin/time -f "elapsed=%e" nmap -sU -sV --version-intensity 3 -p 53531 --max-retries 1 -oX "$EVID/D07/with.xml" "$TARGET_IP"
  ```
- Actuel : les profils SentinelX UDP n'ont pas `-sV` ; `--version-intensity` est inerte ; la doc Nmap indique que `-sV` peut résoudre certains `open|filtered`.
- Cible : décider si `-sV` UDP est activé/opt-in, avec mesure de durée.
- Critère : durée et états comparés ; aucune activation décidée ici.
- Preuve : deux XML, `time`, notes.

---

## 7. Groupe E — OS detection

Rappel actuel : pas de commande CLI OS-only. `fingerprint()` fait `nmap -sn` puis `_run_nmap_os` (`-O --osscan-guess -oX -`, timeout 60 s) ; `_detect_os` renvoie PROBABLE (accuracy ≥85) ou POSSIBLE (<85), mais `_parse_host` force `confidence=CONFIRMED` (N1). `python cli.py scan` exécute cette passe avant TCP.

### E01 — Hôte avec ≥1 port TCP ouvert et ≥1 fermé

- Priorité : P0.
- Préparation : cible avec 22/80 ouverts et un port haut fermé (53534), sans DROP global.
- Commandes :
  ```bash
  nmap -O --osscan-guess -p 22,53534 -oX "$EVID/E01/nmap.xml" "$TARGET_IP"
  "$PY" - <<'PY'
  import os
  from recon.device_fingerprint import _detect_os
  xml = open(os.environ["EVID"] + "/E01/nmap.xml", encoding="utf-8").read()
  print(_detect_os(xml))
  PY
  ```
  (Le harnais `run_os.py` peut encapsuler cet appel ; voir §9.6.)
- Actuel : `_detect_os` PROBABLE/POSSIBLE ; `_parse_host` Finding CONFIRMED.
- Cible : OS `PROBABLE`/`POSSIBLE` distinct de la présence de l'hôte.
- Critère : accuracy, nom, confidence calculée vs Finding.
- Preuve : XML, sortie `_detect_os`, `findings show` si pipeline.

### E02 — Hôte entièrement filtré

- Priorité : P0.
- Préparation : DROP global depuis Kali (snapshot) ; ou cible sans réponse.
- Commande : `nmap -O --osscan-guess -oX "$EVID/E02/nmap.xml" "$TARGET_IP"` (peut échouer/timeout) ; `_run_nmap_os` direct avec timeout 60.
- Actuel : `_run_nmap_os` lève `DiscoveryFailed` (timeout/échec) ; `fingerprint` l'intercepte et conserve l'hôte sans OS.
- Cible : aucun OS inventé ; hôte signalé sans fingerprint.
- Preuve : XML/erreur, message.

### E03 — Hôte sans conditions favorables (pas de port fermé)

- Priorité : P1.
- Préparation : garder 22 ouvert ; DROP tous les autres TCP depuis Kali (règle ciblée) ; snapshot.
- Commande : `nmap -O --osscan-guess -oX ...`.
- Actuel : Nmap peut produire un near-match ou aucun match ; `_detect_os` POSSIBLE/CONFIRMED (absence).
- Cible : near-match explicite, pas de CONFIRMED.
- Preuve : XML, accuracy.

### E04 — Fingerprint OS incertain / near-match

- Priorité : P1.
- Préparation : `--osscan-guess` sur une cible Linux ancienne (Metasploitable 2/Kioptrix).
- Commande : `nmap -O --osscan-guess -oX ...` ; `_detect_os`.
- Actuel : accuracy <85 → POSSIBLE dans `_detect_os`, mais CONFIRMED dans le Finding (N1).
- Cible : POSSIBLE explicite, near-match avec pourcentage.
- Preuve : XML, `_detect_os`, Finding.

### E05 — Timeout de détection OS

- Priorité : P0 (simulation).
- Commande : `timeout_sim.py --proto os` ou patch de `recon.device_fingerprint.run_process` avec `TimeoutExpired` ; `_run_nmap_os` lève `DiscoveryFailed`, que `fingerprint` intercepte pour conserver l'hôte sans OS.
- Actuel : `fingerprint` conserve l'hôte sans OS, aucun `DiscoveryFailed` global (le `except DiscoveryFailed` est local).
- Cible : OS `TIMEOUT`/`UNKNOWN`, hôte conservé, TCP non effacé.
- Preuve : harnais, message.

### E06 — TCP réussi, OS en échec

- Priorité : P1 (peut être lourd).
- Préparation : cible avec 22 ouvert, tous les autres TCP DROP depuis Kali ; snapshot.
- Commande rapide (harnais) :
  ```bash
  "$PY" "$LAB/scripts/lab_scan.py" --proto tcp --target "$TARGET_IP" --ports 22,53534 --out "$EVID/E06/tcp.json"
  "$PY" "$LAB/scripts/run_os.py" --target "$TARGET_IP" --out "$EVID/E06/os.json"
  ```
- Commande pipeline complet (optionnelle, lourde) : `timeout 900s "$PY" "$REPO/cli.py" scan --target "$TARGET_IP" --profile normal --yes`.
- Actuel : TCP peut réussir ; OS peut échouer ; le pipeline ne transforme pas l'échec OS en échec global (pas de step OS dans `PipelineResult`).
- Cible : TCP conservé, OS signalé séparément.
- Critère : résultat TCP présent même si OS absent.
- Preuve : tcp.json, os.json, sortie pipeline si lancée.

### E07 — Réexécution OS indépendante

- Priorité : P1.
- Préparation : même cible ; pas de commande CLI OS-only aujourd'hui.
- Commande : `run_os.py` (appel direct `_run_nmap_os` ou `fingerprint`) ; ne pas inventer d'option CLI.
- Actuel : possible uniquement par harnais ; `fingerprint` refait ping + OS.
- Cible : opération OS indépendante éventuelle, sans effacer les Findings TCP.
- Preuve : os.json, état DB avant/après (si session).

---

## 8. Groupe F — Timeouts et interruptions

### F01 — Expiration du processus TCP

- Priorité : P0 (simulation).
- Commande : `timeout_sim.py --proto tcp`.
- Actuel : `TimeoutExpired` → `_run_nmap_tcp_strict` retourne `None` → `TcpScanFailed` ; aucun Finding.
- Cible : statut `TIMEOUT`, aucun Finding, preuve de la perte de sortie partielle.
- Preuve : sortie harnais, `notes.md`.

### F02 — Expiration du processus UDP

- Priorité : P0 (simulation).
- Commande : `timeout_sim.py --proto udp`.
- Actuel : `TimeoutExpired` → `UdpScanFailed`.
- Cible : `TIMEOUT`, pas de `completed/0`.
- Preuve : sortie harnais.

### F03 — `--host-timeout` Nmap

- Priorité : P0 (contrôle Nmap, pas app).
- Commandes :
  ```bash
  nmap -sU -p 53531 --host-timeout 1s --max-retries 1 -oX "$EVID/F03/udp.xml" "$TARGET_IP"
  nmap -sS -p 53534 --host-timeout 1s --max-retries 1 -oX "$EVID/F03/tcp.xml" "$TARGET_IP"
  ```
- Actuel : l'application n'ajoute pas `--host-timeout` ; ces commandes montrent le XML réel (hôte `timedout`, pas de table).
- Cible : distinguer host timeout et process timeout ; ne pas prétendre conserver des ports de l'hôte expiré.
- Preuve : deux XML, durée.

### F04 — Interruption Ctrl+C

- Priorité : P1 (manuel, snapshot).
- Préparation : cible DROP sur un port, scan d'un seul port via harnais ou CLI avec `timeout` ; ne pas lancer un scan long.
- Commandes :
  ```bash
  # exemple avec enveloppe SIGINT après 5 s ; adapter
  timeout -s INT 5s "$PY" "$LAB/scripts/lab_scan.py" --proto tcp --target "$TARGET_IP" --ports 53534,53535 --out "$EVID/F04/result.json" || true
  ```
- Actuel : `KeyboardInterrupt` remonte ; le pipeline enregistre l'hôte courant `cancelled` (si CLI) ; le processus enfant en cours n'est pas arrêté explicitement dans le chemin non-interruptible (`subprocess.run`).
- Cible : arrêt propre, résultats déjà acquis conservés, hôte courant `CANCELLED`, session `PARTIAL`.
- Preuve : logs, état session, capture processus (`ps`) si possible.

### F05 — Échec d'un hôte dans une opération multi-hôtes

- Priorité : P1.
- Préparation : deux IP du lab (ex. `.20` avec port ouvert, `.21` avec DROP global), découverte OK.
- Commande : pipeline complet sur `/30` ou deux adresses (lourd, optionnel) ; pour la version simulée instantanée, s'appuyer sur `tests/test_scan_outcomes.py` (H01), qui exerce le vrai `_run_pipeline` avec un faux Nmap.
- Actuel : boucle par hôte ; un échec TCP est enregistré `failed` et le suivant continue ; la session est `PARTIAL` ; les Findings déjà persistés restent.
- Cible : idem + statut global fidèle.
- Preuve : `scan_outcomes`, failed_hosts, Findings.

### F06 — Erreur de lancement de Nmap

- Priorité : P0 (faux exécutable).
- Préparation : `$LAB/fakebin/nmap` qui journalise et retourne 127/2.
- Commande : `PATH="$LAB/fakebin:$PATH" lab_scan.py ...` (direct) ; ne pas lancer le CLI complet sans fake `-sn`.
- Actuel : `TcpScanFailed`/`UdpScanFailed`.
- Cible : `FAILED`, pas de Finding.
- Preuve : argv log, sortie.

### F07 — Code retour non nul avec XML valide

- Priorité : P0 (faux).
- Préparation : fake `rc2` qui imprime un XML valide et sort 2.
- Commande : `PATH=... lab_scan.py ...`.
- Actuel : TCP strict rejette tout rc ≠0 ; UDP rejette rc ≠0 ; aucun Finding.
- Cible : conserver ce refus.
- Preuve : XML + code + sortie.

### F08 — XML incomplet à l'expiration

- Priorité : P1 (simulation).
- Préparation : `timeout_sim.py` simule `TimeoutExpired` ; il ne teste pas la conservation d'un `stdout` partiel (limite explicite du harnais). Pour un XML tronqué, utiliser un faux exécutable qui écrit un préfixe puis attend, sans prétendre que SentinelX le récupère.
- Actuel : la sortie partielle n'est pas lue/utilisée ; le scan est en échec (pas de réparation XML).
- Cible : ne pas réparer heuristiquement ; conserver la provenance, statut `TIMEOUT`/`PARTIAL` selon décision.
- Preuve : harnais, note sur la perte.

---

## 9. Groupe G — Validation et intégrité

### G01 — `portid="x"`

- Fixture `tcp_bad_portid.xml` ; `parse_fixture.py --proto tcp`.
- Actuel : `ValueError` non capturé (D12).
- Cible : erreur typée par hôte, poursuite des autres.
- Preuve : traceback/result.json.

### G02 — Port 0

- Fixture `tcp_port0.xml` (planifié 1, portid 0).
- Actuel : `_check_tcp_xml` passe le count ; parser crée un Finding port 0.
- Cible : refus 1..65535.
- Preuve : result.json.

### G03 — Port > 65535

- Fixture `tcp_port70000.xml`.
- Actuel : Finding port 70000 (pas de validation de plage) (D12).
- Cible : refus.
- Preuve : result.json.

### G04 — Adresse cible incorrecte

- Fixture `tcp_wrong_addr.xml` ; parser attribue à 192.0.2.99.
- Cible : refus/attribution.
- Preuve : result.json.

### G05 — IPv4 nominal

- Un scan réel `lab_scan.py --proto tcp --ports 22` suffit ; consigner IP/version.
- Cible : référence IPv4.
- Preuve : XML.

### G06 — IPv6 (si le périmètre le permet)

- Fixture `tcp_ipv6.xml` avec `addrtype="ipv6"` ; `parse_fixture.py` ou `_parse_active_hosts` (qui ignore IPv6).
- Actuel : `_parse_active_hosts` ne lit que `addrtype="ipv4"` ; XML IPv6 → aucune machine (D15).
- Cible : décider IPv6 V1 ou hors périmètre.
- Preuve : fixture + sortie découverte (fake).

### G07 — Hostname et CIDR

- Préparation : entrée `/etc/hosts` sur Kali (`scan01-target $TARGET_IP`) ; scan `--target scan01-target` et `--target "$TARGET_IP/32"` (direct `lab_scan` ne fait pas de découverte ; pour CIDR, utiliser le CLI ou fake `-sn`).
- Actuel : `tcp_scan` accepte hostname/CIDR comme chaîne ; la découverte `-sn` retourne les IP ; `_parse_active_hosts` ne garde que l'IPv4.
- Cible : formes supportées explicitement ; pas de surprise.
- Preuve : commande, XML, IP.

### G08 — `--target` commençant par `-`

- Priorité : P0 (faux exécutable, **aucun réseau**).
- Préparation : `$LAB/fakebin/nmap` journalise argv ; `FAKE_MODE=log`.
- Commandes :
  ```bash
  PATH="$LAB/fakebin:$PATH" FAKE_LOG="$EVID/G08/argv.log" \
    "$PY" "$REPO/cli.py" scan --target=-sV --yes || true
  PATH="$LAB/fakebin:$PATH" FAKE_LOG="$EVID/G08/argv2.log" \
    "$PY" "$REPO/cli.py" scan --target -sV --yes || true
  ```
- Actuel : `--target=-sV` transmet la chaîne `-sV` ; `--target -sV` peut être refusé par Click ou consommé comme valeur. Le code n'ajoute pas `--` avant la cible (N3).
- Cible : valider la cible / terminer les options ; comportement déterministe.
- Preuve : argv logs ; **ne jamais** lancer avec un vrai nmap pour ce test.

### G09 — Collision TCP/UDP dans les misconfigurations

- Priorité : P0 (hors réseau).
- Commande : `"$PY" "$LAB/scripts/misconfig_collision.py"`.
- Actuel : TCP 161 seul déclenche `snmp_exposed` (preuve « 161/udp ») ; TCP 80 seul déclenche `http_no_https` même si 80 est UDP ; index par port sans module (N2).
- Cible : règles par protocole.
- Preuve : modules/ports/evidence des Findings générés.

### G10 — Décodage UTF-8 / locale

- Priorité : P1 (faux exécutable).
- Préparation : fake qui imprime un XML UTF-8 avec `é` (mode `nonascii`) ou un octet invalide `0xFF` (mode `badbytes`).
- Commandes :
  ```bash
  LC_ALL=C FAKE_MODE=nonascii PATH="$LAB/fakebin:$PATH" "$PY" "$LAB/scripts/lab_scan.py" --proto tcp --target 192.0.2.10 --ports 22 || true
  LC_ALL=C.UTF-8 FAKE_MODE=nonascii PATH="$LAB/fakebin:$PATH" "$PY" "$LAB/scripts/lab_scan.py" --proto tcp --target 192.0.2.10 --ports 22 || true
  LC_ALL=C.UTF-8 FAKE_MODE=badbytes PATH="$LAB/fakebin:$PATH" "$PY" "$LAB/scripts/lab_scan.py" --proto tcp --target 192.0.2.10 --ports 22 || true
  ```
- Actuel : `text=True`/locale → `UnicodeDecodeError` possible selon locale ; TCP le traite comme échec ; UDP `except Exception` → `UdpScanFailed`.
- Cible : décodage explicite/robuste ; pas de corruption silencieuse.
- Preuve : sorties, locale, octets.

### G11 (optionnel) — Concurrence SQLite même session

- Priorité : P2.
- Préparation : deux processus qui écrivent `scan_outcomes`/Findings dans la même session ; ou deux `findings rescan`.
- Actuel : `sqlite3.connect()` sans `busy_timeout` explicite (défaut Python 5 s) ; `INSERT OR REPLACE` peut remplacer ; `journal_mode=WAL` réappliqué (N7).
- Cible : politique de concurrence décidée (interdire/sérialiser/supporter).
- Preuve : erreurs `database is locked`, lignes remplacées ; ne pas conclure sans repro.

---

## 10. Groupe H — Automatisé, faux exécutables et fixtures

### H01 — Tests existants (hors réseau)

- Priorité : P0.
- Commandes (dans le dépôt, sans scan) :
  ```bash
  "$PY" -m pytest -q tests/test_tcp_scan.py tests/test_udp_scan.py tests/test_scan_outcomes.py
  ```
- But : vérifier les contrats déjà testés (validation TCP, parsing, outcomes). Ces tests **simulent** Nmap ; ils ne valident pas le comportement réel (le rappelle l'en-tête de `tests/test_scan_outcomes.py`).
- Preuve : log pytest, code retour.
- Ne pas modifier les tests.

### H02 — Générateur de fixtures

- Priorité : P0.
- Script `make_fixtures.py` (§9.1) ; produire les fichiers dans `$LAB/fixtures`.
- Vérifier : `ls`, `xmllint --noout` si disponible.
- Preuve : liste + SHA-256 des fixtures.

### H03 — Faux Nmap journalisant argv

- Priorité : P0.
- Script `fake_nmap.py` (§9.7) ; `chmod +x`.
- Vérifier : `FAKE_MODE=log fakebin/nmap -sV -p 22 192.0.2.10` → log.
- Preuve : log.

### H04 — Faux Nmap rc ≠ 0 / XML valide

- Priorité : P0.
- Modes `rc2`, `xml` ; exécuter `lab_scan.py` avec `PATH`.
- Attendu : TCP/UDP en échec, aucun Finding.
- Preuve : sorties.

### H05 — Simulation de timeout (sans attendre 300/600 s)

- Priorité : P0.
- Script `timeout_sim.py` (§9.3) ; instantané.
- Attendu : `TcpScanFailed`/`UdpScanFailed`, pas de Finding.
- Preuve : sorties.

### H06 — Collision TCP/UDP et OS confidence

- Priorité : P0.
- Script `misconfig_collision.py` et `run_os.py` sur fixtures OS (accuracy 90/60).
- Attendu : démonstration des écarts actuels (N1/N2).
- Preuve : sorties JSON.

---

## 11. Plan de séance réaliste

### Bloc 0 — Préparation (hors ligne, ~30 min)

- Lire §0, créer `$LAB`, `lab_env.sh`, scripts §9.
- Faire les snapshots `scan01-baseline` (Kali + cible choisie).
- Créer `$EVID`.
- Vérifier `git status` (ne pas modifier le dépôt).

### Bloc 1 — Découverte (Kali + une cible, ~20 min)

- INV-01 à INV-08.
- Renseigner `TARGET_IP`, `KALI_IP`, `LAB_PREFIX`.
- **Ne pas scanner** avant `lab_assert_ip`.

### Bloc 2 — UDP critique (Kali + cible, ~45–60 min)

- A01, A02 (serveur/port), A03/A04 (snapshot + règles), puis A05–A10 en local (fixtures).
- Un seul scan UDP réseau long (A03) ; encadrer avec `timeout 180s` et noter l'éventuelle coupure.
- Restaurer le snapshot et supprimer la table `scan01` après A03/A04.

### Bloc 3 — VERIFY (Kali + cible, ~45–60 min)

- B01–B06 avec ports contrôlés ; B07–B09 avec `lab_service.py` (SSH old/new, HTTP, silent).
- Capturer before/after pour chaque Finding.
- Aucune décision 1 vs 2 observations : consigner les résultats et laisser l'Owner trancher.

### Bloc 4 — TCP et version (Kali + cible, ~40 min)

- C01–C03, C09 réels (ports limités) ; C04–C08, C10–C12 fixtures.
- D01–D03 sur services réels ; D04 mesure lente ; D05 deux versions ; D06 TCP/UDP ; D07 mesure `-sV` UDP.
- Vérifier `states` et l'absence de `states` dans le pipeline.

### Bloc 5 — OS (Kali + cible, ~30–45 min)

- E01–E04 réels (snapshot pour E02/E03) ; E05 simulation ; E06 rapide via harnais ; E07 harnais.
- Éviter le pipeline complet si la cible est lente ; il est optionnel.

### Bloc 6 — Timeouts et intégrité (local, ~30–40 min)

- F01/F02/F06/F07/F08 simulations ; F03 Nmap `--host-timeout` réel court ; F04 Ctrl+C prudent ; F05 fake pipeline.
- G01–G11 local/fixtures ; G08 fake uniquement ; G10 locales ; G11 optionnel.

### Bloc 7 — Synthèse (local, ~20 min)

- Remplir le tableau de synthèse (§13).
- Classer PASS/FAIL/INCONCLUSIVE.
- Vérifier qu'aucune règle firewall ne subsiste (`nft list ruleset`, `iptables -S`).
- Restaurer les snapshots.

**Durée totale réaliste** : 4 à 6 heures, à répartir sur 2–3 sessions. Ne pas enchaîner les blocs 2 et 5 dans la même session si la RAM/CPU sature.

---

## 12. Convention d'évidence et résumé

- Dossier : `$HOME/scan01-evidence/YYYYMMDD-HHMMSS/`.
- Sous-dossier par scénario (`A01`, `B02`, …).
- `notes.md` obligatoire avec `ACTUEL`, `OBSERVÉ`, `CIBLE`, `VERDICT`.
- `nmap.xml` brut, `stdout/stderr`, code retour, date, version Nmap, IP/OS cible, commande.
- `db_dump.py` avant/après pour les scénarios avec session.
- `tcpdump -i <iface> -w "$D/capture.pcap" 'host <target>'` si utile ; arrêter avec Ctrl+C ; ne pas capturer le trafic hors cible.
- Ne jamais inclure de mot de passe, clé, cookie ou secret.

Tableau de synthèse à remplir :

| ID | Actuel conforme ? | Cible atteinte ? | Verdict | Preuve |
|---|---|---|---|---|
| A01 | oui/non | oui/non/partiel | PASS/FAIL/INCONCLUSIVE | chemin |
| … | … | … | … | … |

---

## 13. Comportement actuel vs cible — rappel condensé

| Sujet | Actuel (code) | Cible (à décider) |
|---|---|---|
| UDP incomplet | `[]` → `completed/0` | `INCOMPLETE/FAILED`, jamais absence |
| UDP `open\|filtered` | filtré, `[]` | état explicite, pas d'absence |
| UDP `closed` | `[]`, pas d'état | `CLOSED` explicite |
| UDP `-sV` | absent ; intensité inerte | décision après mesure |
| VERIFY UDP `[]` | `SUCCESS` → `VERIFIED` | `PARTIAL`, Finding OPEN |
| VERIFY version | CVE/severity/evidence figés | réévaluation CVE/explication |
| Identité VERIFY | inclut `target_service` | clé stable sans champs mutables |
| TCP partiel | refusé (bon) | conserver |
| TCP `extraports` | ignorés par `states` | counts/states conservés |
| TCP port invalide | `ValueError`/Finding invalide | refus typé par hôte |
| Multi-hôtes | premier host validé, tous parsés | un hôte/attribution stricte |
| Misconfig TCP/UDP | index par port seul | index par protocole+port |
| OS confidence | calculée puis CONFIRMED | séparer hôte/OS |
| Exit PARTIAL | 0 | décision Owner |
| Découverte vide | SUCCESS/exit 0 | message explicite, pas de preuve d'absence |
| Evidence | commande synthétique, `<port>` seul | argv + run/provenance |
| Target `-…` | non validé | validation/terminateur |
| Locale | dépendante | décodage robuste |

---

## 14. Incertitudes et variables à confirmer avant la séance

1. IP/interface réelles de Kali et de chaque cible ; réseau VirtualBox exact (Host-only/Internal).
2. Version Nmap installée et privilèges (`root`/capabilities).
3. Backend pare-feu (`nft`/`iptables`) et règles existantes.
4. Services réellement présents (SSH/HTTP/SMB/SNMP/DNS) sur chaque cible.
5. Présence de Python3 sur les cibles pour les serveurs contrôlés ; sinon utiliser Kali comme cible contrôlée.
6. Comportement Nmap réel sur les ports `open|filtered`, `--host-timeout`, `-O`, `-sV` UDP.
7. Durée réelle des scans UDP sur cible DROP (ne pas attendre 600 s ; utiliser simulation).
8. Capacité de la machine à faire tourner Kali + une cible sans swap.
9. Accès console/SSH aux cibles pour les règles de pare-feu et les changements de service.
10. Politique IPv6 (dans/hors périmètre V1).

---

## 15. Condition de fin

Ce plan est un **guide de préparation**. Aucun scan, test, modification de code, migration, commit ou push n'a été effectué. Le propriétaire exécutera les scénarios dans son laboratoire, conservera les preuves et décidera ensuite :

1. du contrat de fiabilité (statuts, raisons, états de port, service/version) ;
2. de la règle VERIFY (une ou plusieurs observations, disparition) ;
3. de l'activation éventuelle de `-sV` UDP ;
4. de la politique de timeouts/retries/deadline ;
5. de l'interface CLI et du découplage OS ;
6. du stockage/format de l'Evidence et de `scan_outcomes` ;
7. du découpage et de l'ordre des lots SCAN-01.

**Aucune implémentation ne commence avant l'analyse des preuves et l'approbation explicite du propriétaire.**

---

## Annexe 9.1 — `make_fixtures.py`

À copier dans `$LAB/scripts/make_fixtures.py`. Il écrit des XML **de test** dans `$LAB/fixtures`. Aucun réseau.

```python
#!/usr/bin/env python3
"""Génère les fixtures XML SCAN-01. Aucun réseau, aucun scan."""
import os
from pathlib import Path

OUT = Path(os.environ.get("LAB", str(Path.home() / "scan01-lab"))) / "fixtures"
OUT.mkdir(parents=True, exist_ok=True)

def write(name, text):
    (OUT / name).write_text(text, encoding="utf-8")
    print(name)

RUN_OK = '<runstats><finished time="0" exit="success"/><hosts up="1" down="0" total="1"/></runstats>'
RUN_NONE = ""

def tcp_runs(ip, scaninfo, body, runstats=RUN_OK, host_attrs=""):
    return (
        '<?xml version="1.0"?><nmaprun>'
        f'{scaninfo}'
        f'<host{host_attrs}><status state="up" reason="syn-ack"/>'
        f'<address addr="{ip}" addrtype="ipv4"/><ports>{body}</ports></host>'
        f'{runstats}</nmaprun>'
    )

def udp_runs(ip, scaninfo, body, runstats=RUN_OK, host_attrs=""):
    return (
        '<?xml version="1.0"?><nmaprun>'
        f'{scaninfo}'
        f'<host{host_attrs}><status state="up" reason="echo-reply"/>'
        f'<address addr="{ip}" addrtype="ipv4"/><ports>{body}</ports></host>'
        f'{runstats}</nmaprun>'
    )

IP = "192.0.2.10"
open_port = '<port protocol="tcp" portid="22"><state state="open" reason="syn-ack"/><service name="ssh" method="probed" conf="10"/></port>'
closed_port = '<port protocol="tcp" portid="53534"><state state="closed" reason="reset"/></port>'
scan1 = '<scaninfo type="syn" protocol="tcp" numservices="1" services="22"/>'
scan2 = '<scaninfo type="syn" protocol="tcp" numservices="2" services="22,53534"/>'

write("tcp_one_open.xml", tcp_runs(IP, scan1, open_port))
write("tcp_closed.xml", tcp_runs(IP, scan1, closed_port.replace("53534", "22")))
write("tcp_no_runstats.xml", tcp_runs(IP, scan1, open_port, RUN_NONE))
write("tcp_timedout.xml", tcp_runs(IP, scan1, "", host_attrs=' timedout="true"'))
write("tcp_no_ports.xml", '<?xml version="1.0"?><nmaprun><scaninfo type="syn" protocol="tcp" numservices="1" services="22"/><host timedout="false"><status state="up"/><address addr="%s" addrtype="ipv4"/></host>%s</nmaprun>' % (IP, RUN_OK))
write("tcp_partial.xml", tcp_runs(IP, scan2, open_port))
extra = ('<extraports state="closed" count="4">'
         '<extrareasons reason="resets" count="4" ports="53541-53544"/>'
         '</extraports>')
scan5 = '<scaninfo type="syn" protocol="tcp" numservices="5" services="53540-53544"/>'
write("tcp_extraports.xml", tcp_runs(IP, scan5,
      '<port protocol="tcp" portid="53540"><state state="open" reason="syn-ack"/></port>' + extra))
write("tcp_unplanned.xml", tcp_runs(IP, scan1,
      '<port protocol="tcp" portid="2"><state state="open" reason="syn-ack"/></port>'))
write("tcp_bad_portid.xml", tcp_runs(IP, scan1,
      '<port protocol="tcp" portid="x"><state state="open" reason="syn-ack"/></port>'))
write("tcp_port0.xml", tcp_runs(IP, scan1,
      '<port protocol="tcp" portid="0"><state state="open" reason="syn-ack"/></port>'))
write("tcp_port70000.xml", tcp_runs(IP, scan1,
      '<port protocol="tcp" portid="70000"><state state="open" reason="syn-ack"/></port>'))
write("tcp_wrong_addr.xml", tcp_runs("192.0.2.99", scan1, open_port))
write("tcp_uncertain.xml", tcp_runs(IP, scan1,
      '<port protocol="tcp" portid="22"><state state="open|filtered" reason="no-response"/></port>'))
write("tcp_multi_host.xml",
      '<?xml version="1.0"?><nmaprun><scaninfo type="syn" protocol="tcp" numservices="1" services="22"/>'
      f'<host><status state="up"/><address addr="{IP}" addrtype="ipv4"/><ports>{open_port}</ports></host>'
      '<host><status state="up"/><address addr="192.0.2.11" addrtype="ipv4"/><ports>'
      '<port protocol="tcp" portid="80"><state state="open" reason="syn-ack"/></port>'
      '</ports></host>' + RUN_OK + '</nmaprun>')
write("tcp_ipv6.xml",
      '<?xml version="1.0"?><nmaprun>'
      '<scaninfo type="syn" protocol="tcp" numservices="1" services="22"/>'
      '<host><status state="up"/>'
      '<address addr="2001:db8::10" addrtype="ipv6"/><ports>'
      '<port protocol="tcp" portid="22"><state state="open" reason="syn-ack"/></port>'
      '</ports></host>' + RUN_OK + '</nmaprun>')

u_open = '<port protocol="udp" portid="53530"><state state="open" reason="udp-response"/><service name="unknown" method="table" conf="3"/></port>'
u_of = '<port protocol="udp" portid="53531"><state state="open|filtered" reason="no-response"/><service name="unknown" method="table" conf="3"/></port>'
u_closed = '<port protocol="udp" portid="53531"><state state="closed" reason="port-unreach"/></port>'
uscan1 = '<scaninfo type="udp" protocol="udp" numservices="1" services="53530"/>'
write("udp_open.xml", udp_runs(IP, uscan1, u_open))
write("udp_closed.xml", udp_runs(IP, uscan1, u_closed))
write("udp_open_filtered.xml", udp_runs(IP, uscan1, u_of))
write("udp_no_runstats.xml", udp_runs(IP, uscan1, u_open, RUN_NONE))
write("udp_timedout.xml", udp_runs(IP, uscan1, "", host_attrs=' timedout="true"'))
write("udp_no_ports.xml", '<?xml version="1.0"?><nmaprun><scaninfo type="udp" protocol="udp" numservices="1" services="53530"/><host><status state="up"/><address addr="%s" addrtype="ipv4"/></host>%s</nmaprun>' % (IP, RUN_OK))
write("udp_partial.xml", udp_runs(IP, '<scaninfo type="udp" protocol="udp" numservices="2" services="53530,53531"/>', u_open))
write("udp_bad_scaninfo.xml", udp_runs(IP, '<scaninfo type="udp" protocol="udp" numservices="5" services="53530-53534"/>', u_open))
write("udp_multi_host.xml",
      '<?xml version="1.0"?><nmaprun><scaninfo type="udp" protocol="udp" numservices="1" services="53530"/>'
      f'<host><status state="up"/><address addr="{IP}" addrtype="ipv4"/><ports>{u_open}</ports></host>'
      '<host><status state="up"/><address addr="192.0.2.11" addrtype="ipv4"/><ports>'
      '<port protocol="udp" portid="53531"><state state="open" reason="udp-response"/></port>'
      '</ports></host>' + RUN_OK + '</nmaprun>')
```

Vérifier les fichiers : `for f in "$LAB"/fixtures/*.xml; do python -c 'import sys,xml.etree.ElementTree as ET; ET.parse(sys.argv[1])' "$f" || echo "BAD $f"; done`.

---

## Annexe 9.2 — `lab_service.py` (serveurs contrôlés)

```python
#!/usr/bin/env python3
"""Serveurs TCP/UDP de laboratoire. Aucun accès hors interface locale."""
import argparse, socket, threading, time

p = argparse.ArgumentParser()
p.add_argument("--mode", choices=["udp-echo", "ssh-old", "ssh-new", "http", "silent", "slow"], required=True)
p.add_argument("--port", type=int, required=True)
p.add_argument("--delay", type=float, default=5.0)
a = p.parse_args()

if a.mode == "udp-echo":
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", a.port))
    print(f"udp-echo on {a.port}", flush=True)
    while True:
        data, addr = s.recvfrom(4096)
        s.sendto(data, addr)

BANNERS = {
    "ssh-old": b"SSH-2.0-OpenSSH_7.4p1 Debian-10+deb9u7\r\n",
    "ssh-new": b"SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6\r\n",
}
srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", a.port))
srv.listen(16)
print(f"{a.mode} on {a.port}", flush=True)

def handle(conn):
    try:
        if a.mode in BANNERS:
            conn.sendall(BANNERS[a.mode])
            time.sleep(2)
        elif a.mode == "http":
            conn.settimeout(3)
            try:
                conn.recv(4096)
            except Exception:
                pass
            conn.sendall(b"HTTP/1.1 200 OK\r\nServer: Apache/2.4.57 (Ubuntu)\r\nContent-Length: 2\r\n\r\nOK")
        elif a.mode == "slow":
            time.sleep(a.delay)
            conn.sendall(b"SSH-2.0-OpenSSH_7.4p1 Debian\r\n")
        else:  # silent
            time.sleep(30)
    finally:
        conn.close()

while True:
    conn, _ = srv.accept()
    threading.Thread(target=handle, args=(conn,), daemon=True).start()
```

Lancer en arrière-plan, noter le PID, arrêter avec `kill`. Ne pas exposer hors du réseau Host-only.

---

## Annexe 9.3 — `timeout_sim.py` (timeouts instantanés)

```python
#!/usr/bin/env python3
"""Simule TimeoutExpired sans réseau ni attente. Aucun scan."""
import argparse, subprocess
from unittest.mock import patch
from detect.tcp_scan import tcp_scan, TcpScanFailed
from detect.udp_scan import udp_scan, UdpScanFailed
from recon.device_fingerprint import _run_nmap_os, DiscoveryFailed

p = argparse.ArgumentParser()
p.add_argument("--proto", choices=["tcp", "udp", "os"], required=True)
a = p.parse_args()

if a.proto == "tcp":
    with patch("detect.tcp_scan.run_process",
               side_effect=subprocess.TimeoutExpired("nmap", 300)):
        try:
            tcp_scan("192.0.2.10", "scan01-timeout", ports="22", auto_confirm=True)
        except TcpScanFailed as exc:
            print("TCP_TIMEOUT_OK:", exc)
        else:
            print("TCP_TIMEOUT_UNEXPECTED_SUCCESS")
elif a.proto == "udp":
    with patch("detect.udp_scan.subprocess.run",
               side_effect=subprocess.TimeoutExpired("nmap", 600)):
        try:
            udp_scan("192.0.2.10", "scan01-timeout", ports="53531", auto_confirm=True)
        except UdpScanFailed as exc:
            print("UDP_TIMEOUT_OK:", exc)
        else:
            print("UDP_TIMEOUT_UNEXPECTED_SUCCESS")
else:
    with patch("recon.device_fingerprint.run_process",
               side_effect=subprocess.TimeoutExpired("nmap", 60)):
        try:
            print("OS_RESULT:", _run_nmap_os("192.0.2.10"))
        except DiscoveryFailed as exc:
            print("OS_TIMEOUT_OK:", exc)
```

Aucune attente de 300/600 s.

---

## Annexe 9.4 — `misconfig_collision.py`

```python
#!/usr/bin/env python3
"""Démontre la collision TCP/UDP dans detect_misconfigs. Aucun réseau."""
from core.finding import Finding, Evidence, Category, Severity, Confidence, Exposure
from detect.misconfig_detection import detect_misconfigs

def f(port, module="tcp_scan", service="snmp"):
    return Finding(session_id="scan01-misconfig", module=module,
                   target_ip="192.0.2.10", target_port=port,
                   target_service=service, service_version="",
                   category=Category.SERVICE, severity=Severity.INFO,
                   confidence=Confidence.CONFIRMED, exposure=Exposure.INTERNAL,
                   evidence=Evidence(raw="fixture", command="fixture"))

for label, findings in [
    ("tcp161_only", [f(161)]),
    ("udp161_only", [f(161, "udp_scan")]),
    ("tcp80_udp443", [f(80, service="http"), f(443, "udp_scan")]),
]:
    out = detect_misconfigs(findings, "scan01-misconfig")
    print(label, [(x.module, x.target_port, x.evidence.raw.splitlines()[0]) for x in out])
```

---

## Annexe 9.5 — `make_finding.py` (Finding synthétique pour VERIFY)

```python
#!/usr/bin/env python3
"""Crée une session + un Finding de démonstration. Aucun réseau."""
import argparse
from core import database as db
from core.finding import Finding, Evidence, Category, Severity, Confidence, Exposure

p = argparse.ArgumentParser()
p.add_argument("--session", required=True)
p.add_argument("--target", required=True)
p.add_argument("--port", type=int, required=True)
p.add_argument("--module", default="tcp_scan")
p.add_argument("--service", default="ssh")
p.add_argument("--version", default="OpenSSH 7.4")
p.add_argument("--severity", default="high")
p.add_argument("--cve", action="append", default=[])
a = p.parse_args()
db.init_db(a.session)
db.save_session(a.session, target=a.target, profile="normal",
                status="completed")
f = Finding(session_id=a.session, module=a.module, target_ip=a.target,
            target_port=a.port, target_service=a.service,
            service_version=a.version, category=Category.SERVICE,
            severity=Severity(a.severity), confidence=Confidence.CONFIRMED,
            exposure=Exposure.INTERNAL,
            evidence=Evidence(raw="demonstration fixture",
                              command="demonstration fixture"),
            cve_refs=a.cve)
db.save_findings([f])
print("SAVED_ID=" + f.id)
```

---

## Annexe 9.6 — `run_os.py`

```python
#!/usr/bin/env python3
"""Appelle la passe OS actuelle. Aucune option CLI inventée."""
import argparse, json
from recon.device_fingerprint import _run_nmap_os, _detect_os, DiscoveryFailed

p = argparse.ArgumentParser()
p.add_argument("--target", required=True)
p.add_argument("--out", required=True)
a = p.parse_args()
error = None
try:
    xml = _run_nmap_os(a.target)
except DiscoveryFailed as exc:
    xml = None
    error = str(exc)
result = {"xml": xml, "error": error, "detect_os": None}
if xml:
    name, confidence = _detect_os(xml)
    result["detect_os"] = {"name": name, "confidence": confidence.name,
                           "value": float(confidence)}
open(a.out, "w", encoding="utf-8").write(json.dumps(result, indent=2))
print(json.dumps({"xml_present": bool(xml), "error": error,
                  "detect_os": result["detect_os"]}, indent=2))
```

---

## Annexe 9.7 — `fake_nmap.py`

```python
#!/usr/bin/env python3
"""Faux Nmap pour tests d'arguments/codes/encodage. Aucun réseau."""
import os, sys, time
log = os.environ.get("FAKE_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write("ARGV=" + repr(sys.argv[1:]) + "\n")
mode = os.environ.get("FAKE_MODE", "log")
xml = os.environ.get("FAKE_XML")
if mode == "rc2":
    sys.stderr.write("fake nmap: simulated failure\n")
    sys.exit(2)
if mode == "log":
    # Répond à la découverte -sn pour permettre au CLI d'aller plus loin.
    if "-sn" in sys.argv:
        ip = os.environ.get("FAKE_PING_IP", "192.0.2.10")
        sys.stdout.write(
            '<nmaprun><host><status state="up"/>'
            f'<address addr="{ip}" addrtype="ipv4"/></host>'
            '<runstats><finished exit="success"/></runstats></nmaprun>'
        )
    sys.exit(0)
if mode == "xml" and xml:
    sys.stdout.write(open(xml, encoding="utf-8").read())
    sys.exit(0)
if mode == "nonascii":
    payload = (
        '<nmaprun><host><address addr="192.0.2.10" addrtype="ipv4"/>'
        "<ports><port protocol='tcp' portid='22'><state state='open'/>"
        "<service name='ssh' product='caf\u00e9'/></port></ports></host>"
        '<runstats><finished exit="success"/></runstats></nmaprun>'
    ).encode("utf-8")
    sys.stdout.buffer.write(payload)
    sys.exit(0)
if mode == "badbytes":
    sys.stdout.buffer.write(
        b'<nmaprun><host><address addr="192.0.2.10" addrtype="ipv4"/>'
        b"<ports><port protocol='tcp' portid='22'><state state='open'/>"
        b"<service name='ssh' product='"
        b"\xff"
        b"'/></port></ports></host>"
        b'<runstats><finished exit="success"/></runstats></nmaprun>'
    )
    sys.exit(0)
if mode == "sleep":
    sys.stdout.write("<?xml version='1.0'?><nmaprun>")
    sys.stdout.flush()
    time.sleep(600)
sys.exit(0)
```

Installer :

```bash
mkdir -p "$LAB/fakebin"
cp "$LAB/scripts/fake_nmap.py" "$LAB/fakebin/nmap"
chmod +x "$LAB/fakebin/nmap"
```

**Ne jamais** mettre ce dossier `fakebin` dans le `PATH` d'un test réseau réel.

---

## Annexe 9.8 — `banner` / `faux service` : mode d'emploi

- Démarrer `lab_service.py` sur la cible ou Kali, dans le réseau Host-only.
- Vérifier avec `ss -lntup | grep <port>` et, depuis Kali, `nmap -sV -p <port>`.
- Pour B07/B09 : `ssh-old` → capturer → arrêter → `ssh-new` → rescan.
- Pour B08 : `ssh-old` → capturer → arrêter → `http` sur le même port → rescan.
- Arrêt : `kill <PID>` ; vérifier `ss` qu'il ne reste aucun listener.
- Ne pas laisser un serveur actif après la session ; restaurer le snapshot si un doute.

---

## Annexe 9.9 — Modèle `notes.md` par scénario

```markdown
# <ID> — <titre>

## Actuel (code)
...

## Observation (labo)
- Date :
- Cible / OS :
- Version Nmap :
- Commande :
- XML :
- Sortie :
- Code retour :

## Cible (attendue après chantier)
...

## Verdict
PASS | FAIL | INCONCLUSIVE — justification.

## Nettoyage
- Règle supprimée : oui/non
- Service arrêté : oui/non
- Snapshot restauré : oui/non
```

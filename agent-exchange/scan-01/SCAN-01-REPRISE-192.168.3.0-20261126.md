# SCAN-01 — Reprise sur le réseau physique 192.168.3.0/24

**Date de vérification :** 2026-11-26
**Dépôt :** `/home/anonymous/sentinelX`
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Périmètre :** vérification locale de l'environnement, test de connectivité de la passerelle, tests unitaires UDP hors réseau. Aucun scan de cible n'a été exécuté.

## 1. Préservation des preuves antérieures

Les rapports SCAN-01 précédents et la section K de `SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md` ont été relus et laissés intacts. Les tests loopback qui y sont rapportés ne sont pas considérés comme des tests terrain. Aucun résultat de `192.168.1.0/24` n'a été réutilisé comme observation du réseau actif.

Ce fichier est un rapport distinct pour le nouveau réseau. Les scénarios A01–A10 historiques et leurs verdicts antérieurs ne sont pas réécrits.

## 2. Vérification de l'environnement

Horodatage des vérifications : `2026-11-26T13:34:23+02:00`.

### 2.1 Hôte et exécution hors VM

| Vérification | Commande exacte | Résultat observé |
|---|---|---|
| Détection d'hyperviseur | `systemd-detect-virt` | stdout `none`, code retour 1. La valeur `none` indique qu'aucun environnement de virtualisation n'a été détecté. |
| Noyau / OS | `uname -a` | `Linux Guardian 7.0.0-42-generic #42~24.04.1-Ubuntu SMP PREEMPT_DYNAMIC Mon Oct 19 14:43:01 UTC 2 x86_64 x86_64 x86_64 GNU/Linux` |
| Nom d'hôte | `hostname` | `Guardian` |
| Init PID 1 | `ps -p 1 -o pid=,comm=,args=` | `1 systemd /sbin/init splash` |

**Interprétation limitée :** l'environnement shell observé est l'hôte Ubuntu, et non une VM. Aucun processus de scan SentinelX n'a été lancé pendant ces vérifications.

### 2.2 Interface, IPv4 et routes actuelles

#### Commande `ip -br addr`

```text
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s25          DOWN
wlo1             UP             192.168.3.103/24 fe80::dd9a:6cc2:99a:2cec/64
virbr0           DOWN           192.168.122.1/24
docker0          DOWN           172.17.0.1/16
vboxnet1         DOWN           192.168.57.1/24 fe80::800:27ff:fe00:1/64
enxba53acaa4320  DOWN
```

#### Commande `ip route`

```text
default via 192.168.3.1 dev wlo1 proto dhcp src 192.168.3.103 metric 600
172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1 linkdown
192.168.3.0/24 dev wlo1 proto kernel scope link src 192.168.3.103 metric 600
192.168.57.0/24 dev vboxnet1 proto kernel scope link src 192.168.57.1 linkdown
192.168.122.0/24 dev virbr0 proto kernel scope link src 192.168.122.1 linkdown
```

#### Commande `nmcli device status`

Extrait pertinent du stdout (le nom du profil Wi-Fi n'est pas nécessaire à la validation et n'est pas reproduit) :

```text
DEVICE           TYPE      STATE
wlo1             wifi      connecté
lo               loopback  connecté (en externe)
docker0          bridge    connecté (en externe)
virbr0           bridge    connecté (en externe)
p2p-dev-wlo1     wifi-p2p  déconnecté
enp0s25          ethernet  indisponible
enxba53acaa4320  ethernet  indisponible
vboxnet1         ethernet  non-géré
```

#### Commande `ip -4 route get 192.168.3.1`

```text
192.168.3.1 dev wlo1 src 192.168.3.103 uid 1000
    cache
```

**Faits observés :**
- Interface réellement connectée au nouveau CIDR : `wlo1` (Wi-Fi), état `UP` / `connecté`.
- IPv4 de l'hôte : `192.168.3.103/24`.
- Route directe : `192.168.3.0/24` via `wlo1`.
- Passerelle par défaut observée : `192.168.3.1` via `wlo1`.
- L'ancienne interface `enp0s25` est `DOWN` et n'a pas d'IPv4.
- Les interfaces de virtualisation visibles (`vboxnet1`, `virbr0`) sont `DOWN`.

### 2.3 Connectivité de la passerelle

| Champ | Valeur |
|---|---|
| Horodatage | `2026-11-26T13:34:23+02:00` |
| Commande exacte | `ping -n -c 1 -W 2 192.168.3.1` |
| Cible | Passerelle actuellement configurée `192.168.3.1` ; ce n'est pas une cible de scan SCAN-01. |
| Code retour | `0` |
| stdout | `1 packets transmitted, 1 received, 0% packet loss`; réponse ICMP reçue, `ttl=64`, `time=6.30 ms`. |
| stderr | Aucun stderr observé. |
| Observation / verdict | Passerelle joignable par un seul paquet ICMP : **PASS pour la connectivité de la passerelle uniquement**. Cela ne démontre ni l'accessibilité d'une cible physique particulière ni l'autorisation de la scanner. |

Aucune découverte d'hôtes, résolution ARP active ou commande Nmap n'a été lancée.

## 3. Test local, sans réseau

| Champ | Valeur |
|---|---|
| ID | `LOCAL-UDP-UNIT` |
| Objectif | Vérifier les tests unitaires existants du scanner UDP, indépendamment de toute cible réseau. |
| Préconditions | Dépôt courant, venv existant ; tests inspectés et appels à Nmap mockés dans les cas de test. |
| Horodatage | `2026-11-26T13:35:18+02:00` |
| Commande exacte | `env -u LD_LIBRARY_PATH venv/bin/python -m pytest -q tests/test_udp_scan.py` |
| Cible | Aucune cible réseau. Les adresses contenues dans les fixtures/mock tests ne sont pas contactées. |
| Code retour | `0` |
| stdout | `....................... [100%]` puis `23 passed in 0.41s`. |
| stderr | Aucun stderr observé. |
| Observation / attendu | 23 tests unitaires existants réussissent. Les tests vérifient notamment le traitement des états XML simulés et les erreurs subprocess mockées. |
| Verdict | **PASS — test local unitaire uniquement.** |
| Limites | Ce résultat ne valide aucun scénario terrain A01–A04 et ne constitue pas l'exécution exacte des scénarios XML A05–A10 du plan. Pas d'écriture SQLite ou de baseline observée ; aucun code SentinelX modifié. |

## 4. État de reprise du groupe A — UDP

Aucune adresse IP de cible physique précise, aucun service UDP contrôlé et aucun port de test ne sont fournis dans la mission. La simple autorisation générale pour des « cibles physiques autorisées » ne permet pas de choisir une machine à sonder ni de vérifier son autorisation par adresse. En conséquence, aucun test de cible n'est lancé à ce stade.

| Scénario | Objectif | État actuel | Verdict |
|---|---|---|---|
| A01 | UDP répondant (`open`) et Finding | Pas de cible physique précise ni de service/port confirmé. | **BLOCKED** |
| A02 | UDP sans écoute (`closed`) | Pas de cible précise ni de port confirmé sans listener. | **BLOCKED** |
| A03 | UDP silencieux (`open|filtered`) | Non exécuté. Le plan antérieur exige une règle firewall ciblée ; la mission actuelle interdit toute modification firewall. | **NOT RUN** |
| A04 | UDP filtré (`filtered`) | Non exécuté. Le plan antérieur exige une règle firewall ciblée ; la mission actuelle interdit toute modification firewall. | **NOT RUN** |
| A05 | XML UDP sans `runstats` | Fixture et commande de scénario du plan non exécutées. Le test unitaire général n'est pas cette preuve de scénario. | **NOT RUN** |
| A06 | XML UDP avec hôte `timedout` | Fixture et commande de scénario du plan non exécutées. | **NOT RUN** |
| A07 | XML UDP sans table `<ports>` | Fixture et commande de scénario du plan non exécutées. | **NOT RUN** |
| A08 | XML UDP partiel | Fixture et commande de scénario du plan non exécutées. | **NOT RUN** |
| A09 | `scaninfo` incohérent | Fixture et commande de scénario du plan non exécutées. | **NOT RUN** |
| A10 | XML UDP multi-hôtes | Fixture et commande de scénario du plan non exécutées. | **NOT RUN** |

Le groupe A n'est pas terminé. Aucun test de réseau du groupe suivant n'a été entrepris.

## 5. Limites respectées et état Git

- Aucun scan de cible physique ou découverte du réseau.
- Aucun usage de VM comme cible.
- Aucun changement de code, SQLite, baseline, firewall, configuration système, sudoers ou capability.
- Aucun changement de branche et aucune opération commit/push/merge/rebase/reset.
- Les modifications Git préexistantes et les artefacts non suivis sont conservés.

État Git relevé à `2026-11-26T13:35:10+02:00` :

```text
 M docs/IMPLEMENTATION-TRACKING.md
 M docs/MASTER-REFERENCE.md
?? agent-exchange/scan-01/AGENT-EXCHANGE.md
?? agent-exchange/scan-01/ANTIGRAVITY-REVIEW.md
?? agent-exchange/scan-01/CROSS-REVIEW.md
?? agent-exchange/scan-01/SCAN-01-HOST-INVENTORY-ADDENDUM.md
?? agent-exchange/scan-01/SCAN-01-HOST-READINESS.md
?? agent-exchange/scan-01/SCAN-01-LAB-INVENTORY_Mistral.md
?? agent-exchange/scan-01/SCAN-01-OWNER-VALIDATION-PLAN.md
?? agent-exchange/scan-01/SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md
```

Le présent rapport est un nouveau fichier et n'écrase aucun rapport antérieur.

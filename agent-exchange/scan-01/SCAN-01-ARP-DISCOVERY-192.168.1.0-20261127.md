# SCAN-01 — Découverte ARP contrôlée du LAN physique 192.168.1.0/24

**Date :** 2026-11-27
**Préflight :** `2026-11-27T09:46:57+02:00`
**Connectivité passerelle :** `2026-11-27T09:47:06+02:00`
**Découverte :** début `2026-11-27T09:47:10+02:00`, fin `2026-11-27T09:49:48+02:00`
**Dépôt :** `/home/anonymous/sentinelX`
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Autorisation :** le propriétaire a autorisé la découverte ARP sur le seul `192.168.1.0/24`.

## 1. Préflight

Les observations ci-dessous sont celles recueillies juste avant la découverte ; aucune ancienne adresse n'a été présumée.

### `ip -br addr`

```text
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s25          UP             192.168.1.126/24 2605:59c0:1bc8:1f08:5f28:ba72:5eb1:218/64 2605:59c0:1bc8:1f08:38df:e20:dff1:fca1/64 fdc0:8538:6f56:8:8810:84e6:bf39:2119/64 fdc0:8538:6f56:8:bb1c:d9bf:a061:492d/64 fe80::d878:d831:f0ef:5c38/64
wlo1             UP             10.42.0.1/24 fe80::6680:99ff:febf:bbbb/64
virbr0           DOWN           192.168.122.1/24
docker0          DOWN           172.17.0.1/16
```

### `ip route`

```text
default via 192.168.1.1 dev enp0s25 proto dhcp src 192.168.1.126 metric 100
10.42.0.0/24 dev wlo1 proto kernel scope link src 10.42.0.1 metric 600
172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1 linkdown
192.168.1.0/24 dev enp0s25 proto kernel scope link src 192.168.1.126 metric 100
192.168.122.0/24 dev virbr0 proto kernel scope link src 192.168.122.1 linkdown
```

### `nmcli device status`

```text
DEVICE        TYPE      STATE                  CONNECTION
wlo1          wifi      connecté               Hotspot
enp0s25       ethernet  connecté               Connexion filaire 1
lo            loopback  connecté (en externe)  lo
docker0       bridge    connecté (en externe)  docker0
virbr0        bridge    connecté (en externe)  virbr0
p2p-dev-wlo1  wifi-p2p  déconnecté             --
```

### Vérification d'exécution sur l'hôte

| Commande | Résultat |
|---|---|
| `systemd-detect-virt` | stdout `none`, code `1` ; aucun environnement virtualisé détecté. |
| `uname -a` | `Linux Guardian 7.0.0-42-generic #42~24.04.1-Ubuntu SMP PREEMPT_DYNAMIC Mon Oct 19 14:43:01 UTC 2 x86_64 x86_64 x86_64 GNU/Linux` |
| `hostname` | `Guardian` |

**Faits établis :** SentinelX est lancé depuis l'hôte Ubuntu, pas une VM. L'interface connectée au CIDR demandé est `enp0s25`, IPv4 `192.168.1.126/24`; la route vers `192.168.1.0/24` et la route par défaut utilisent `enp0s25`; la passerelle actuelle est `192.168.1.1`.

### Connectivité passerelle

| Champ | Résultat |
|---|---|
| Commande exacte | `ping -n -c 1 -W 2 192.168.1.1` |
| Heure | `2026-11-27T09:47:06+02:00` |
| Code retour | `0` |
| stdout | `1 packets transmitted, 1 received, 0% packet loss`; réponse ICMP reçue, `ttl=64`, `time=1.00 ms`. |
| stderr | Aucun stderr observé. |
| Verdict | **PASS** pour la joignabilité ICMP de la passerelle. |

## 2. Découverte ARP autorisée

| Champ | Résultat |
|---|---|
| Objectif | Découvrir les hôtes répondant par ARP dans le seul CIDR autorisé, sans scan de ports. |
| Commande effectivement lancée | `/usr/bin/time -f 'ELAPSED_SECONDS=%e' sudo -A env -u LD_LIBRARY_PATH /usr/bin/nmap -sn -PR -n --reason 192.168.1.0/24` |
| Options Nmap | `-sn` découverte d'hôtes sans scan de ports ; `-PR` découverte ARP ; `-n` sans résolution DNS ; `--reason` raisons des réponses. |
| Interface/route préflightées | `enp0s25`, `192.168.1.126/24`. |
| Heure début / fin | `2026-11-27T09:47:10+02:00` / `2026-11-27T09:49:48+02:00`. |
| Durée rapportée | Nmap : `142.70 seconds`; temps écoulé externe : `158.20` secondes. |
| Code retour de la commande | `0`. |
| Stderr / avertissements | La sortie du terminal contenait deux lignes `RTTVAR has grown to over 2.3 seconds, decreasing to 2.0`. La séparation stdout/stderr n'a pas été capturée par l'outil ; les canaux ne sont donc pas attribués séparément. |
| Limite de méthode | Résultats de découverte ARP au moment de la mesure seulement. Hôtes silencieux, hors ligne, isolés au niveau Wi-Fi ou ne répondant pas à ARP peuvent ne pas apparaître. |

### Sortie Nmap observée

```text
Starting Nmap 7.94SVN ( https://nmap.org ) at 2026-11-27 09:47 CAT
RTTVAR has grown to over 2.3 seconds, decreasing to 2.0
RTTVAR has grown to over 2.3 seconds, decreasing to 2.0
Nmap scan report for 192.168.1.1
Host is up, received arp-response (0.13s latency).
MAC Address: 74:24:9F:39:21:7A (Tibro)
Nmap scan report for 192.168.1.20
Host is up, received arp-response (1.5s latency).
MAC Address: A0:9F:7A:55:3D:A1 (D-Link Middle East Fzco)
Nmap scan report for 192.168.1.23
Host is up, received arp-response (0.00077s latency).
MAC Address: A0:48:1C:88:D8:5D (Hewlett Packard)
Nmap scan report for 192.168.1.35
Host is up, received arp-response (0.00057s latency).
MAC Address: 9C:8E:99:DE:0A:AD (Hewlett Packard)
Nmap scan report for 192.168.1.55
Host is up, received arp-response (0.0013s latency).
MAC Address: 2C:44:FD:2F:A4:27 (Hewlett Packard)
Nmap scan report for 192.168.1.60
Host is up, received arp-response (0.27s latency).
MAC Address: 00:E0:4C:36:2F:27 (Realtek Semiconductor)
Nmap scan report for 192.168.1.70
Host is up, received arp-response (0.55s latency).
MAC Address: D4:E8:53:D1:D0:EF (Hangzhou Hikvision Digital Technology)
Nmap scan report for 192.168.1.88
Host is up, received arp-response (0.26s latency).
MAC Address: 38:63:BB:E4:AD:1F (Hewlett Packard)
Nmap scan report for 192.168.1.106
Host is up, received arp-response (0.010s latency).
MAC Address: 64:51:06:55:ED:59 (Hewlett Packard)
Nmap scan report for 192.168.1.136
Host is up, received arp-response (0.16s latency).
MAC Address: 52:67:77:D8:CE:D7 (Unknown)
Nmap scan report for 192.168.1.169
Host is up, received arp-response (0.00064s latency).
MAC Address: 64:51:06:2F:64:7B (Hewlett Packard)
Nmap scan report for 192.168.1.197
Host is up, received arp-response (0.00044s latency).
MAC Address: 64:31:50:3C:37:DB (Hewlett Packard)
Nmap scan report for 192.168.1.207
Host is up, received arp-response (0.00056s latency).
MAC Address: EC:9A:0C:1B:57:0B (Unknown)
Nmap scan report for 192.168.1.213
Host is up, received arp-response (0.00055s latency).
MAC Address: EC:F4:BB:86:07:72 (Dell)
Nmap scan report for 192.168.1.215
Host is up, received arp-response (0.00033s latency).
MAC Address: EC:9A:0C:10:1B:EF (Unknown)
Nmap scan report for 192.168.1.219
Host is up, received arp-response (3.0s latency).
MAC Address: C2:3B:C9:D9:69:E3 (Unknown)
Nmap scan report for 192.168.1.222
Host is up, received arp-response (0.00058s latency).
MAC Address: 9C:8E:99:DE:4B:EA (Hewlett Packard)
Nmap scan report for 192.168.1.126
Host is up, received localhost-response.
Nmap done: 256 IP addresses (18 hosts up) scanned in 142.70 seconds
ELAPSED_SECONDS=158.20
nmap_command_exit=0
end=2026-11-27T09:49:48+02:00
```

## 3. Hôtes observés

Nmap rapporte 18 hôtes actifs : la passerelle, l'hôte de test et 16 autres réponses ARP. Les raisons ci-dessous sont celles affichées par Nmap. Le fabricant est l'étiquette dérivée de l'OUI MAC, pas une preuve de type, modèle, propriétaire, système d'exploitation ou service.

| Rôle relatif | IP | MAC | Fabricant rapporté | Raison |
|---|---|---|---|---|
| Passerelle | `192.168.1.1` | `74:24:9F:39:21:7A` | Tibro | `arp-response` |
| Autre hôte | `192.168.1.20` | `A0:9F:7A:55:3D:A1` | D-Link Middle East Fzco | `arp-response` |
| Autre hôte | `192.168.1.23` | `A0:48:1C:88:D8:5D` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.35` | `9C:8E:99:DE:0A:AD` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.55` | `2C:44:FD:2F:A4:27` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.60` | `00:E0:4C:36:2F:27` | Realtek Semiconductor | `arp-response` |
| Autre hôte | `192.168.1.70` | `D4:E8:53:D1:D0:EF` | Hangzhou Hikvision Digital Technology | `arp-response` |
| Autre hôte | `192.168.1.88` | `38:63:BB:E4:AD:1F` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.106` | `64:51:06:55:ED:59` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.136` | `52:67:77:D8:CE:D7` | Unknown | `arp-response` |
| Autre hôte | `192.168.1.169` | `64:51:06:2F:64:7B` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.197` | `64:31:50:3C:37:DB` | Hewlett Packard | `arp-response` |
| Autre hôte | `192.168.1.207` | `EC:9A:0C:1B:57:0B` | Unknown | `arp-response` |
| Autre hôte | `192.168.1.213` | `EC:F4:BB:86:07:72` | Dell | `arp-response` |
| Autre hôte | `192.168.1.215` | `EC:9A:0C:10:1B:EF` | Unknown | `arp-response` |
| Autre hôte | `192.168.1.219` | `C2:3B:C9:D9:69:E3` | Unknown | `arp-response` |
| Autre hôte | `192.168.1.222` | `9C:8E:99:DE:4B:EA` | Hewlett Packard | `arp-response` |
| Hôte de test | `192.168.1.126` | Non affichée dans le résultat Nmap | Non déterminé par cette sortie | `localhost-response` |

## 4. Candidats à faire confirmer par le propriétaire

La découverte établit seulement que les 16 adresses « autre hôte » ont répondu à ARP au moment du test. Elle ne démontre pas qu'elles sont des machines physiques, contrôlables, autorisées individuellement, ni qu'elles hébergent un service UDP. Aucune caractéristique applicative n'a été observée.

Pour revue du propriétaire, sans présumer du type d'appareil :

- `192.168.1.20` — réponse ARP, étiquette OUI D-Link.
- `192.168.1.23` — réponse ARP, étiquette OUI Hewlett Packard.
- `192.168.1.70` — réponse ARP, étiquette OUI Hangzhou Hikvision Digital Technology.
- `192.168.1.213` — réponse ARP, étiquette OUI Dell.
- `192.168.1.136` — réponse ARP, fabricant OUI non identifié.

Ces entrées sont des **candidats à reconnaître/valider**, pas des cibles sélectionnées. La diversité des étiquettes OUI n'implique pas une diversité des systèmes ou services. Aucun hôte n'est classé comme ayant un service UDP répondant ou un port sans écoute. La sélection des scénarios exige que le propriétaire identifie une machine dont il contrôle l'usage et confirme un port/service de test précis.

## 5. État de la campagne et limites respectées

- Découverte ARP de `192.168.1.0/24` : **exécutée**, commande terminée avec code `0`, 18 hôtes signalés.
- Scan de ports/services : **aucun**.
- Scénarios A01–A04 : **non exécutés** ; en attente de reconnaissance/choix d'une cible et de préconditions UDP contrôlées. A03/A04 restent exclus s'ils nécessitent une modification firewall.
- A05–A10 : inchangés et non rejoués ; voir le rapport de réévaluation A05.
- Aucun scan de vulnérabilités, script NSE intrusif, changement firewall/configuration, écriture SQLite, modification de code ou exécution complète de SentinelX avec sudo.
- Aucun changement de branche ni commit.

État Git relevé avant création de ce rapport : les modifications préexistantes de `docs/MASTER-REFERENCE.md` et `docs/IMPLEMENTATION-TRACKING.md`, les rapports SCAN-01 non suivis, ainsi que les rapports TOOL-01 d'Arena sont conservés sans modification.

**Étape suivante :** attendre la validation du propriétaire sur l'identité des machines candidates et l'autorisation d'un scénario et d'un seul port UDP précis. Aucun scan ciblé ne sera lancé avant cette validation.

# SCAN-01 — Reprise sur le réseau physique 192.168.1.0/24

**Date :** 2026-11-27
**Vérifications réseau :** `2026-11-27T09:41:24+02:00`
**Connectivité passerelle :** `2026-11-27T09:41:32+02:00`
**Dépôt :** `/home/anonymous/sentinelX`
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Périmètre :** observation locale de l'environnement et ping ponctuel de la passerelle actuelle. Aucun scan de cible exécuté.

## 1. Séparation des environnements

Ce rapport consigne uniquement l'observation du réseau de référence réactivé `192.168.1.0/24` le 2026-11-27. Il ne modifie aucun résultat historique.

- Les observations antérieures du réseau `192.168.1.0/24` restent dans [SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md](./SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md) et les rapports Mistral correspondants ; elles ne sont pas substituées à l'état présent.
- L'observation indépendante du réseau `192.168.3.0/24` reste dans [SCAN-01-REPRISE-192.168.3.0-20261126.md](./SCAN-01-REPRISE-192.168.3.0-20261126.md).
- Les tests locaux A05–A10 et leurs statuts restent documentés dans [SCAN-01-A05-REASSESS-20261126.md](./SCAN-01-A05-REASSESS-20261126.md). Ils n'ont pas été relancés ici.

## 2. Vérification actuelle de l'hôte et du réseau

### 2.1 `ip -br addr`

```text
lo               UNKNOWN        127.0.0.1/8 ::1/128
enp0s25          UP             192.168.1.126/24 2605:59c0:1bc8:1f08:5f28:ba72:5eb1:218/64 2605:59c0:1bc8:1f08:38df:e20:dff1:fca1/64 fdc0:8538:6f56:8:8810:84e6:bf39:2119/64 fdc0:8538:6f56:8:bb1c:d9bf:a061:492d/64 fe80::d878:d831:f0ef:5c38/64
wlo1             UP             10.42.0.1/24 fe80::6680:99ff:febf:bbbb/64
virbr0           DOWN           192.168.122.1/24
docker0          DOWN           172.17.0.1/16
enxba53acaa4320  DOWN
```

### 2.2 `ip route`

```text
default via 192.168.1.1 dev enp0s25 proto dhcp src 192.168.1.126 metric 100
10.42.0.0/24 dev wlo1 proto kernel scope link src 10.42.0.1 metric 600
172.17.0.0/16 dev docker0 proto kernel scope link src 172.17.0.1 linkdown
192.168.1.0/24 dev enp0s25 proto kernel scope link src 192.168.1.126 metric 100
192.168.122.0/24 dev virbr0 proto kernel scope link src 192.168.122.1 linkdown
```

### 2.3 `nmcli device status`

```text
DEVICE           TYPE      STATE                  CONNECTION
wlo1             wifi      connecté               Hotspot
enp0s25          ethernet  connecté               Connexion filaire 1
lo               loopback  connecté (en externe)  lo
docker0          bridge    connecté (en externe)  docker0
virbr0           bridge    connecté (en externe)  virbr0
p2p-dev-wlo1     wifi-p2p  déconnecté             --
enxba53acaa4320  ethernet  indisponible           --
```

### 2.4 Faits observés

- Interface active vers le réseau demandé : `enp0s25` (Ethernet, connecté).
- Adresse IPv4 de l'hôte : `192.168.1.126/24`.
- Route vers `192.168.1.0/24` : interface `enp0s25`.
- Passerelle par défaut actuelle : `192.168.1.1`.
- `wlo1` est également actif, mais porte l'adresse `10.42.0.1/24` ; la route par défaut et la route du réseau demandé pointent explicitement vers `enp0s25`.

Ces adresses sont nouvellement observées le 2026-11-27 ; elles n'ont pas été reprises par présomption des rapports précédents.

## 3. Connectivité de la passerelle

| Champ | Valeur |
|---|---|
| Horodatage | `2026-11-27T09:41:32+02:00` |
| Commande exacte | `ping -n -c 1 -W 2 192.168.1.1` |
| Cible | Passerelle par défaut vérifiée dans `ip route` ; pas une cible de scan SCAN-01. |
| Code retour | `0` |
| stdout | `1 packets transmitted, 1 received, 0% packet loss`; réponse ICMP reçue, `ttl=64`, `time=0.997 ms`. |
| stderr | Aucun stderr observé. |
| Verdict | **PASS pour la joignabilité ICMP de la passerelle seulement.** Ne prouve ni la présence ni l'autorisation d'une cible de test. |

Aucune découverte d'hôtes ou de ports n'a été tentée.

## 4. Cibles et scénarios A01–A04

Une recherche dans les rapports SCAN-01 a trouvé les adresses `192.168.1.10` et `192.168.1.100` dans des exemples ou recommandations de commandes, explicitement présentées comme des valeurs à remplacer par une IP réelle. Aucun rapport ne les identifie comme machine physique présente et autorisée pour la campagne. L'adresse `192.168.1.126` est celle de l'hôte de test et n'est pas considérée comme cible.

Aucun service UDP contrôlé, port de test ou état d'écoute n'est actuellement prouvé pour une cible précise. Il n'est donc pas possible de choisir A01 ou A02 sans inventer des préconditions. A03 et A04 ne sont pas entrepris : le plan historique les prépare avec une modification firewall, interdite par la consigne actuelle.

| Scénario | Prérequis manquant / limite | Commande cible | Verdict |
|---|---|---|---|
| A01 — service UDP répondant | IP physique autorisée, service répondant et port précis à tester non établis. | Non lancée. | **BLOCKED** |
| A02 — UDP sans écoute / ICMP unreachable | IP physique autorisée et port dont l'absence de listener est confirmée non établis. | Non lancée. | **BLOCKED** |
| A03 — UDP silencieux / `open|filtered` | Le scénario du plan nécessite une règle firewall ciblée ou une condition équivalente à faire établir sur la cible ; toute modification firewall est exclue ici. | Non lancée. | **NOT RUN** |
| A04 — UDP filtré par ICMP | Le scénario du plan nécessite une règle firewall ciblée ; toute modification firewall est exclue ici. | Non lancée. | **NOT RUN** |

Les résultats A05–A10 ne sont ni modifiés ni rejoués dans ce rapport. L'état documenté reste A05 **PARTIAL** (test local du parseur inline, pas validation complète du pipeline) et A06–A10 **NOT RUN**, voir le rapport de réévaluation cité plus haut. Aucun groupe suivant n'a été commencé.

## 5. Modifications et état Git

- Aucun scan Nmap, scan SentinelX, scan global ou découverte du réseau.
- Aucun changement de code, d'architecture, fixture, SQLite, baseline, firewall ou configuration système.
- Aucun changement de branche et aucune opération commit/push/merge/rebase/reset.
- Les fichiers et modifications préexistants, y compris les ajouts d'Arena sous `agent-exchange/tool-01/`, sont préservés.

État Git relevé avant création de ce rapport :

```text
 M docs/IMPLEMENTATION-TRACKING.md
 M docs/MASTER-REFERENCE.md
?? agent-exchange/scan-01/AGENT-EXCHANGE.md
?? agent-exchange/scan-01/ANTIGRAVITY-REVIEW.md
?? agent-exchange/scan-01/CROSS-REVIEW.md
?? agent-exchange/scan-01/SCAN-01-A05-LOCAL-20261126.md
?? agent-exchange/scan-01/SCAN-01-A05-REASSESS-20261126.md
?? agent-exchange/scan-01/SCAN-01-HOST-INVENTORY-ADDENDUM.md
?? agent-exchange/scan-01/SCAN-01-HOST-READINESS.md
?? agent-exchange/scan-01/SCAN-01-LAB-INVENTORY_Mistral.md
?? agent-exchange/scan-01/SCAN-01-OWNER-VALIDATION-PLAN.md
?? agent-exchange/scan-01/SCAN-01-PRIVILEGE-FIREWALL-REVIEW.md
?? agent-exchange/scan-01/SCAN-01-REPRISE-192.168.3.0-20261126.md
?? agent-exchange/tool-01/TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md
?? agent-exchange/tool-01/TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md
```

Ce rapport est un nouveau fichier sous `agent-exchange/scan-01/`; aucun rapport antérieur n'est écrasé.

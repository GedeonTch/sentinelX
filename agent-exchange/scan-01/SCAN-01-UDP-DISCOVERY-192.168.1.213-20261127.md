# SCAN-01 — Découverte UDP ciblée sur 192.168.1.213

**Date :** 2026-11-27
**Environnement :** réseau physique de référence `192.168.1.0/24`
**Cible désignée par le propriétaire :** `192.168.1.213`
**Découverte :** début `2026-11-27T09:53:50+02:00`, fin `2026-11-27T09:54:22+02:00`
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`

## 1. Portée et préflight de la cible

Le propriétaire a choisi l'adresse `192.168.1.213`, découverte par ARP avec l'étiquette OUI `Dell`, et a autorisé une recherche de ports sur cette cible. L'étiquette du fabricant provient du préfixe MAC ; elle ne prouve pas le type, modèle, propriétaire, système ou services de la machine.

Vérifications immédiatement antérieures au scan, à `2026-11-27T09:53:46+02:00` :

- `enp0s25` actif avec `192.168.1.126/24`.
- Route de `192.168.1.0/24` et route par défaut via `enp0s25`, passerelle `192.168.1.1`.
- `ip -4 route get 192.168.1.213` : `192.168.1.213 dev enp0s25 src 192.168.1.126 uid 1000`.
- `ip neigh show 192.168.1.213 dev enp0s25` : entrée de voisinage présente.
- Préflight précédent : `systemd-detect-virt` = `none`; hôte `Guardian` sous Ubuntu.

L'hôte a été revalidé avant la commande ; aucune autre adresse de la plage n'a été scannée durant ce test.

## 2. Exécution

| Champ | Résultat |
|---|---|
| Objectif | Rechercher de manière limitée des ports UDP potentiellement intéressants pour A01/A02 sur un seul hôte validé par le propriétaire. |
| Commande effectivement exécutée | `/usr/bin/time -f 'ELAPSED_SECONDS=%e' sudo -A env -u LD_LIBRARY_PATH /usr/bin/nmap -sU --top-ports 10 -n --reason --max-retries 1 -T3 192.168.1.213` |
| Cible | `192.168.1.213` uniquement. |
| Options | `-sU`; `--top-ports 10`; `-n`; `--reason`; `--max-retries 1`; `-T3`. Pas de `-sV`, NSE, scan TCP, scan de vulnérabilités ou de plage d'hôtes. |
| Code retour | `0` (valeur imprimée par le wrapper après Nmap). |
| Durée rapportée | Nmap : `2.21 seconds`; durée externe incluant l'appel sudo : `31.40` secondes. |
| stderr/stdout | L'outil a rendu les canaux combinés ; la séparation exacte stdout/stderr n'a pas été capturée. Un avertissement Nmap est visible ci-dessous. |

### Sortie observée

```text
Starting Nmap 7.94SVN ( https://nmap.org ) at 2026-11-27 09:54 CAT
Warning: 192.168.1.213 giving up on port because retransmission cap hit (1).
Nmap scan report for 192.168.1.213
Host is up, received arp-response (0.00098s latency).

PORT     STATE         SERVICE      REASON
53/udp   open|filtered domain       no-response
67/udp   closed        dhcps        port-unreach ttl 64
123/udp  open|filtered ntp          no-response
135/udp  open|filtered msrpc        no-response
137/udp  open          netbios-ns   udp-response ttl 64
138/udp  open|filtered netbios-dgm  no-response
161/udp  closed        snmp         port-unreach ttl 64
445/udp  open|filtered microsoft-ds no-response
631/udp  open|filtered ipp          no-response
1434/udp open|filtered ms-sql-m     no-response
MAC Address: EC:F4:BB:86:07:72 (Dell)

Nmap done: 1 IP address (1 host up) scanned in 2.21 seconds
ELAPSED_SECONDS=31.40
nmap_command_exit=0
end=2026-11-27T09:54:22+02:00
```

## 3. Interprétation et scénarios possibles

Faits observés dans la sortie Nmap :

- `137/udp` : état `open`, raison `udp-response`.
- `67/udp` et `161/udp` : état `closed`, raison `port-unreach`.
- Les sept autres ports affichés sont `open|filtered`, raison `no-response`; ce résultat ne permet pas de trancher entre ouvert et filtré.
- Nmap a signalé un port pour lequel le plafond d'une retransmission a été atteint. La sortie ne précise pas ici lequel ; cette réserve limite l'interprétation de la complétude.
- La commande de découverte de ports ne valide pas le parsing, la persistance ou le statut de session du pipeline SentinelX.

Candidats à confirmation pour un test SentinelX strictement ciblé :

- **A01 candidat :** `192.168.1.213:137/udp`, état `open`/`udp-response` selon Nmap. Cela suggère une réponse UDP, mais le service et son caractère contrôlé ne sont pas validés par ce test de découverte.
- **A02 candidat :** `192.168.1.213:67/udp` ou `161/udp`, état `closed`/`port-unreach` selon Nmap au moment du test. Aucun test SentinelX A02 n'a été exécuté.
- Les ports `open|filtered` ne sont pas des candidats démontrés comme ouverts ou fermés.

**Verdict de cette découverte : PARTIAL.** La recherche limitée sur l'hôte choisi a produit des états Nmap, mais le plafond de retransmission et l'absence de passage par SentinelX limitent les conclusions. Ce résultat n'est pas le verdict d'acceptation d'A01 ou d'A02.

## 4. État de la campagne

- Découverte ARP précédente : rapport séparé [SCAN-01-ARP-DISCOVERY-192.168.1.0-20261127.md](./SCAN-01-ARP-DISCOVERY-192.168.1.0-20261127.md), inchangé.
- Scan UDP limité sur un hôte : documenté dans ce rapport.
- A01 : candidat identifié, test SentinelX non exécuté.
- A02 : candidats identifiés, test SentinelX non exécuté.
- A03/A04 : non exécutés ; pas de modification firewall autorisée.
- A05–A10 : résultats et blocages locaux antérieurs inchangés ; aucun rejeu.
- Groupe A non terminé ; groupe B non commencé.

Aucun code, configuration système, règle firewall, base SQLite ou baseline n'a été modifié. Aucun scan supplémentaire ne sera lancé avant décision explicite sur un seul scénario/port à tester via SentinelX.

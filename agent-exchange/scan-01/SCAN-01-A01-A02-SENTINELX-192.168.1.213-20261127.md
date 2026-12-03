# SCAN-01 — A01/A02 SentinelX ciblés sur 192.168.1.213

**Date :** 2026-11-27
**Environnement :** réseau physique de référence `192.168.1.0/24`
**Cible désignée :** `192.168.1.213` (un seul hôte)
**Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
**Périmètre :** appels directs à `detect.udp_scan.udp_scan`, un port par scénario, processus SentinelX non-root. Aucun `sudo` pour SentinelX et aucun accès/persistage SQLite.

## 1. Précondition et sélection

Le propriétaire a choisi `192.168.1.213` après la découverte ARP et a autorisé la recherche de ports sur cet hôte. Le rapport [SCAN-01-UDP-DISCOVERY-192.168.1.213-20261127.md](./SCAN-01-UDP-DISCOVERY-192.168.1.213-20261127.md) rapporte :

- A01 candidat : `137/udp open`, raison `udp-response`.
- A02 candidat : `161/udp closed`, raison `port-unreach` (également `67/udp` closed).

Le préflight ciblé à `2026-11-27T09:53:46+02:00` a confirmé que la route pour `192.168.1.213` passe par `enp0s25`, source `192.168.1.126`. L'entrée ARP observée correspondait à `EC:F4:BB:86:07:72`. Juste avant les appels SentinelX (`10:03:28`), `ip route get 192.168.1.213` utilisait toujours `enp0s25`; `systemd-detect-virt` retournait `none`.

Les appels suivants testent le scanner SentinelX comme utilisateur normal. Ils sont distincts du scan de découverte Nmap exécuté auparavant avec élévation.

## 2. Implémentation de la commande enfant

La commande Python exacte appelée pour chaque scénario est :

```text
env -u LD_LIBRARY_PATH venv/bin/python -c 'from detect.udp_scan import udp_scan; udp_scan("192.168.1.213", "scan01-a01-20261127", ports="137", auto_confirm=True)'
env -u LD_LIBRARY_PATH venv/bin/python -c 'from detect.udp_scan import udp_scan; udp_scan("192.168.1.213", "scan01-a02-20261127", ports="161", auto_confirm=True)'
```

Le code existant `detect/udp_scan.py` assemble pour le profil `normal` les arguments Nmap suivants :

```text
nmap -sU --version-intensity 5 -T3 -oX - -p <port> 192.168.1.213
```

Les appels sont restés non-root ; l'environnement de chaque processus a retiré `LD_LIBRARY_PATH`. `auto_confirm=True` a empêché le prompt interactif. Les appels directs à `udp_scan` n'effectuent pas de sauvegarde de session ou de Finding dans SQLite.

## 3. A01 — UDP répondant, port 137

| Champ | Résultat |
|---|---|
| Objectif | Vérifier un seul port observé `open` par Nmap, via le scanner UDP SentinelX. |
| Précondition observée | Découverte Nmap précédente : `137/udp open`, raison `udp-response`. |
| Cible | `192.168.1.213:137/udp` uniquement. |
| Début / fin | `2026-11-27T10:03:34+02:00` / `2026-11-27T10:03:37+02:00`. |
| Code retour du processus Python | `1`. |
| Code retour Nmap rapporté par SentinelX | `1`. |
| stdout | `Starting UDP scan on 192.168.1.213 (profile: normal)...`; `UDP scanning is slow — only common ports are scanned by default.`; `nmap UDP scan failed (exit 1): You requested a scan type which requires root privileges` puis `QUITTING!`; `No response from nmap UDP scan on 192.168.1.213.` |
| stderr | Traceback Python terminé par `detect.udp_scan.UdpScanFailed: Nmap UDP scan returned no result for 192.168.1.213`. |
| Résultat observé | Le scanner SentinelX ne reçoit pas de XML exploitable ; aucun Finding n'est retourné. Nmap refuse l'opération UDP sous le processus non-root. |
| Attendu | Si le scan pouvait s'exécuter, obtenir un XML et un Finding pour le service ouvert répondant. |
| Verdict | **BLOCKED** — le scan SentinelX de ce port n'a pas produit de résultat ; la découverte Nmap précédente n'est pas assimilée à la validation A01 par SentinelX. |
| Limites | Aucun contournement de privilèges n'a été tenté. Aucun résultat de parsing ou de persistance. |

## 4. A02 — UDP fermé, port 161

| Champ | Résultat |
|---|---|
| Objectif | Vérifier un seul port observé `closed` par Nmap, via le scanner UDP SentinelX. |
| Précondition observée | Découverte Nmap précédente : `161/udp closed`, raison `port-unreach`. |
| Cible | `192.168.1.213:161/udp` uniquement. |
| Début / fin | `2026-11-27T10:03:51+02:00` / `2026-11-27T10:03:52+02:00`. |
| Code retour du processus Python | `1`. |
| Code retour Nmap rapporté par SentinelX | `1`. |
| stdout | `Starting UDP scan on 192.168.1.213 (profile: normal)...`; `UDP scanning is slow — only common ports are scanned by default.`; `nmap UDP scan failed (exit 1): You requested a scan type which requires root privileges` puis `QUITTING!`; `No response from nmap UDP scan on 192.168.1.213.` |
| stderr | Traceback Python terminé par `detect.udp_scan.UdpScanFailed: Nmap UDP scan returned no result for 192.168.1.213`. |
| Résultat observé | Le scanner SentinelX ne reçoit pas de XML exploitable. Il n'a pas établi l'état fermé lors de cette tentative. |
| Attendu | Si le scan pouvait s'exécuter, obtenir le XML et vérifier le comportement du parseur sur le port `closed`. |
| Verdict | **BLOCKED** — l'état `closed` demeure celui de la découverte Nmap antérieure, pas un résultat A02 SentinelX. |
| Limites | Aucun contournement de privilèges n'a été tenté. Aucun résultat de parsing ou de persistance. |

## 5. Conclusion et état de la campagne

- La commande de découverte UDP Nmap précédente, exécutée avec élévation limitée à Nmap, avait terminé avec code `0` et rapporté des états pour les dix ports sélectionnés.
- Les deux appels au scanner SentinelX exécutés comme utilisateur normal ont échoué avec la même erreur de privilèges raw-socket, avant d'obtenir un résultat XML.
- **A01 : BLOCKED. A02 : BLOCKED.** Les observations Nmap précédentes restent des éléments de préparation et ne sont pas promues en verdicts SentinelX.
- A03/A04 non exécutés ; aucune règle firewall modifiée.
- Aucun autre scénario ni groupe n'a été exécuté.
- Aucun changement de code, SQLite, baseline, configuration système, sudoers ou capability. SentinelX n'a pas été lancé entièrement avec sudo.

Le présent rapport documente la limite constatée sans proposer ni appliquer de changement d'architecture ou de privilèges. Le groupe A n'est pas terminé ; le groupe B n'a pas commencé.

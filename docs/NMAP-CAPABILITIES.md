# SentinelX — capacités Nmap, D1 externe et diagnostic `doctor`

**Statut : documentation L7 de TOOL-01 — diagnostic seulement.**
Ce document décrit ce que SentinelX observe et ce qu'un administrateur peut
décider hors de l'application. Il n'autorise aucune élévation de privilèges et
ne remplace ni `docs/MASTER-REFERENCE.md` ni `docs/IMPLEMENTATION-TRACKING.md`.

**Décisions applicables :** D-09 (D2 exclu de la V1 ; D1 facultatif, externe,
jamais automatique ; Nmap et Scapy indépendants), D-05 (doctor strictement
lecture seule), D-04 / DEC-05 (aucune commande creds sous root), D-11 (un
`--relearn` confirmé ne dégrade jamais).

**Validation réelle : `[LAB]`.** L'effet de bout en bout de capacités de
fichier sur Nmap (SYN, ARP, `-O`) n'a pas été validé en laboratoire dans
TOOL-01. Tant que ce marqueur est présent, D1 ne doit pas être annoncé comme
supporté : `doctor` ne produit que des indices.

---

## 1. Périmètre

Deux modes de privilège existent pour Nmap, et un seul concerne SentinelX :

| Mode | Qui le met en place | Statut |
|---|---|---|
| **Sans privilège** (défaut) | personne | supporté : Nmap bascule en `connect` et la découverte est réduite. |
| **D1 — capacités de fichier sur le binaire Nmap** | l'administrateur de la machine, hors SentinelX | facultatif, externe, jamais automatique ; validation réelle `[LAB]`. |
| **D2 — superviseur/wrapper privilégié** | hors périmètre V1 | exclu ; ticket distinct requis. |

SentinelX **n'exécute jamais** `setcap`, `sudo`, `pkexec` ou un wrapper
privilégié, **ne démarre jamais** l'application entière en root, et **ne
modifie jamais** les privilèges du binaire Nmap. Le mode D1 est une décision
d'administration de la machine ; SentinelX la constate et adapte sa couverture.

DEC-05 reste inchangée : les commandes `creds` refusent `euid == 0` sans
exception, que D1 soit configuré ou non. Aucune option globale de privilège ne
contourne ce refus.

---

## 2. Ce que `doctor` affiche (lecture seule)

La fonction `nmap` du tableau « Fonctionnalités » expose les indices suivants.
Tous proviennent de lectures locales : aucun paquet n'est envoyé, aucun fichier
n'est créé, aucun privilège n'est demandé.

| Détail | Source | Interprétation |
|---|---|---|
| `version` | `nmap --version` (stdout, `rc=0`) | version interne, hors clé de comparabilité (D-10). |
| `file_capabilities` | présence de `security.capability` sur le binaire (`getxattr`) | `True` = des capacités de fichier sont posées ; `False` = aucune ; `None` = inconnu (plateforme non Linux, permission, erreur). |
| `cap_eff` | `/proc/self/status` (`CapEff`) | capacités **effectives** du processus SentinelX courant, pas celles de Nmap. |
| `cap_prm` | `/proc/self/status` (`CapPrm`) | capacités permises du processus courant. |
| `cap_bnd` | `/proc/self/status` (`CapBnd`) | ensemble limite : rien au-delà ne peut devenir effectif, même via un fichier capable. |
| `cap_inh` | `/proc/self/status` (`CapInh`) | capacités héritables. |
| `cap_amb` | `/proc/self/status` (`CapAmb`) | capacités ambiantes. |
| `no_new_privs` | `/proc/self/status` (`NoNewPrivs`) | `1` = `execve` ne peut plus acquérir de privilège (file caps ou setuid). |
| `ping_group_range` | `/proc/sys/net/ipv4/ping_group_range` | plage de GID autorisée aux sockets ICMP non privilégiées. |
| `options` | `nmap --help` (stdout, `rc=0`) | options réellement annoncées par ce binaire. |

Les masques de capacités sont affichés en entiers décimaux, tels que lus. Une
valeur absente ou illisible reste `None` : elle n'est jamais déduite des
capacités de fichier ni du nom du processus.

**Règle de lecture :** `file_capabilities=True` ne prouve **jamais** que
`cap_eff` contient `CAP_NET_RAW`. Les capacités de fichier s'appliquent au
moment de l'`execve` de Nmap, pas au processus SentinelX ; plusieurs mécanismes
peuvent les neutraliser (§3). Le statut `DISPONIBLE` de la fonction signifie
« binaire installé et interrogeable », pas « scan privilégié prouvé ».

---

## 3. Pourquoi une capacité de fichier peut rester sans effet

| Mécanisme | Effet |
|---|---|
| `NoNewPrivs = 1` | `execve` n'ajoute aucun privilège : les capacités de fichier de Nmap sont ignorées. |
| `CapBnd` sans `CAP_NET_RAW` | la capacité ne peut jamais devenir effective, même si le fichier la demande. |
| Montage `nosuid` | les capacités de fichier sont ignorées sur les fichiers d'un montage `nosuid`. |
| Mise à jour du paquet Nmap | le binaire est remplacé : les capacités posées manuellement disparaissent. |
| Droits partagés | les capacités du binaire Nmap profitent à **tout** utilisateur local qui l'exécute ; c'est une décision de sécurité de la machine. |

`ping_group_range` ne remplace ni ARP ni les sockets brutes : il autorise
seulement l'ICMP non privilégié lorsque la plage de GID le permet.

Scapy est un moteur distinct : les capacités de fichier de Nmap **ne rendent pas
Scapy disponible** et ne changent pas le statut `scapy_arp` du `doctor`.

---

## 4. Effet attendu sur la couverture

| Fonction | Sans D1 | Avec D1 configuré (administrateur), `[LAB]` |
|---|---|---|
| Scan TCP | `connect` (`-sT`) | `SYN` (`-sS`) si les sockets brutes sont réellement disponibles. |
| Découverte locale | ICMP/connect selon les droits ; pas d'ARP privilégié | ARP local possible. |
| Détection OS (`-O`) | indisponible ou dégradée | possible si les sockets brutes sont réellement disponibles. |
| Identité du processus SentinelX | non privilégiée | **toujours** non privilégiée. |
| Rapport | technique et complétude réelles | idem ; une couverture réduite n'est jamais présentée comme équivalente. |

Les contextes de scan enregistrent la technique effective, le protocole, le
scope demandé, la complétude et la raison de dégradation. La projection des
rapports (L6) n'expose jamais `CapEff`, `CapBnd`, un UID, un chemin local ou une
variable d'environnement.

---

## 5. Configuration D1 par l'administrateur — `[LAB]`

Cette section est **documentaire**. SentinelX n'exécute aucune de ces commandes
et ne les vérifie pas.

1. L'administrateur décide, selon la politique de la machine, si le binaire
   Nmap doit porter des capacités de fichier (par exemple
   `cap_net_raw,cap_net_admin,cap_net_bind_service+eip`). Ce jeu exact n'est ni
   requis ni vérifié par SentinelX.
2. Il applique sa décision avec ses propres outils d'administration, puis
   vérifie avec `getcap` et avec `doctor`.
3. `doctor` doit rester en lecture seule : il constate `file_capabilities` et
   les masques du processus courant, sans promettre que le scan réussira.

À éviter : `setuid root` sur Nmap, wrapper privilégié, lancement de SentinelX
entier en root. Ces mécanismes relèvent de D2, exclu de la V1.

---

## 6. Ce qui reste `[LAB]`

- l'effet réel des capacités de fichier sur un scan SYN/ARP/`-O` de bout en
  bout, y compris sous `NoNewPrivs=1`, `CapBnd` réduit et montage `nosuid` ;
- le comportement sur plusieurs distributions et versions de Nmap ;
- la validation Windows/Npcap, hors périmètre Linux-first (D-08).

Tant que ces points ne sont pas validés, D1 n'est pas annoncé comme supporté :
il est **documenté et diagnostiqué**, jamais supposé actif.

---

## 7. Tests associés

| Fichier | Couverture |
|---|---|
| `tests/test_platform_runtime.py` | parsing `CapBnd`/`NoNewPrivs`, indice de capacité de fichier sans preuve d'effet, absence Windows sans `getxattr`. |
| `tests/test_dependencies.py` | `doctor` : `file_capabilities`, `CapEff/Prm/Bnd/Inh/Amb`, `NoNewPrivs` rapportés ; une capacité de fichier ne modifie pas `cap_eff` ni le statut de la fonction. |
| `tests/test_cli_doctor.py` | rendu du tableau par fonction, aucun échec global quand SMB est indisponible (D-06). |

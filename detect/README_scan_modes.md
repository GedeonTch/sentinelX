# Modes de scan SentinelX — README pédagogique

Ce document explique les modes de scan introduits par le ticket
NETLAB-SCAN-MODES-IMPL-01 : scan standard sans `-sV`, options `--services`
et `--os`, et commande dédiée `netlab auto_scan`. Les décisions produit
correspondantes sont D-SCAN-MODES-01 à D-SCAN-MODES-04.

## 1. Pourquoi un scan sans `-sV` par défaut ?

`-sV` demande à nmap d'interroger chaque port ouvert pour deviner le service
et sa version. Sur un /24 avec beaucoup de ports ouverts, cela multiplie le
temps de scan et le trafic généré, donc la visibilité de l'audit sur le
réseau. Le scan standard se contente donc de l'état des ports.

Le trade-off est conscient : sans version, l'enrichissement CVE ne matche que
les règles basées sur le nom de service ; les règles qui exigent une version
confirmée ne s'appliquent pas. On préfère un enrichissement moins riche à des
CVE attribuées sur une version devinée (règle Finding : pas de CVE sans
preuve de version).

## 2. Quand utiliser `--services` ?

Quand on veut précisément identifier les versions des services pour le
matching CVE :

```
netlab scan --target 192.168.1.10 --services
```

Le pipeline exécute le scan standard, puis une passe `-sV` ciblée sur les
ports TCP **déjà découverts ouverts** (aucune redécouverte complète), avec
l'intensité du profil (`5` en normal, `3` en stealth, `7` en aggressive). Un
consentement groupé dédié est demandé (sauf `--yes`). Les Findings TCP
d'origine sont enrichis en mémoire (`service_version`) puis re-persistés sous
leurs identifiants d'origine : aucun enregistrement orphelin n'est créé.

## 3. Quand utiliser `--os` ?

Pour identifier le système d'exploitation des cibles après le scan standard :

```
netlab scan --target 192.168.1.10 --os
```

La passe `-O` requiert sudo sur Linux (paquets bruts). Fournir `--os` vaut
consentement : aucun prompt supplémentaire n'est affiché. Chaque hôte actif
est interrogé via `run_os_detection()` ; le Finding `device_fingerprint` de
l'hôte est mis à jour (ou créé) puis persisté.

## 4. `auto_scan` ou `scan --services --os` ?

| | `netlab auto_scan <cible>` | `netlab scan <cible> --services --os` |
|---|---|---|
| Style | progressif et interactif | déclaratif |
| Scan standard | exécuté et persisté d'abord | exécuté et persisté d'abord |
| `-sV` | proposé après affichage des résultats | exécuté (consentement groupé) |
| `-O` | proposé **indépendamment** après l'étape `-sV` | exécuté |
| Refus de `-sV` | l'étape `-O` reste proposée | n/a |
| Échec de `-sV` | l'étape `-O` reste proposée, résultats conservés | l'étape `-O` s'exécute quand même |
| Automatisation / CI | `--yes` obligatoire en non interactif | usage direct |

Utilisez `auto_scan` pour explorer un réseau pas à pas ; utilisez `scan`
avec les flags pour un comportement reproductible scripté. `auto_scan` est
une commande dédiée, pas un mode `--auto` du scan.

Sans `--yes` et sans terminal interactif, les prompts de `auto_scan`
interrompent la commande avec le code 130 : le mode non interactif doit être
explicite (`--yes`).

## 5. Pourquoi le timeout OS est-il fixe à 60 secondes ?

Décision propriétaire D-SCAN-MODES-04 (maintien de DEC-12) : 60 secondes,
non configurable en V1. Comportement sécurisé :

- l'échec est signalé clairement (étape `os_detection` échouée) ;
- aucun XML tronqué n'est jamais parsé ;
- l'hôte et tous les résultats des étapes précédentes sont conservés ;
- le reste du pipeline continue normalement.

Un autre réseau de test autorisé et une mesure réelle pourraient justifier
une révision de cette valeur plus tard.

## 6. Que contient un Finding TCP sans `-sV` ?

- `target_port`, `target_service` : renseignés (nom de service issu de la
  table des ports si nmap n'a pas mieux).
- `service_version` : vide, ou valeur minimale dérivée du port.
- `confidence` : `Confidence.POSSIBLE` quand le nom vient seulement de la
  table des ports ; `PROBABLE`/`CONFIRMED` dès qu'une bannière ou une sonde
  existe (donc après la passe `-sV`).
- `evidence` : la commande réellement exécutée et sa sortie brute — jamais
  une reconstruction.

## 7. Ce que les modes de scan ne font pas

- Jamais `-A` (équivalent agressif global : scripts NSE + traceroute + OS +
  versions en une commande opaque).
- Jamais de scripts NSE automatiques : aucun `--script`.
- Jamais de traceroute.
- Aucune action réseau sans consentement explicite (`y/n`, `--yes`, ou flag
  `--services`/`--os` fourni volontairement).
- Aucune étape approfondie ne peut effacer ou remplacer les résultats du scan
  standard déjà persistés : un échec profond dégrade uniquement l'étape
  correspondante.

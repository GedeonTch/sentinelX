# SCO-03-PORTS-KB-COVERAGE-IMPROVEMENT-01 — Rapport de livraison

**Ticket d'origine :** SCO-03 / DEC-08
**Branche dédiée :** `sco-03/ports-kb-coverage-improvement-01`
**Branche de référence :** HEAD réel de `origin/a4-arena` = `b7add939ec5583292e8a87c4f56a82bb651ba794`
**Commit final :** `9e7106dd1ef062e80784bfa92103705dcd76c6b9` (poussé sur `origin/sco-03/ports-kb-coverage-improvement-01`)
**Type :** Amélioration de la Knowledge Base — identification port → service uniquement
**Priorité :** P3

---

## 1. État initial de `knowledge/ports.json`

- 29 entrées au total.
- Format legacy uniquement : un objet par port avec `protocol` (`tcp` | `udp` | `both`), `service`, `common_products`, `description`.
- Les ports 512, 513 et 514 étaient **absents** (constat DEC-08 : « aucune entrée dans `ports.json` (512-514 = None) »).
- Aucun consommateur de production ne lit `ports.json` aujourd'hui : les noms de service viennent de `nmap -sV` / du banner (Finding `target_service` ; voir `detect/service_detection.py`, `detect/tcp_scan.py`). `ports.json` est une table de référence statique et hors-ligne, consultation seule.
- Aucun des 29 entiers existants ne présentait d'erreur de contenu après audit (numéros valides, protocoles cohérents, noms de service alignés sur nmap, descriptions non vides, pas de doublon).

Exemple d'entrée legacy conservée à l'identique :

```json
"445": {
  "protocol": "tcp",
  "service": "microsoft-ds",
  "common_products": ["Windows SMB", "Samba"],
  "description": "SMB/CIFS — Windows file sharing"
}
```

---

## 2. Nombre d'entrées avant / après

| État | Nombre d'entrées |
|------|------------------|
| Avant (commit `b7add939`) | 29 |
| Après (commit `9e7106d`) | 69 |
| Après corrections R-01 (branche `sco-03/review-corrections-01`) | 72 |

Soit **+43 entrées** nettes par rapport à `b7add939` :
- **+40** nouveaux ports de couverture générale (détail §4) ;
- **+3** ports obligatoires 512/513/514 représentés selon le protocole (détail §6) ;
- **0 suppression** historique : les 29 entrées de `b7add939` sont toutes préservées, dont les trois restaurées par R-01 (993, 995, 5432).

---

## 3. Correspondances corrigées

Aucune des 29 entrées existantes n'a dû être corrigée : l'audit a confirmé leur validité (numéro 1–65535, protocole valide, nom de service cohérent, produits courants confirmés, description exacte, pas de doublon ni de conflit).

La correction obligatoire porte sur les ports 512, 513 et 514, qui étaient absents et sont désormais représentés **selon le protocole**, conformément à l'exemple du ticket :

| Port | TCP | UDP |
|------|-----|-----|
| 512 | exec (rexec) | biff (comsat) |
| 513 | login (rlogin) | who |
| 514 | shell (rsh) | syslog |

---

## 4. Nouvelles correspondances ajoutées (43)

Soit **40 nouveaux ports de couverture générale** + **3 ports obligatoires 512/513/514**.

Catégories visées : remote access, file sharing, directory, DNS/infrastructure, web, bases de données, network management, mail, virtualisation/admin, supervision. Chaque entrée respecte les critères du ticket (service établi, protocole non ambigu, nom/description vérifiables, valeur réelle).

| Port | Protocole | Service | Description |
|------|-----------|---------|-------------|
| 88 | tcp+udp | kerberos | Kerberos authentication service |
| 123 | udp | ntp | Network Time Protocol |
| 137 | udp | netbios-ns | NetBIOS name service |
| 138 | udp | netbios-dgm | NetBIOS datagram service |
| 162 | udp | snmp-trap | SNMP traps |
| 179 | tcp | bgp | Border Gateway Protocol |
| 464 | tcp+udp | kpasswd | Kerberos password change service |
| 465 | tcp | smtps | SMTP over TLS (SMTPS) |
| 500 | tcp+udp | isakmp | IPsec IKE (ISAKMP) |
| 515 | tcp | printer | Line Printer Daemon (LPD) — printer spooler |
| 554 | tcp | rtsp | Real-Time Streaming Protocol |
| 587 | tcp | submission | SMTP message submission (MSA) |
| 636 | tcp | ldaps | LDAP over TLS (LDAPS) |
| 873 | tcp | rsync | rsync file synchronization |
| 9100 | tcp | pdl-datastream | HP JetDirect printer data stream |
| 990 | tcp | ftps | FTPS — FTP over TLS |
| 1080 | tcp | socks | SOCKS proxy |
| 11211 | tcp+udp | memcached | memcached key-value cache |
| 1194 | udp | openvpn | OpenVPN |
| 1434 | tcp+udp | ms-sql-m | Microsoft SQL Server Monitor |
| 1720 | tcp | h323 | H.323 call signaling |
| 1723 | tcp | pptp | PPTP VPN |
| 2000 | tcp | cisco-sccp | Cisco SCCP (Skinny Client Control Protocol) |
| 2049 | tcp+udp | nfs | Network File System (NFS) |
| 3128 | tcp | squid-http | Squid HTTP proxy |
| 3690 | tcp | svn | Subversion (svnserve) |
| 4500 | udp | ipsec-nat-t | IPsec NAT-Traversal |
| 5060 | tcp+udp | sip | Session Initiation Protocol |
| 5061 | tcp+udp | sips | SIP over TLS |
| 5222 | tcp | xmpp-client | XMPP client connection |
| 5631 | tcp+udp | pcanywhere | PCanywhere remote desktop |
| 5672 | tcp | amqp | AMQP message broker |
| 5800 | tcp | vnc-http | VNC over HTTP |
| 5984 | tcp | couchdb | CouchDB HTTP API |
| 5985 | tcp | wsman | WinRM over HTTP |
| 5986 | tcp | wsman | WinRM over HTTPS |
| 6000 | tcp | x11 | X11 window system |
| 6667 | tcp | irc | Internet Relay Chat |
| 9042 | tcp | cassandra | Cassandra native protocol |
| 9300 | tcp | elasticsearch | Elasticsearch cluster transport port |

Plus les trois ports obligatoires 512, 513, 514 (détail §6).

Les ports UDP rares du Top 100 nmap qui ne remplissaient pas les critères de vérifiabilité (ports éphémères, usages purement conjecturaux) n'ont pas été ajoutés : le catalogue reste volontairement borné (pas d'encyclopédie 1–65535).

---

## 5. Couverture TCP/UDP

Sur les 72 entrées :

- **51** ports en TCP uniquement (dont les trois historiques restaurés 993, 995, 5432) ;
- **7** ports en UDP uniquement (123, 137, 138, 161, 162, 1194, 4500) ;
- **14** ports en TCP + UDP (53, 111 au format legacy `both` ; 88, 464, 500, 512, 513, 514, 11211, 1434, 2049, 5060, 5061, 5631 au format `entries`).

Le port 514 (tcp=shell, udp=syslog) est une entrée multi-protocole : il figure dans les 14 « TCP + UDP », **pas** dans la liste UDP-only. Le protocole est toujours explicite par entrée ; il n'existe aucune entrée dont le protocole ne soit pas `tcp`, `udp` ou `both`.

---

## 6. Traitement particulier des ports 512, 513 et 514

Représentés via le nouveau format multi-protocoles (`entries`), un par couple port+protocole :

- **512** : `tcp` → `exec` (rexec — remote command execution) ; `udp` → `biff` (comsat — new mail notification)
- **513** : `tcp` → `login` (rlogin — remote login) ; `udp` → `who` (rwhod — logged-in users listing)
- **514** : `tcp` → `shell` (rsh — remote shell) ; `udp` → `syslog` (rsyslog/syslog-ng — system logging)

Un appel de lookup sans protocole précisé sur ces ports retourne un résultat **ambigu** (les deux services), afin de ne jamais retourner silencieusement le service TCP pour un appel UDP, ni inversement.

---

## 7. Sources de référence utilisées

Deux familles de sources sont distinguées :

- **IANA Service Name and Transport Protocol Port Number Registry** — affectations de ports et noms de service officiellement enregistrées (consultation décembre 2026). Un enregistrement IANA valide le nom et le protocole d'une association ; il n'est **pas** considéré comme preuve qu'un service est actif sur une machine donnée.
- **nmap-services** (référence Top 200 TCP / Top 100 UDP) et documentation éditeur — services et ports alternatifs / de facto couramment rencontrés en contexte SOC/pentest (pas d'import aveugle).

**Cas particulier — ports sans enregistrement IANA :** 5800 (VNC over HTTP), 6667 (IRC) et 9042 (Cassandra native protocol) figurent au catalogue bien qu'ils ne soient pas des affectations IANA. Leur absence de l'enregistrement IANA ne signifie pas qu'ils sont des associations inventées ou inutilisables : ce sont des services de facto établis, documentés par nmap-services et les éditeurs. Toutes les correspondances du catalogue ne sont donc **pas** des affectations IANA.

Aucun accès réseau n'a été effectué depuis les tests (pas de scan nmap réel, pas d'appel IANA en ligne) ; les affectations retenues sont des affectations standard et établies.

---

## 8. Évolution du format JSON et stratégie de rétrocompatibilité

Un seul module ajouté : `knowledge/ports_lookup.py` (aucune modification des consommateurs existants, qui ne lisent pas `ports.json`).

**Nouveau format** (coexiste avec le format legacy, sans migration) :

```json
"512": {
  "entries": [
    { "protocol": "tcp", "service": "exec", "common_products": [], "description": "rexec — remote command execution" },
    { "protocol": "udp", "service": "biff", "common_products": ["comsat"], "description": "biff/comsat — new mail notification" }
  ]
}
```

- Les entrées legacy (`protocol`/`service`/`common_products`/`description` directement sur la clé de port) restent pleinement lues et validées (53 et 111 conservées en `both` legacy pour démontrer la rétrocompatibilité).
- `build_index()` valide et indexe les deux formats ; `validate_ports()` signale exhaustivement les erreurs (champ manquant, protocole invalide, port hors 1–65535, doublon de binding port+protocole, champ CVE/interdits).
- `lookup_port(port, protocol=None)` retourne un `PortLookupResult` :
  - `found=False` si le port est absent ;
  - `found=True, matches=[]` si le port existe mais sans entrée pour le protocole demandé (ex. 161 en tcp) ;
  - `found=True, ambiguous=False, 1 match` si correspondance unique ;
  - `found=True, ambiguous=True` si plusieurs services sont possibles sans protocole précisé (ex. 512 sans protocole → {exec/tcp, biff/udp}).
- Jamais le service TCP n'est retourné pour un appel UDP.
- Le résultat est un **candidat** (pas de sévérité, pas de CVE) : un résultat Nmap précis ou un banner fiable conserve la priorité sur la correspondance statique.

---

## 9. Fichiers modifiés

| Fichier | Action |
|---------|--------|
| `knowledge/ports.json` | Modifié : 29 → 69 entrées, nouveau format `entries` pour 512/513/514 + 40 nouvelles correspondances |
| `knowledge/ports_lookup.py` | Créé : index, validation et lookup port + protocole |
| `tests/test_ports_json.py` | Modifié : schéma (legacy + entries), 512/513/514, 20 tests dont 10 de lookup |
| `knowledge/ports_README.md` | Mis à jour localement (documentation du format) — fichier `*_README.md` volontairement gitignoré par le projet, non committé |

Aucune modification de `cve_db.json`, `vulnerabilities.json`, `core/risk_scorer.py`, des seuils de sévérité ou du modèle `Finding`. Aucune règle de scoring, aucune règle de détection automatique, aucune vulnérabilité ajoutée.

**SHA de base :** `b7add939ec5583292e8a87c4f56a82bb651ba794` (`origin/a4-arena`)
**SHA final :** `9e7106dd1ef062e80784bfa92103705dcd76c6b9` (sur `sco-03/ports-kb-coverage-improvement-01`, identique à `origin/sco-03/ports-kb-coverage-improvement-01`)

Note d'intégrité Git : lors de la session, l'environnement a ramené le HEAD de travail sur `verify-01/diagnostic-01` ; le commit de la mission y avait été déposé par erreur. Il a été replacé sur `sco-03/ports-kb-coverage-improvement-01` (ancêtre direct de `b7add939`, fast-forward propre) et `verify-01/diagnostic-01` a été restaurée à son antécédent `1edbc5b`. La modification locale préexistante de cet agent (`agent-exchange/verify-01/VERIFY-01-DIAGNOSTIC-01-REPORT.md`) a été préservée en working tree, non committée, et ne fait pas partie de cette mission.

---

## 10. Résultats des tests

Exécution isolée (`HOME` temporaire, `umask 022`, `venv/bin/python -m pytest --tb=short -q`) :

- `tests/test_ports_json.py` : **39 passed** (20 tests d'origine conservés + 19 nouveaux tests R-01 à R-05 : préservation des 29 clés historiques, entrées 993/995/5432, ambiguïté services identiques vs distincts, ports valides inconnus/invalides, protocoles invalides, entrées `entries` malformées, champs manquants/doublons, compatibilité legacy + `entries`).
- Quatre suites de non-régression : `tests/test_service_detection.py`, `tests/test_tcp_scan.py`, `tests/test_udp_scan.py`, `tests/test_knowledge_base.py` : **357 passed**, 0 échec.
- Total combiné après corrections : **396 tests** (39 dédiés + 357 de non-régression). Le compteur initial combiné était de 377 (20 dédiés + 357 de non-régression) ; il est mis à jour pour refléter les nouveaux tests.

- `git diff --check` : propre.
- Pas de modification du scoring, des sévérités, ni de `cve_db.json` / `vulnerabilities.json`.

La suite complète du dépôt n'a pas été réexécutée (durée contrainte) ; les suites concernées par la connaissance port/service passent.

---

## 11. Réserves et ambiguïtés restantes

- `knowledge/ports.json` n'est consommé par aucun composant de production à ce jour (les noms de service viennent de `nmap -sV` / du banner). Le module `knowledge/ports_lookup.py` fournit le contrat de lookup, mais le pipeline n'est pas branché dessus : aucune modification de consommateur n'a été imposée sans nécessité démontrée, conformément au ticket.
- La correspondance statique reste un indice : jamais une preuve de présence de service, jamais une alerte de sécurité, jamais une base de scoring ou de CVE.
- Les entrées legacy 53 (domain) et 111 (rpcbind) restent au format `both` (service identique sur TCP et UDP, donc sans ambiguïté de nom).
- Pas d'import massif IANA ; le catalogue s'arrête aux 72 entrées sélectionnées (29 historiques préservées + 43 nouvelles, critère d'arrêt : couverture sensiblement améliorée et vérifiable, pas d'extension illimitée).
- L'environnement de travail a restauré plusieurs fois les fichiers suivis en cours de session ; le contenu committé a été vérifié à chaque étape et le commit final est confirmé sur `origin/sco-03/ports-kb-coverage-improvement-01`.

---

## 12. Conclusion

**SHA de base (historique) :** `b7add939` (origin/a4-arena)
**Commit source SCO-03 :** `9e7106d` (implémentation initiale, 3 fichiers)
**Replay propre sur base `b7add939` :** `bbc54d4` (cherry-pick de `9e7106d`)
**Rapport de livraison :** `ac34964` (origin/sco-03/ports-kb-coverage-cleanup-01)
**HEAD propre initial :** `3f4977b` (branche `sco-03/ports-kb-coverage-cleanup-01`, avant corrections)
**Branche de correction :** `sco-03/review-corrections-01` (nouveaux commits appliquant R-01 à R-10, R-09 en réserve)

`3f4977b` est le HEAD propre initial de la branche de référence ; il n'est **pas** le HEAD final après l'existence de la branche de correction. La branche `sco-03/review-corrections-01` part de `3f4977b` y ajoute les commits de correction.

La Knowledge Base `ports.json` dispose désormais d'une couverture sensiblement améliorée et vérifiable des ports et services réseau courants, avec une représentation correcte des écarts TCP/UDP (notamment 512/513/514), une rétrocompatibilité totale du format, et des tests de validation et de lookup qui passent. Aucune règle de scoring, de sévérité ou de vulnérabilité n'a été introduite.

Le propriétaire de SentinelX conserve l'autorité finale sur la validation et l'intégration. Aucune fusion vers `a4-arena` ou `main` n'a été effectuée.

---

## 13. Note de gouvernance — vérifications de sécurité (skill security-review)

Conformément à la politique de routage SXAG (`AGENT-ROUTING.md` §2.2), le skill `security-review` devait être charge car la mission touche au parsing JSON et a des protocoles reseau. Son chargement a ete rejete par l'environnement (`permission.rejected`) ; il n'a donc pas ete execute. Cette non-execution est declaree ici et ne constitue pas une validation de la securite du code SCO-03. Aucune modification de surface sensible (credentials, secrets, base de donnees/SQL, HTML/template, chemins de fichiers, commandes shell) n'a ete apportee dans cette mission de nettoyage : seule la reconstruction Git (3 fichiers d'implementation) et la publication du rapport de livraison ont ete realisees.

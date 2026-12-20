# T24 — Rapport de validation finale

**Branch :** `t24/final-validation`  
**Base commit :** `2d04679`  
**Date :** 2026-12-18  
**Validateur :** Kiro (workflow step T24)

---

## Résumé des résultats de test

| Fichier de test | Tests | Résultat |
|---|---|---|
| `tests/test_dns_enum.py` | 25 | ✅ PASSED |
| `tests/test_passive_recon.py` | 34 | ✅ PASSED |
| `tests/test_rdap.py` | 35 | ✅ PASSED |
| `tests/test_registration.py` | 31 | ✅ PASSED |
| `tests/test_whois_enrichment.py` | 36 | ✅ PASSED |
| `tests/test_t24_recon_cli.py` | 16 | ✅ PASSED |
| **Total** | **177** | **✅ ALL PASSED** |

`git diff --check` : ✅ propre (exit 0)

---

## Tableau des critères

| # | Critère | Source | Statut |
|---|---|---|---|
| 1 | Filtre réseau : CIDR IPv4 (`192.168.1.0/24`), adresse unique, préfixe legacy (`192.168.1`), vide | T24-RECON §passive_recon | ✅ Satisfait |
| 2 | Filtre réseau : `192.168.1` n'accepte pas `192.168.10.5` (startswith corrigé) | T24-RECON §passive_recon | ✅ Satisfait |
| 3 | Filtre réseau : IPv6 jamais cible, comptées et ignorées | T24-RECON §passive_recon | ✅ Satisfait |
| 4 | Filtre réseau : valeurs invalides rejetées avant toute commande (`exit 2`) | T24-RECON §passive_recon | ✅ Satisfait |
| 5 | ARP : repli sur `ip -4 neigh show` si `arp` absent | T24-RECON §Sources | ✅ Satisfait |
| 6 | ARP : entrée de cache = observation passée, confiance `PROBABLE` | T24-RECON §Sources | ✅ Satisfait |
| 7 | ARP stale → `PROBABLE` (pas de confiance réduite) | MASTER-REFERENCE §6.2 | ✅ Satisfait |
| 8 | `/etc/hosts` : loopback exclu, IP répétées conservées, IPv6 comptées | T24-RECON §Sources | ✅ Satisfait |
| 9 | mDNS : lancé seulement avec `mdns_allowed=True`, jamais par défaut | T24-RECON §mDNS | ✅ Satisfait |
| 10 | mDNS : confirmation demandée via CLI avec défaut=non, refus non affiché comme liste vide | T24-RECON §mDNS | ✅ Satisfait |
| 11 | mDNS : sans terminal interactif, non lancé | T24-RECON §mDNS | ✅ Satisfait |
| 12 | mDNS : ordre des champs avahi (`--parsable`) : index 3=service, 6=host, 7=address, 8=port | T24-RECON §mDNS | ✅ Satisfait |
| 13 | mDNS : plusieurs services par hôte regroupés en un Finding | T24-RECON §mDNS | ✅ Satisfait |
| 14 | mDNS : confiance `POSSIBLE` (annonce non vérifiée) | T24-RECON §mDNS | ✅ Satisfait |
| 15 | Statuts par source distincts : `effectué`, `indisponible`, `échec/timeout`, `ignoré (non confirmé)` | T24-RECON §Statuts | ✅ Satisfait |
| 16 | Absence d'outil ≠ liste vide (exemple : `avahi-browse` absent → `indisponible`) | T24-RECON §Statuts | ✅ Satisfait |
| 17 | DNS : IPv4 → PTR, forward-confirm → `CONFIRMED` si résolution inverse réussit, sinon `PROBABLE` | T24-RECON §whois/IPv4 | ✅ Satisfait |
| 18 | DNS : domaine → A, MX, NS, TXT, CNAME, PTR pour chaque A (max 8) | T24-RECON §whois/Domaine | ✅ Satisfait |
| 19 | DNS : `CONFIRMED` seulement si drapeau AA, sinon `PROBABLE` | T24-RECON §whois/DNS | ✅ Satisfait |
| 20 | DNS : NXDOMAIN, NoAnswer, timeout, unavailable, error — statuts distincts | T24-RECON §whois/DNS | ✅ Satisfait |
| 21 | DNS : absence de réponse jamais présentée comme preuve d'inexistence | T24-RECON §whois/DNS | ✅ Satisfait |
| 22 | DNS : toutes les adresses A conservées, doublons dédoublonnés | T24-RECON §whois/DNS | ✅ Satisfait |
| 23 | DNS : domaine jamais placé dans `target_ip` | T24-RECON §whois/Affichage | ✅ Satisfait |
| 24 | RDAP : bootstrap IANA HTTPS, cache mémoire, max-age borné 1h–7j | T24-RECON §RDAP | ✅ Satisfait |
| 25 | RDAP : HTTPS uniquement, redirections non-HTTPS refusées | T24-RECON §RDAP | ✅ Satisfait |
| 26 | RDAP : délai 10s, taille réponse bornée 512 KiB, max 3 redirections | T24-RECON §RDAP | ✅ Satisfait |
| 27 | RDAP : statuts distincts (ok, not_found, rate_limited, unavailable, timeout, malformed…) | T24-RECON §RDAP | ✅ Satisfait |
| 28 | RDAP : champs masqués RFC 9537 → `Masqué par le registre`, jamais complétés par WHOIS | T24-RECON §RDAP | ✅ Satisfait |
| 29 | WHOIS : `python-whois` avec `inc_raw=True` et `timeout=10` | T24-RECON §WHOIS | ✅ Satisfait |
| 30 | WHOIS : version < 0.9.6 → statut `library_outdated`, pas d'erreur réseau | T24-RECON §WHOIS | ✅ Satisfait |
| 31 | Fusion champ par champ : RDAP prioritaire, WHOIS complète les manquants | T24-RECON §Fusion | ✅ Satisfait |
| 32 | Fusion : divergence affichée avec provenance | T24-RECON §Fusion | ✅ Satisfait |
| 33 | Fusion : absence ≠ masquage (labels distincts : `Non communiqué`, `Masqué`, `Non disponible`, `Source en timeout`) | T24-RECON §Fusion | ✅ Satisfait |
| 34 | Confidence du Finding d'enregistrement : `CONFIRMED` si RDAP ok, `PROBABLE` si seul WHOIS | T24-RECON §Fusion | ✅ Satisfait |
| 35 | Contacts T26 : RDAP d'abord, WHOIS complète, conflits non listés (données personnelles) | T24-RECON §Contacts | ✅ Satisfait |
| 36 | Contacts masqués par rôle RDAP → jamais complétés par WHOIS | T24-RECON §Contacts | ✅ Satisfait |
| 37 | Exposition : aucun Finding T24 marqué `EXTERNAL` | T24-RECON §Exposition | ✅ Satisfait |
| 38 | `netlab doctor` : `arp`, `ip`, `avahi-browse` vérifiés comme outils optionnels | T24-RECON §doctor | ✅ Satisfait |
| 39 | `netlab doctor` : absence d'un outil optionnel ne fait pas échouer le diagnostic | T24-RECON §doctor | ✅ Satisfait |
| 40 | `evidence.command` reflète le mécanisme réel (dnspython, pas `dig`) | MASTER-REFERENCE §6.2 | ✅ **Corrigé** (voir §Corrections) |
| 41 | ZERO `print()` dans les modules recon | MASTER-REFERENCE §4 | ✅ Satisfait (grep vérifié) |
| 42 | ZERO `import sqlite3` dans les modules recon | MASTER-REFERENCE §4 | ✅ Satisfait (grep vérifié) |
| 43 | ZERO calcul `risk_score` dans les modules recon | MASTER-REFERENCE §4 | ✅ Satisfait (grep vérifié) |
| 44 | Fonctions typées (paramètres + retour) | MASTER-REFERENCE §4 | ✅ Satisfait |
| 45 | `passive_recon` et `dns_enum` non appelés par `netlab scan` | T24-RECON §Périmètre | ✅ Satisfait (test `test_scan_pipeline_never_calls_passive_recon`) |

---

## Non vérifiables sans réseau ou environnement lab

| # | Critère | Raison |
|---|---|---|
| L1 | Comportement ARP réel sur système sans `arp` ni `ip` | Nécessite un environnement sans iproute2 |
| L2 | Trafic réel de `avahi-browse` et option `--cache` | Nécessite un réseau local avec mDNS |
| L3 | WHOIS/RDAP réels (pas de fakes) | Aucun appel réseau dans les tests — comportement documenté comme limite connue dans T24-RECON.md |
| L4 | Délai de `socket.getaddrinfo` pour le forward-confirm PTR | Sans délai explicite — limite connue dans T24-RECON.md |
| L5 | Comportement Windows pour avahi et ARP | Windows non validé — limite connue dans T24-RECON.md |

---

## Corrections appliquées

### DEF-01 — `evidence.command` utilisait `dig` au lieu de dnspython

**Fichier :** `recon/dns_enum.py`  
**Critère MASTER-REFERENCE §6.2 :** `evidence.command` reflète le mécanisme réel (dnspython, pas `dig`)

**Défaut :** Les Findings DNS utilisaient `command=f"dig {domain} {record_type}"` et `command=f"dig -x {ip}"` alors que le mécanisme réel est `dns.resolver.Resolver.resolve()` de dnspython. Le champ `evidence.command` est défini dans le contrat `Evidence` comme "la commande exécutée pour l'obtenir" — `dig` n'est jamais exécuté.

**Correction appliquée :**
```python
# Avant
command=f"dig {domain} {outcome.record_type}"
command=f"dig -x {ip}"

# Après
command=f"dnspython resolver.resolve('{domain}', '{outcome.record_type}')"
command=f"dnspython resolver.resolve(reverse_name('{ip}'), 'PTR')"
```

**Tests post-correction :** 25/25 `test_dns_enum.py` + 16/16 `test_t24_recon_cli.py` — ✅ tous réussis.

---

## Réserves restantes (non bloquantes, non corrigées ici)

| # | Réserve | Type |
|---|---|---|
| R1 | Délai `socket.getaddrinfo` pour le forward-confirm PTR sans borne explicite | Limite connue T24-RECON.md |
| R2 | Comportement ARP sur systèmes sans `arp` ni `ip` non validé | Limite connue T24-RECON.md |
| R3 | Windows non validé pour avahi et ARP | Limite connue T24-RECON.md |
| R4 | RDAP/WHOIS réels non testés (fake uniquement) | Limite connue T24-RECON.md |
| R5 | Décision architecture `Exposure.UNKNOWN` manquante — le Finding d'enregistrement devrait idéalement être `UNKNOWN` mais cette valeur n'existe pas dans le contrat actuel | Décision propriétaire requise — mentionnée dans T24-RECON.md §Exposition |

---

## Verdict

**PASS WITH RESERVATIONS**

Tous les critères vérifiables de T24 sont satisfaits. Un défaut reproductible (`evidence.command` utilisant `dig` au lieu de dnspython) a été corrigé. Les 177 tests ciblés passent. Les réserves restantes sont documentées dans T24-RECON.md comme limites connues et ne sont pas bloquantes.

La décision `Exposure.UNKNOWN` manquante reste un point ouvert qui nécessite une décision propriétaire (changement de contrat `Finding`), mais n'est pas un défaut de l'implémentation actuelle.

---

## Preuves

```
test_dns_enum.py          : 25 passed (HOME isolé, sans réseau)
test_passive_recon.py     : 34 passed (HOME isolé, sans réseau)
test_rdap.py              : 35 passed (HOME isolé, sans réseau)
test_registration.py      : 31 passed (HOME isolé, sans réseau)
test_whois_enrichment.py  : 36 passed (HOME isolé, sans réseau)
test_t24_recon_cli.py     : 16 passed (HOME isolé, sans réseau)
Total                     : 177 passed, 0 failed
git diff --check          : EXIT 0 (propre)
grep print()              : aucun dans les modules recon T24
grep import sqlite3       : aucun dans les modules recon T24
grep risk_score           : aucun dans les modules recon T24
```

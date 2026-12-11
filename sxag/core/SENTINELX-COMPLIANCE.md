# Conformité ECC-SentinelX ↔ gouvernance SentinelX

Ce document fixe la règle de conformité de tout composant ajouté à ce répertoire.
Sources d'autorité, dans l'ordre : `docs/MASTER-REFERENCE.md` (§4 règles non négociables,
§5 décisions verrouillées, §11 procédure de validation, §12 autorité),
`docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` (rôles et protocole),
`AGENTS.md` (ordre de lecture).

## 1. Règles non négociables de SentinelX (MASTER-REFERENCE §4)

| # | Règle produit | Conséquence pour un composant ECC-SentinelX |
|---|---|---|
| 1 | `ZERO print()` dans les modules → `core/logger.py::display()` | La vérification doit inclure un contrôle des `print(` ajoutés hors CLI/scripts. |
| 2 | `ZERO import sqlite3` hors `core/database.py` | Contrôle obligatoire dans la phase d'invariants. |
| 3 | `ZERO calcul risk_score` hors `core/risk_scorer.py` | Contrôle obligatoire. |
| 4 | Confirmation `(y/n)` avant toute action réseau active | Un composant ne doit jamais suggérer, automatiser ou contourner cette confirmation. |
| 5 | `List[Finding]` en retour des modules scanners | Vérification de contrat lors de la revue de code. |
| 6 | Toujours typer les fonctions (paramètres + retour) | Contrôle par lecture de diff, faute d'outil de typage installé. |
| 7 | README pédagogique par module (français) | Contrôle d'impact documentaire (voir §5). |
| 8 | `Finding` est le contrat central | Aucun composant ne propose un type de retour alternatif, hors les cinq types verrouillés par T23-B (4 observations + 1 interne), qui ne produisent pas de `Finding` : `host_not_observed`, `port_not_open`, `host_recovered`, `scan_degraded` (observations) et `host_ports_initialized` (interne, ni affiché ni notifié). |

## 2. Interdits absolus, hérités d'ECC et réaffirmés

Aucun fichier de ce répertoire ne peut :

- installer quoi que ce soit (`pip`, `npm`, `npx`, `uv`, `curl | sh`, script d'install) ;
- exécuter un hook, charger un plugin, lancer un serveur MCP ;
- modifier la configuration OpenCode ou toute configuration d'outil ;
- lancer un service, un démon, une tâche planifiée, un minuteur ;
- effectuer une action Git mutante (commit, push, reset, checkout, stash, clean) ;
- lire, afficher, journaliser ou transmettre un secret, un jeton ou un identifiant ;
- lancer une action réseau spontanée ou un scan ;
- décider seul : accepter, rejeter, clore, prioriser ou modifier une décision verrouillée.

## 3. Séparation des rôles (routing architecture)

- Un composant de vérification **produit des constats**, il ne signe pas l'acceptation.
- L'implémenteur ne peut pas être le reviewer de sa propre livraison.
- La boucle de vérification est un outil du rôle « vérification » ; elle ne remplace ni
  la revue indépendante, ni la décision du propriétaire.
- Aucune auto-acceptation entre agents, aucun rapport non vérifié contre le code.

## 4. Preuve obligatoire

Tout constat doit être appuyé par une preuve reproductible : commande exacte, sortie
significative, code de sortie, ou référence `fichier:ligne`. Un constat sans preuve est
classé **non vérifié** et ne peut pas fonder une décision.

Vocabulaire imposé :

- **PASS / FAIL** : uniquement pour une commande réellement exécutée, avec sa preuve.
- **NOT PERFORMED** : contrôle prévu mais non exécuté (outil absent, accès manquant,
  hors périmètre autorisé). Ne vaut jamais PASS.
- **NOT APPLICABLE** : contrôle sans objet pour la tâche.

## 5. Contrôle d'impact documentaire

Toute livraison qui modifie un comportement doit signaler les documents SentinelX à
mettre à jour (`docs/IMPLEMENTATION-TRACKING.md`, README de module, spécifications).
La boucle de vérification se contente de **lister** cet impact ; elle ne modifie aucun
document.

## 6. Procédure de validation de référence

Les tests s'exécutent selon `docs/MASTER-REFERENCE.md` §11 :

```bash
TESTHOME=$(mktemp -d /tmp/sentinelx-test-XXXXXX)
cd $SENTINELX_REPO
HOME=$TESTHOME SENTINEL_TEST_EXECUTABLE=$SENTINELX_REPO/venv/bin/sentinel \
  bash -c "umask 022 && venv/bin/python -m pytest --tb=short -q"
git diff --check
git rev-parse HEAD
git status --porcelain=v1 | grep -v "^??"
```

Le `HOME` isolé et `umask 022` sont obligatoires : ils évitent de lire ou d'écrire un
coffre ou une configuration réelle de l'utilisateur pendant les tests.

## 7. Environnement réel constaté (contrainte de conception)

Le venv de SentinelX ne contient que `pytest`. `ruff`, `mypy`, `pylint`, `pyright` sont
absents et ne doivent pas être installés. La boucle adaptée en tient compte : ces
contrôles sont déclarés **NOT PERFORMED**, et la revue statique de diff prend le relais.

## 8. Portée de la conformité

La conformité porte sur le comportement prescrit par les fichiers de ce répertoire, pas
sur ECC lui-même. ECC reste un projet tiers : ses agents, hooks, plugins, serveurs MCP et
son installateur ne sont ni conformes ni approuvés pour SentinelX, et ne doivent pas être
introduits par la suite sans une revue dédiée.

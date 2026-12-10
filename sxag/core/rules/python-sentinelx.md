---
paths:
  - "**/*.py"
  - "**/*.pyi"
description: Règles Python propres à SentinelX — invariants §4, contrats Finding, typage, sécurité, tests ciblés, style réellement vérifiable.
license: MIT
metadata:
  origin: ECC
  origin_repository: https://github.com/affaan-m/ECC
  origin_commit: 4adeee6732a12d1540f49a4d50a38ce8c97f9a53
  origin_version: 2.2.3
  adapted_for: SentinelX
  adaptation_phase: L3
  source_files: rules/python/coding-style.md, rules/python/patterns.md, rules/python/security.md, rules/python/testing.md
---

# Règles Python — SentinelX

Ce document reprend l'intention de `rules/python/{coding-style,patterns,security,testing}.md`
d'ECC (MIT, © 2026 Affaan Mustafa) et la remplace par les règles réelles de SentinelX.
Il ne crée aucune règle nouvelle : il **rappelle** ce que `docs/MASTER-REFERENCE.md` §4 et
`SENTINELX-COMPLIANCE.md` imposent déjà.

En cas de divergence, `docs/MASTER-REFERENCE.md` prévaut. Ce fichier est un aide-mémoire de
revue, pas une source d'autorité.

## 1. Invariants non négociables

| # | Règle | Portée |
|---|---|---|
| 1 | Aucun `print()` dans les modules ; passer par `core/logger.py::display()` | CLI, scripts et tests exclus |
| 2 | `import sqlite3` uniquement dans `core/database.py` | y compris imports différés |
| 3 | Calcul de `risk_score` uniquement dans `core/risk_scorer.py` | aucune formule de score ailleurs |
| 4 | Confirmation `(y/n)` obligatoire avant toute action réseau active | jamais contournée par un flag implicite |
| 5 | Les modules scanners retournent `List[Finding]` | aucun type de retour alternatif, hors T23-B |
| 6 | Toutes les fonctions sont typées (paramètres et retour) | y compris méthodes privées significatives |
| 7 | Chaque module possède un README pédagogique en français | mis à jour avec le comportement |
| 8 | `Finding` est le contrat central | pas de duplication locale du type |

Exception verrouillée : T23-B définit cinq types sans `Finding` (4 observations + 1 interne) —
`host_not_observed`, `port_not_open`, `host_recovered`, `scan_degraded` (observations) et
`host_ports_initialized` (interne, ni affiché ni notifié). Les traiter comme des violations est
un faux positif : le constat ne porte que sur un module scanner ou un type qui prétend
remplacer `Finding`.

Une revue qui ne contrôle pas ces huit points n'est pas une revue SentinelX.

## 2. Typage

```python
# Attendu : paramètres et retour explicitement typés
def parse_nmap_report(path: Path) -> list[Finding]:
    ...
```

- Préférer `list[Finding]` / `dict[str, int]` (Python 3.11+) à `List`/`Dict` importés.
- `Any` est un aveu : l'utiliser seulement à une frontière de données non typées, et
  documenter pourquoi.
- Un `Optional` inutile est un bruit ; une absence d'`Optional` sur un retour qui peut être
  `None` est un défaut de contrat.
- `mypy` n'est **pas** installé dans le venv : le typage se contrôle par lecture du diff et
  la revue est déclarée `NOT PERFORMED` côté outil.

## 3. Contrats et structure

- Un scanner **produit** des `Finding` ; il ne décide pas, ne priorise pas, ne corrige pas.
- Toute remontée d'erreur dans un scanner est un `Finding` explicite ou une exception
  propagée — jamais un `return []` silencieux.
- Le pipeline du module (découverte → vérification → rapport) reste lisible : pas de logique
  métier dans les couches d'accès aux données.
- Un module ne parle à la base que par `core/database.py`.

## 4. Sécurité (CLI réseau Python)

### Sous-processus

```python
# Attendu : tableau d'arguments, pas de shell
subprocess.run(["nmap", "-oX", "-", target], check=True, capture_output=True, timeout=300)

# Interdit : composition de chaîne avec une entrée utilisateur
subprocess.run(f"nmap {target}", shell=True)
```

- `shell=True` et `os.system` exigent une justification écrite et une validation stricte de
  l'entrée ; par défaut, ils sont refusés.
- Toujours borner par `timeout` ; toujours lire `check`/`returncode`.
- Ne jamais transmettre un secret en argument de ligne de commande (visible dans `ps`).

### SQL

```python
# Attendu : paramètres liés
cursor.execute("SELECT id, title FROM findings WHERE target = ?", (target,))

# Interdit : f-string, `%`, `.format()` dans une requête
cursor.execute(f"SELECT * FROM findings WHERE target = '{target}'")
```

Un nom de table ou de colonne dynamique passe par une liste blanche, jamais par une
substitution de chaîne.

### Entrées non fiables

- Sorties nmap : parseur durci (entités externes et DTD désactivés), taille bornée.
- Chemins de rapports, d'exports et de coffre : normalisation, refus de `..`, racine
  autorisée vérifiée après résolution.
- Contenu de fichier lu : encodage explicite, erreurs gérées ; pas de `eval` sur un fichier
  de configuration.

### Secrets

- Aucun secret dans le code, un test, une fixture, un commentaire, un exemple de README.
- Aucun secret dans un log, un message d'exception, un rapport généré ou une ligne de
  commande.
- Le coffre n'est manipulé que par les commandes prévues, et jamais sous root (DEC-05).
- Un constat de revue désigne l'emplacement, jamais la valeur.

### Réseau

- Aucune action réseau sans confirmation `(y/n)` explicite de l'utilisateur.
- Aucun scan, aucune résolution DNS, aucun appel sortant déclenché par un simple import ou
  une initialisation de module.

## 5. Idiomes et sûreté d'exécution

```python
# Attendu
@dataclass(frozen=True)
class Target:
    host: str
    ports: tuple[int, ...] = ()

# À éviter
def scan(target, options=[]):   # défaut mutable partagé entre appels
    ...
```

- Structures immuables (`frozen=True`, `NamedTuple`) pour les valeurs qui traversent le
  pipeline.
- Gestionnaires de contexte pour tout fichier, socket, curseur, sous-processus.
- Exceptions spécifiques ; `except Exception` seulement avec journalisation et décision
  explicite.
- Concurrence : verrou explicite sur tout état partagé ; les exceptions des `Future` sont
  collectées, pas ignorées.
- `isinstance` plutôt que `type(x) == T` ; `is None` plutôt que `== None`.

## 6. Tests

- Cadre : `pytest`, déjà présent dans le venv.
- Politique : tests **ciblés** sur le périmètre du ticket ; la suite complète relève d'une
  exécution selon `docs/MASTER-REFERENCE.md` §11 (`HOME` isolé, `umask 022`).
- Aucun seuil de couverture chiffré n'est imposé par ce document ; une exigence de
  couverture doit venir du ticket.
- Ordre attendu : test rouge d'abord, puis implémentation minimale, puis refactorisation
  (voir `skills/tdd-workflow/SKILL.md`).
- Un test qui échoue ne se désactive pas, ne s'ignore pas et ne se réécrit pas pour passer.
- Les fixtures ne contiennent aucun secret réel ni chemin de coffre personnel.

## 7. Style réellement vérifiable

`black`, `isort`, `ruff` et `pylint` sont **absents** du venv et ne doivent pas être
installés. Le style se contrôle donc par lecture :

- longueur de ligne et espacement : constat **BASSE**, non bloquant ;
- ordre des imports : lisible, sans obligation d'outil ;
- `TODO`/`FIXME` : doit référencer un ticket ;
- docstring sur les fonctions publiques de module ;
- nommage explicite, pas d'ombre portée des noms intégrés.

Présenter un contrôle `ruff` ou `mypy` comme exécuté alors que l'outil est absent est une
falsification de preuve : c'est la faute la plus grave possible dans un rapport de revue.

## 8. Écarts assumés par rapport aux règles amont

| Règle ECC | Traitement SentinelX | Raison |
|---|---|---|
| `black` / `isort` obligatoires | Non exécutables ; style contrôlé par lecture | Outils absents, installation interdite |
| `bandit -r src/` | `NOT PERFORMED` | Outil absent |
| `pytest --cov` avec cible chiffrée | Politique de tests ciblés du ticket | Aucune politique de couverture écrite dans SentinelX |
| `dotenv` / variables d'environnement pour les secrets | Coffre du projet et commandes prévues | SentinelX a un coffre ; DEC-05 encadre son usage |
| Règles Django/FastAPI | Supprimées | Sans objet |
| Référence à la skill `python-patterns` d'ECC | Retirée | Aucune dépendance à un catalogue tiers |

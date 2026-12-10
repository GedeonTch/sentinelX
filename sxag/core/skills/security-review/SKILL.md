---
name: security-review
description: Checklist de revue de sécurité en lecture seule pour SentinelX — secrets, sous-processus, SQL, XML non fiable, chemins, coffre et permissions, confirmation réseau, rapports, journalisation, dépendances. Complète l'agent security-reviewer ; ne lance aucun scan et ne corrige rien.
license: MIT
metadata:
  origin: ECC
  origin_repository: https://github.com/affaan-m/ECC
  origin_commit: 4adeee6732a12d1540f49a4d50a38ce8c97f9a53
  origin_version: 2.2.3
  adapted_for: SentinelX
  adaptation_phase: L4
  source_file: skills/security-review/SKILL.md
---

# Revue de sécurité — checklist SentinelX

Dérivé de `skills/security-review/SKILL.md` d'ECC (MIT, © 2026 Affaan Mustafa). La forme
« motif interdit / motif attendu / vérification » est conservée ; le contenu est réécrit pour
un CLI Python d'audit réseau local et pour les règles de SentinelX.

## Préambule de conformité

`docs/MASTER-REFERENCE.md` et `AGENTS.md` priment sur ce fichier. Cette checklist **décrit**
des contrôles ; elle n'autorise aucune action. Aucune écriture, aucun scan, aucune
installation, aucun secret lu. Un constat est soumis à la décision du propriétaire.

## Quand l'utiliser

Sur invocation explicite, en accompagnement de `agents/security-reviewer.md`, lorsque le diff
touche l'une de ces surfaces :

- arguments et fichiers d'entrée ;
- exécution d'outils externes ;
- parsing de sorties (XML nmap, texte, JSON) ;
- coffre, credentials, keyring, permissions ;
- chemins de rapports, exports, cache ;
- couche réseau et confirmation `(y/n)` ;
- génération de rapport ;
- dépendances déclarées.

Elle ne se déclenche pas seule et ne remplace pas une revue indépendante.

## Comment l'utiliser

1. Se limiter au diff et au contexte immédiat (fichier entier, appelants, tests).
2. Pour chaque section touchée, appliquer la vérification associée.
3. Qualifier chaque constat : gravité, `fichier:ligne`, preuve, scénario.
4. Ne rien corriger ; remplir `templates/REVIEW-REPORT-TEMPLATE.md`.

Les commandes de vérification ci-dessous sont **en lecture seule** : `grep`, `git diff`,
`ls -l`, lecture de fichier. Aucun exécutable d'analyse n'est installé ni requis.

## 1. Secrets

**Interdit**

```python
API_KEY = "sk-..."                                  # secret en dur
logger.debug("auth=%s token=%s", user, token)       # secret journalisé
subprocess.run(["tool", "--key", api_key])          # secret en argv (visible dans ps)
open("fixtures/creds.json").read()                  # coffre recopié dans un test
```

**Attendu**

- Le secret ne quitte jamais le coffre ; il est résolu au dernier moment, en mémoire.
- Un log, un rapport et un message d'exception ne contiennent ni clé, ni jeton, ni contenu
  de coffre.
- Aucun secret dans une fixture, un exemple de README, un commentaire.
- Un constat de revue désigne l'emplacement, jamais la valeur.

**Vérification** (lecture seule)

```bash
git diff -U0 | grep -nEi '(api[_-]?key|secret|token|passwd|password|bearer|private[_-]?key)\s*[:=]' || echo "AUCUN MOTIF DANS LE DIFF"
git diff --name-only | grep -Ei '(\.env|cred|vault|secret|id_rsa|\.pem)' || echo "AUCUN FICHIER SENSIBLE DANS LE DIFF"
```

Un secret trouvé dans le diff est **compromis** : la rotation est une décision du
propriétaire, pas une action de l'agent.

## 2. Sous-processus

**Interdit**

```python
subprocess.run(f"nmap {target}", shell=True)
os.system("nmap " + target)
subprocess.run(["sh", "-c", user_command])
```

**Attendu**

```python
subprocess.run(
    ["nmap", "-oX", "-", "--", target],
    check=True,
    capture_output=True,
    text=True,
    timeout=300,
)
```

- Tableau d'arguments, `shell=False`, `--` devant une valeur non fiable.
- `timeout` systématique ; `check`/`returncode` lu et traité.
- Binaire résolu explicitement (`shutil.which`) et absence de binaire traitée.
- Sortie bornée avant parsing (taille maximale, troncature journalisée).

**Vérification**

```bash
git diff -U0 | grep -nE 'shell\s*=\s*True|os\.system|popen\(' || echo "AUCUN APPEL SHELL DANS LE DIFF"
```

## 3. Base de données

**Interdit**

```python
cursor.execute(f"SELECT * FROM findings WHERE target = '{target}'")
cursor.execute("SELECT * FROM " + table)
```

**Attendu**

```python
cursor.execute("SELECT id, title FROM findings WHERE target = ?", (target,))
```

- Paramètres liés partout, y compris `LIKE` et `IN`.
- Nom de table/colonne dynamique : liste blanche explicite.
- `import sqlite3` uniquement dans `core/database.py` (§4.2).
- Transactions et fermetures de curseur gérées.

**Vérification**

```bash
git diff -- '*.py' | grep -nE 'execute\(f"|execute\(".*"\s*\+' || echo "AUCUNE CONCATENATION SQL DANS LE DIFF"
```

## 4. Données non fiables (XML, JSON, texte)

**Interdit**

```python
tree = ET.parse(path)                    # entités externes possibles selon le parseur
data = yaml.load(stream)                 # sans SafeLoader
obj = pickle.loads(blob)                 # sur une entrée tierce
value = eval(config_line)                # configuration interprétée comme du code
```

**Attendu**

- Parseur XML durci : DTD et entités externes désactivés, taille d'entrée bornée.
- `yaml.safe_load`, `json.loads` avec validation de schéma, pas de `eval`.
- Toute donnée issue d'un outil externe est traitée comme non fiable, même produite
  localement : elle reflète la réponse d'une cible.

**Vérification**

```bash
git diff -U0 | grep -nE 'yaml\.load\(|pickle\.loads|eval\(|exec\(|ET\.parse|fromstring' || echo "AUCUN POINT DE DESERIALISATION DANS LE DIFF"
```

## 5. Chemins et traversée

**Interdit**

```python
out = Path("reports") / user_supplied_name
open(f"exports/{name}.json", "w")
```

**Attendu**

```python
base = (REPORTS_DIR).resolve()
candidate = (base / user_supplied_name).resolve()
if base not in candidate.parents:
    raise ValueError("chemin hors de la racine autorisée")
```

- Normalisation puis vérification d'appartenance à la racine autorisée.
- Refus explicite de `..`, des chemins absolus et des liens symboliques inattendus.
- Nom de fichier dérivé d'une entrée : caractères autorisés seulement.

**Vérification** : lire chaque construction de chemin du diff et vérifier la présence du
contrôle d'appartenance après résolution.

## 6. Coffre, permissions, privilèges

**Interdit**

- Lecture du coffre hors des commandes prévues.
- Fichier de coffre ou rapport de findings lisible par tous (`0o644`).
- Exécution des commandes `creds` sous root (contournement de DEC-05).
- Écriture dans un répertoire personnel hors périmètre.

**Attendu**

- Permissions restrictives sur le coffre et les exports sensibles (`0o600`, répertoire
  `0o700`), vérifiées à la création.
- Refus explicite et message clair si l'utilisateur est root pour l'une des trois commandes
  `creds` (DEC-05 ne couvre ni `scan`, ni `monitor`, ni les rapports, ni `cleanup`).
- Aucun secret écrit dans un fichier temporaire non protégé.

**Vérification**

```bash
git diff -U0 | grep -nE 'chmod|umask|0o6|0o7|geteuid|getuid' || echo "AUCUN CHANGEMENT DE PERMISSION OU DE PRIVILEGE DANS LE DIFF"
```

## 7. Réseau et confirmation

**Interdit**

- Scan, résolution, connexion déclenchés par un import ou une initialisation.
- Contournement de la confirmation `(y/n)` par un flag implicite, une variable
  d'environnement ou un mode « batch » non documenté.
- Action réseau dans un test, une fixture ou une commande de vérification.

**Attendu**

- Toute action réseau active est derrière une confirmation `(y/n)` explicite (§4.4).
- Le refus de l'utilisateur sort proprement, sans effet de bord.
- Les tests simulent l'outil réseau ; ils ne l'exécutent pas.

**Vérification** : lire le chemin d'appel réseau ajouté et remonter jusqu'à la confirmation ;
si la confirmation est absente ou facultative, le constat est CRITIQUE.

## 8. Rapports et templates

**Interdit**

```python
template = Template(user_controlled_string)
renderer = Environment(autoescape=False)
```

**Attendu**

- Templates issus uniquement des fichiers du projet, jamais d'une entrée utilisateur.
- Échappement actif pour tout contenu injecté (nom de cible, bannière, sortie d'outil).
- Contenu de rapport traité comme donnée : aucun `eval` de template, aucune inclusion
  dynamique de fichier arbitraire.

**Vérification**

```bash
git diff -U0 | grep -nE 'Template\(|autoescape|render\(' || echo "AUCUN CHANGEMENT DE TEMPLATE DANS LE DIFF"
```

## 9. Journalisation et messages d'erreur

**Interdit**

- Tracer un mot de passe, un jeton, une clé, un contenu de coffre, un chemin personnel.
- Renvoyer une trace complète à l'utilisateur avec variables locales.
- `print()` dans un module alors que `core/logger.py::display()` existe (§4.1).

**Attendu**

- Messages utiles sans donnée sensible ; identifiants tronqués si nécessaire.
- Erreur d'un outil externe journalisée sans ses arguments sensibles.

**Vérification**

```bash
git diff -U0 | grep -nE '(logger|display)\(.*(token|secret|password|key)' || echo "AUCUNE TRACE SENSIBLE DANS LE DIFF"
```

## 10. Dépendances

**Interdit**

- Ajout d'une dépendance sans justification et sans épinglage.
- Installation pour « vérifier » une vulnérabilité.

**Attendu**

- Toute nouvelle dépendance est justifiée dans le ticket, épinglée et évaluée par lecture de
  sa fiche et de son historique — sans installation.
- `pip-audit`, `safety`, `bandit` ne sont pas installés : le contrôle est **NOT PERFORMED**,
  avec la raison.

**Vérification**

```bash
git diff -- requirements.txt pyproject.toml | grep -nE '^\+[^+]' || echo "AUCUNE DEPENDANCE AJOUTEE"
```

## Contrôles déclarés non exécutés

| Contrôle | Statut | Raison |
|---|---|---|
| `bandit -r` | `NOT PERFORMED` | outil absent du venv, installation interdite |
| `pip-audit` / `safety` | `NOT PERFORMED` | absents, installation et réseau interdits |
| Analyse dynamique (fuzzing, exécution) | `NOT PERFORMED` | hors périmètre de la revue statique |
| Test d'intrusion, scan réel | `NOT PERFORMED` | interdit sans autorisation distincte du propriétaire |

## Faux positifs

- Empreinte SHA-256 comme somme de contrôle, non comme stockage de mot de passe.
- Clé publique ou empreinte SSH : ce n'est pas un secret.
- Valeur fictive évidente dans une fixture, sans chemin d'exploitation.
- `subprocess` à arguments constants, binaire résolu explicitement, sans entrée utilisateur.
- Chemin absolu dans un log local protégé.
- `random` sans usage de sécurité.

## Sortie attendue

Un tableau de constats conforme à `templates/REVIEW-REPORT-TEMPLATE.md`, avec pour chaque
ligne : gravité, `fichier:ligne`, preuve, scénario, garde-fou absent, action proposée. Puis
un verdict technique `CONFORME` / `CONFORME AVEC RÉSERVES` / `NON CONFORME`, accompagné de la
mention que la décision appartient au propriétaire.

## Écarts assumés par rapport à l'original ECC

| Élément de l'original | Traitement SentinelX | Raison |
|---|---|---|
| Exemples TypeScript, `zod`, DOMPurify, CSP, CSRF, JWT, RLS Supabase | Supprimés | Aucune surface web dans le produit |
| Blockchain / Solana | Supprimé | Hors périmètre |
| `npm audit`, `eslint-plugin-security` | Supprimés | Sans objet et interdits |
| Checklist OWASP générique | Remplacée par les surfaces réelles (sous-processus, XML, coffre, chemins, réseau) | Pertinence |
| Seuil « aucun CRITIQUE » comme métrique de succès | Remplacé par un verdict technique et des limites | Un agent ne certifie pas la sécurité |
| Activation automatique (« when to activate » implicite) | Invocation explicite seulement | Aucune auto-invocation |

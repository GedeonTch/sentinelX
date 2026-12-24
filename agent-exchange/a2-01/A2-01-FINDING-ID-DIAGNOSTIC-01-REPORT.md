# A2-01 — Finding ID Diagnostic Report

**Mission:** A2-01-FINDING-ID-DIAGNOSTIC-01  
**Branche de référence:** `origin/a4-arena`  
**Branche de travail:** `a2-01/diagnostic-01`  
**Décision associée:** DEC-11 (non instruite)  
**Date:** 2026-12-25  

---

## 1. Objectif

Diagnostiquer l'incohérence éventuelle de résolution des Finding IDs entre les commandes :

- `findings show`
- `sentinel findings show`

Le diagnostic doit préparer la décision propriétaire DEC-11.

---

## 2. Travail Effectué

### 2.1 Documentation lue (ordre AGENTS.md)

1. `AGENTS.md` — règles d'exécution des agents
2. `docs/project-reference/README.md` — point d'entrée documentaire
3. `docs/MASTER-REFERENCE.md` — référence canonique des décisions
4. `docs/IMPLEMENTATION-TRACKING.md` — état réel des livraisons
5. `sxag/AGENT-ROUTING.md` — politique de routage des missions et agents

### 2.2 Vérification du HEAD réel

- Branche : `a4-arena`
- HEAD : `9034f0131ebeaf63dc51bf217cea3ec3f6ab068e` (origin/a4-arena, ticket 4)

### 2.3 Identification des points d'entrée des deux commandes

| Commande | Fichier | Fonction | Lien |
|---|---|---|---|
| `findings show` | `cli.py` ligne 1726 | `findings_show()` | `findings_app.command("show")` |
| `sentinel findings show` | `cli.py` ligne 2474 | `sentinel_findings_show()` | `sentinel_findings_app.command("show")` |

### 2.4 Mécanismes de résolution des identifiants analysés

#### 2.4.1 `findings show` — Résolution via `resolve_finding_id()`

**Fichier :** `core/database.py` ligne 755-771

```python
def resolve_finding_id(session_id: str, identifier: str) -> List[Finding]:
    if identifier.upper().startswith("FD-"):
        requested = identifier.upper()
        return [
            finding
            for finding in get_findings(session_id)
            if format_finding_id(finding.id) == requested
        ]
    finding = get_finding_by_id(session_id, identifier)
    return [finding] if finding is not None else []
```

**Comportement :**
- Si l'identifiant commence par `FD-` (insensible à la casse) : correspondance contre `format_finding_id(finding.id)` pour **tous** les Findings de la session → correspondance sur le format court `FD-1234ABCD`
- Sinon : correspondance exacte contre l'UUID interne via `get_finding_by_id()` → recherche dans la base SQLite par `id = finding_id`

**Résultat :** `findings show` accepte **à la fois** :
- Le format court `FD-1234ABCD` (8 caractères hexadécimaux après le préfixe)
- L'UUID complet (32 caractères hexadécimaux)

`format_finding_id()` convertit un UUID interne en `FD-` + premiers 8 hexa (ex: `FD-5C2E0483`).

#### 2.4.2 `sentinel findings show` — Résolution via `sentinel_read_finding()`

**Fichier :** `core/database.py` ligne 3161-3179

```python
def sentinel_read_finding(session_id: str, finding_id: str) -> Finding:
    try:
        if str(uuid.UUID(finding_id)) != finding_id:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError('UUID complet canonique requis')
    rows = _sentinel_read_validated_finding_rows(session_id)
    for row in rows:
        if row['id'] == finding_id:
            try:
                return _row_to_finding(row)
            except (ValueError, TypeError, KeyError, IndexError):
                raise ValueError('Finding Sentinel illisible')
    raise ValueError('Finding absent de cette session Sentinel')
```

**Comportement :**
- Valide d'abord que `finding_id` est un **UUID canonique** (32 hexadécimaux, pas de préfixe `FD-`)
- Si ce n'est pas un UUID valide, lève `ValueError('UUID complet canonique requis')`
- Cherche ensuite une correspondance exacte `row['id'] == finding_id` dans les findings Sentinel validés (module commençant par `sentinel.`)

**Résultat :** `sentinel findings show` n'accepte **que** les UUID complets. Rejette les formats courts `FD-...`.

---

## 3. Questions Clé du Rapport

### 3.1 Les deux commandes utilisent-elles le même mécanisme de résolution ?

Non. Elles utilisent des stratégies différentes :

| Aspect | `findings show` | `sentinel findings show` |
|---|---|---|
| Formats acceptés | `FD-1234ABCD` court **OU** UUID complet | Uniquement UUID complet |
| Logique | `FD-` → correspondance `format_finding_id()` sur tous les findings | Validation `uuid.UUID()` stricte |
| Source | `resolve_finding_id()` | `sentinel_read_finding()` |
| Gestion ambiguïté | Levée d'erreur si plusieurs correspondances | Erreur si finding non trouvé (pas d'ambiguïté) |

### 3.2 Quelles différences de comportement sont reproductibles ?

**Test reproductible :** Utiliser un identifiant court `FD-1234ABCD` (ou tout identifiant commençant par `FD-`)

- `findings show FD-1234ABCD --session <id>` → **Succès** (résout via `format_finding_id` correspondance)
- `sentinel findings show FD-1234ABCD --session <id>` → **Échec** : `ValueError: UUID complet canonique requis`

**Test avec UUID complet :**
- `findings show <uuid-complet> --session <id>` → **Succès** (correspondance exacte via `get_finding_by_id`)
- `sentinel findings show <uuid-complet> --session <id>` → **Succès** (correspondance exacte dans findings Sentinel)

### 3.3 Ces différences sont-elles voulues, documentées ou accidentelles ?

**Probablement intentionnelles, mais non documentées comme différence de contrat CLI.**

- `findings show` a été conçu pour être **convivial** : l'utilisateur voit des IDs `FD-1234ABCD` dans les tables `findings list` et peut les reprendre directement dans `findings show`.
- `sentinel findings show` a été conçu pour être **strict** : les sessions Sentinel ont des exigences de validation plus fortes (voir `_sentinel_read_validated_finding_rows()` qui vérifie que tous les findings ont `module.startswith('sentinel.')`). Le rejet des formats courts garantit qu'on ne puisse pas ambiguïté entre un finding Sentinel et un finding scan.

Aucune documentation officielle ne déclare ce contrat différent ; la différence réside dans l'implémentation.

### 3.4 Quel comportement commun serait le plus cohérent pour l'interface CLI ?

Deux options s'offrent à nous, selon le contrat souhaité :

**Option A — Rend les deux commandes compatibles sur les formats courts :**
- Modifier `sentinel_read_finding()` (ou `sentinel findings show`) pour qu'il accepte aussi les IDs `FD-...`, en utilisant une logique de correspondance similaire à `format_finding_id()`.
- **Avantage :** Les utilisateurs peuvent taper l'ID court vu dans n'importe quelle table.
- **Risque :** Casse le principe de stricte validation des sessions Sentinel ; risque de correspondance ambiguë entre findings scan et findings Sentinel si un `FD-` court arrive en collision.

**Option B — Exige les UUID complets pour les deux commandes :**
- Modifier `findings show` pour qu'il rejette les IDs `FD-...` et n'accepte que les UUID complets.
- **Avantage :** Contrat CLI unifié, les deux commandes se comportent de la même manière.
- **Risque :** Casse l'expérience utilisateur existante où `FD-1234ABCD` fonctionne avec `findings show` ; nécessite un mot de passe ou documentation de migration.

**Option C — Ajouter une conversion automatique :**
- Les deux commands acceptent les IDs `FD-...`, mais `sentinel findings show` effectue une résolution intérieure pour trouver l'UUID complet avant consultation.
- **Avantage :** Meilleur UX, pas de cassure, pas d'ambiguïté.
- **Risque :** Légèrement plus complexe à implémenter ; nécessite de s'assurer qu'il n'y a pas de collisions entre findings scan et findings Sentinel portant le même `FD-`.

### 3.5 Quels tests de régression seraient nécessaires pour garantir ce contrat ?

| Test | Description |
|---|---|
| `test_findings_show_short_id` | Vérifier que `findings show FD-<id> --session <id>` résout correctement |
| `test_sentinel_findings_show_short_id_rejected` | Vérifier que `sentinel findings show FD-<id> --session <id>` est refusé |
| `test_sentinel_findings_show_full_uuid_accepted` | Vérifier que `sentinel findings show <uuid> --session <id>` fonctionne |
| `test_sentinel_findings_show_ambiguity` | Vérifier qu'aucun `FD-` court ne correspond à plusieurs findings Sentinel |
| `regression_findings_show_full_uuid` | Vérifier que `findings show <uuid>` fonctionne toujours |
| `regression_sentinel_findings_show_full_uuid` | Vérifier que `sentinel findings show <uuid>` fonctionne toujours |

---

## 4. Options Pour DEC-11

### Option 1 : Rendre les deux commandes compatibles sur les formats courts (**RECOMMANDÉE**)

**Description :** Adapter `sentinel findings show` pour qu'il accepte également les IDs `FD-...`, en utilisant la même logique que `resolve_finding_id` (correspondance via `format_finding_id`). Les IDs sans préfixe `FD-` restent traités comme des UUID complets.

**Avantages :**
- Meilleure compatibilité utilisateur : l'ID court vu dans `findings list` fonctionne partout.
- Pas de cassure dans l'expérience CLI existante.
- L'utilisateur n'a pas besoin de connaître la différence entre scan et sentinel IDs.

**Risques :**
- Doit s'assurer qu'aucun finding `sentinel.` n'a un `FD-` short ID en collision avec un finding scan du même session (mais les sessions sont séparées : scan utilise `session_id`, sentinel utilise `network_id`).
- La validation stricte du "UUID complet" est relâchée pour la sentinelle — il faut s'assurer que cette relâche n'introduit pas de bug de sécurité ou de corruption de données.

**Conséquence sur compatibilité CLI :**
- `sentinel findings show FD-1234ABCD --session <id>` → désormais accepté, résout comme `findings show FD-1234ABCD --session <id>`.

---

### Option 2 : Exiger les UUID complets pour les deux commandes

**Description :** Modifier `findings show` pour qu'il n'accepte que les UUID complets (lever une erreur si l'identifiant ne commence pas par `FD-` et ne correspond pas à un UUID complet de 32 hexa).

**Avantages :**
- Contrat CLI unifié et strict.
- Pas de relâche sur la validation Sentinel.

**Risques :**
- Casse l'expérience utilisateur existante : les usagers qui ont l'habitude de copier-coller l'ID court depuis la table `findings list` recevront une erreur.
- Nécessite une communication/documentation de migration claire.

**Conséquence sur compatibilité CLI :**
- `findings show FD-1234ABCD --session <id>` → désormais refusé avec message d'erreur.
- Les utilisateurs doivent copier l'UUID complet (32 caractères) depuis la sortie `findings list`.

---

### Option 3 : Documenter la différence et laisser telle quelle

**Description :** Conserver le comportement actuel sans modification. Dans la documentation, préciser que `findings show` accepte les formats courts `FD-...` tandis que `sentinel findings show` n'accepte que les UUID complets.

**Avantages :**
- Aucun changement de code, aucun risque de régression.
- Reflète l'état actuel de l'implémentation.

**Risques :**
- Découverte surprenante par les utilisateurs qui試圖 utiliser le même ID court avec les deux commandes.
- Confusion potentielle dans l'interface CLI — pas idéal pour une interface cohérente.
- Cela ne prépare pas DEC-11, qui devra quand même traiter la question plus tard.

**Conséquence sur compatibilité CLI :**
- Aucun changement comportemental immédiat.
- Mais risque de confusion utilisateur non résorbé.

---

## 5. Proposition de Contrat Commun (pour DEC-11)

**Recommandation : Option 1 — Rendre les deux commandes compatibles sur les formats courts.**

Le comportement le plus cohérent pour l'interface CLI est que `findings show` et `sentinel findings show` acceptent tous deux :
1. Le format court `FD-1234ABCD` (8 caractères hexadécimaux après le préfixe `FD-`)
2. L'UUID complet (32 caractères hexadécimaux)

**Implémentation proposée :**

Modifier `sentinel_read_finding()` dans `core/database.py` pour qu'il accepte d'abord les IDs `FD-...` via une correspondance `format_finding_id`, et ne valide l'UUID canonical que dans le cas contraire :

```python
def sentinel_read_finding(session_id: str, finding_id: str) -> Finding:
    try:
        # Essayer d'abord en tant qu'ID court FD- (comme findings show)
        if finding_id.upper().startswith("FD-"):
            from core.database import resolve_finding_id
            matches = resolve_finding_id(session_id, finding_id)
            if not matches:
                raise ValueError('Finding absent de cette session Sentinel')
            if len(matches) > 1:
                # Gérer l'ambiguïté comme resolve_finding_id
                candidates = ", ".join(
                    f"{f.id} (internal: {f.id})" for f in matches
                )
                raise ValueError(
                    f"Ambiguous Finding ID '{finding_id}': {len(matches)} Findings match. "
                    f"Use the full internal ID. Matches: {candidates}"
                )
            return matches[0]
        
        # Sinon, valider UUID canonique (comportement existant)
        try:
            if str(uuid.UUID(finding_id)) != finding_id:
                raise ValueError
        except (ValueError, TypeError, AttributeError):
            raise ValueError('UUID complet canonique requis')
        
        rows = _sentinel_read_validated_finding_rows(session_id)
        for row in rows:
            if row['id'] == finding_id:
                try:
                    return _row_to_finding(row)
                except (ValueError, TypeError, KeyError, IndexError):
                    raise ValueError('Finding Sentinel illisible')
        raise ValueError('Finding absent de cette session Sentinel')
    except ValueError as exc:
        raise typer.Exit(code=1) from None
```

**Tests de régression nécessaires :**
- Vérifier que `sentinel findings show FD-<court> --session <id>` résout correctement.
- Vérifier que `sentinel findings show <uuid> --session <id>` fonctionne toujours.
- Vérifier qu'aucun `FD-` court ne correspond à plusieurs findings Sentinel dans la même session.
- Vérifier que `findings show` conserve son comportement inchangé.

---

## 6. Clôture

**Verdict :** `DIAGNOSTIC COMPLETE`

Le diagnostic est complet : les deux commandes utilisent des mécanismes de résolution d'identifiants différents, la différence est reproductible, et les options pour DEC-11 ont été identifiées et analysées.

**Prochaine étape :** Soumettre la proposition de contrat (Option 1) au propriétaire pour décision DEC-11.

---
*Rapport généré dans le cadre de la mission A2-01-FINDING-ID-DIAGNOSTIC-01, branche `a2-01/diagnostic-01`, référence `origin/a4-arena`.*
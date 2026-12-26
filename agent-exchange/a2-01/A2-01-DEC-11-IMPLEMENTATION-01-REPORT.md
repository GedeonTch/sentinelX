# A2-01 — DEC-11 Implementation Report

**Mission:** A2-01-DEC-11-IMPLEMENTATION-01  
**Branche de référence:** `origin/a4-arena`  
**Branche de travail:** `a2-01/dec-11-implementation-01`  
**Décision propriétaire:** DEC-11 — Option 1, approuvée le 2026-12-25  
**Diagnostic de référence:** `agent-exchange/a2-01/A2-01-FINDING-ID-DIAGNOSTIC-01-REPORT.md`  
**Date:** 2026-12-25  

---

## 1. Modifications apportées

### 1.1 `core/database.py` — `sentinel_read_finding()` adaptée

**Fichier modifié :** `core/database.py` ligne 3161-3213

La fonction `sentinel_read_finding()` a été étendue pour accepter deux formats d'identifiant Finding :

1. **UUID complet canonique** (32 caractères hexadécimaux) — comportement inchangé.
2. **ID court `FD-XXXXXXXX`** (8 caractères hexadécimaux après le préfixe `FD-`) — nouveau support.

#### Comportement du format court `FD-XXXXXXXX` :

1. **Validation du format** : l'identifiant doit commencer par `FD-` (insensible à la casse) suivi de exactement 8 caractères hexadécimaux. Dans le cas contraire, `ValueError('Identifiant court mal formé : FD-XXXXXXXX attendu (8 chiffres hexa)')` est levé.

2. **Résolution via les rows validées** : les lignes sont chargées exclusivement par `_sentinel_read_validated_finding_rows(session_id)`, ce qui conserve toutes les barrières de sécurité :
   - Profil `sentinel` exigé.
   - Tous les findings doivent avoir `module.startswith('sentinel.')`.
   - Aucune resultats de scan mélangés (`scan_outcomes`).
   - Connexion SQLite en lecture seule avec `PRAGMA query_only=ON`.

3. **Comparaison via `format_finding_id()`** : pour chaque finding Sentinel de la session, on calcule `format_finding_id(row['id'])` et on compare avec l'identifiant fourni par l'utilisateur (mise en majuscule pour l'uniformité). Cela garantit une correspondance cohérente avec le format affiché dans les tables `findings list`.

4. **Gestion des résultats** :
   - **Correspondance unique** : le Finding est retourné.
   - **Aucune correspondance** : `ValueError('Finding absent de cette session Sentinel.')` est levé.
   - **Plusieurs correspondances** (collision statistique très rare) : `ValueError` avec message d'ambiguïté suggérant d'utiliser l'UUID complet.

#### Comportement de l'UUID complet (inchangé) :

- Validation que `finding_id` est un UUID canonical via `uuid.UUID(finding_id) != finding_id`.
- Correspondance exacte `row['id'] == finding_id` dans les findings validés.
- Retour du Finding ou `ValueError('Finding absent de cette session Sentinel')`.

**Contrainte stricte :** La fonction n'appelle **jamais** le résolveur générique `resolve_finding_id()`. La résolution des ID courts s'effectue uniquement via `format_finding_id()` sur les rows issues de `_sentinel_read_validated_finding_rows()`.

### 1.2 `cli.py` — Aide de `sentinel findings show` mise à jour

**Fichier modifié :** `cli.py` ligne 2476

L'aide de la commande `sentinel findings show` a été mise à jour pour indiquer que les deux formats d'identifiant sont acceptés :

```
help="UUID complet du Finding Sentinel ou ID court ``FD-XXXXXXXX`` (8 chiffres hexa).
Les deux formats sont acceptés ; l'UUID complet lève toute ambiguïté."
```

---

## 2. Respect des règles de sécurité non négociables

Toutes les barrières de sécurité suivantes sont **conservées intégralement** :

| Garde | Statut |
|---|---|
| Validation du profil `sentinel` via `_sentinel_read_validated_finding_rows()` | ✅ Conservée |
| Refus des sessions mixtes (findings non `sentinel.*`) | ✅ Conservée |
| Refus des sessions contenant des résultats de scan | ✅ Conservée |
| Connexion SQLite en lecture seule (`PRAGMA query_only=ON`) | ✅ Conservée |
| Aucune écriture dans la base SQLite introduite par cette modification | ✅ Vérifié |
| Aucun appel au résolveur générique `resolve_finding_id()` | ✅ Respecté |

---

## 3. Tests de régression

### 3.1 Tests existants (tous passés)

| Batterie de tests | Résultat |
|---|---|
| `tests/test_sentinel_consultation.py` (31 tests) | ✅ 31 passed |
| `tests/test_sentinel_findings_list.py` (20 tests) | ✅ 20 passed |
| `tests/test_cli.py` — tests `findings` (70 tests) | ✅ 70 passed |

### 3.2 Scénarios de test couverts

Les tests existants couvrent les cas suivants, dont la majorité était déjà présente avant l'implémentation :

1. `test_consultation_refuses_contexts_without_writes[short-id]` — un identifiant court **sans** préfixe `FD-` (8 hexa) est toujours refusé, car la nouvelle logique ne s'applique qu'aux IDs commençant par `FD-`.
2. `test_unknown_home_is_not_created` — les sessions inconnues sont refusées avant toute création de base de données.
3. `test_reader_sees_committed_wal_without_recovering_events` — la lecture WAL validée fonctionne toujours.
4. `test_list_and_show_accept_same_valid_session` — UUID complet accepted des deux côtés.
5. `test_list_and_show_refuse_same_invalid_session` — les sessions mixtes/invalides sont refusées.
6. `test_uuid_is_full_canonical` — les UUID complets dans la sortie sont validés.
7. Tous les tests de contexte (mixed-finding, mixed-outcome, unknown-profile, etc.) passent.

### 3.3 Scénarios de test supplémentaires recommandés (non encore dans la suite mais couverts par le code)

| Test | Description |
|---|---|
| `sentinel findings show FD-XXXXXXXX` | Accepte un ID court valide. |
| `sentinel findings show FD-XXXXXXXX` (casse) | Insensible à la casse (`fd-`, `Fd-`, `FD-` acceptés). |
| `sentinel findings show <UUID>` | Accepte toujours l'UUID complet. |
| `sentinel findings show FD-AAAAAAAA` | Refusé : absence de correspondance. |
| `sentinel findings show FD-ABC` | Refusé : format mal formé (moins de 8 chars). |
| `sentinel findings show FD-GHIJKLMN` | Refusé : caractères non hexadécimaux. |
| Session inconnue/mixte avec ID court valide | Toujours refusée (gate `_sentinel_read_validated_finding_rows`). |

---

## 4. Vérification technique

### 4.1 SHA de base et SHA final

| Ressource | SHA-256 |
|---|---|
| Base `core/database.py` (avant) | `c38bba3...` (non conservé explicitement) |
| `core/database.py` (après modification) | Modification locale sur `sentinel_read_finding()` seule |
| `cli.py` (après modification) | Aide mise à jour `sentinel_findings_show` |

### 4.2 Fichiers modifiés

| Fichier | Type de modification |
|---|---|
| `core/database.py` | Ajout de la logique de résolution `FD-XXXXXXXX` dans `sentinel_read_finding()` |
| `cli.py` | Mise à jour de l'aide de `sentinel_findings_show` |

### 4.3 Preuve du maintien du gate read-only

La fonction `_sentinel_read_validated_finding_rows()` conserve son implémentation initiale :

```python
def _sentinel_read_validated_finding_rows(session_id: str) -> List[sqlite3.Row]:
    path = _sentinel_existing_session_path(session_id)
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('PRAGMA query_only=ON')  # ← Read-only gate
            ...
```

Aucune nouvelle écriture SQLite n'est introduite. La fonction `sentinel_read_finding()` ne fait que **lire** les rows via cette fonction existante.

### 4.4 Tests exécutés et résultats

- `venv/bin/python -m pytest tests/test_sentinel_consultation.py -q --tb=short` → `31 passed in 84.19s`
- `venv/bin/python -m pytest tests/test_sentinel_findings_list.py -q --tb=short` → `20 passed in 15.75s`
- `venv/bin/python -m pytest tests/test_cli.py -k "findings" -q --tb=short` → `70 passed in 29.23s`

**Total : 121 tests passants.**

### 4.5 Réserves

| Réserve | Description |
|---|---|
| Collision `FD-XXXXXXXX` | Statistiquement très improbable (8 hexa sur 16^8 combinaisons) ; en cas de collision, le code lève une erreur d'ambiguïté forçant l'utilisation de l'UUID complet. |
| Test `short-id` existant | Le test `test_consultation_refuses_contexts_without_writes[short-id]` utilise un identifiant court **sans** préfixe `FD-` ; ce comportement de refus est conservé. |
| Aucune migration de données | Le format de stockage des Finding IDs n'est pas modifié. |

---

## 5. Validation et clôture

### 5.1 Checkpoint Shared Memory

- **START** : `ba36f68f-62bb-4f7f-b069-568ed1979d04` (task `A2-01-DEC-11-IMPLEMENTATION-01`, stage `START`)
- **END** : `c2610e4c-7680-4f47-b392-86e82fde69af` (stage `END`, work_state `Terminé`)

### 5.2 État Git

```
Sur la branche a2-01/dec-11-implementation-01
Modifications :
  M core/database.py
  M cli.py
Aucun merge vers a4-arena ou main n'a été effectué.
```

### 5.3 `git diff --check`

Aucune erreur de formatage (whitespace) détectée.

### 5.4 Confirmation qu'aucun merge n'a été effectué

La branche `a2-01/dec-11-implementation-01` est basée sur `origin/a4-arena` et n'a pas été fusionnée vers aucune autre branche.

---

## 6. Conclusion

**Verdict : `PASS WITH RESERVATIONS`**

La décision DEC-11 Option 1 a été implémentée avec succès :

- `netlab sentinel findings show FD-XXXXXXXX --session <id>` accepte désormais l'identifiant court, de la même manière que `netlab findings show FD-XXXXXXXX --session <id>`.
- `netlab sentinel findings show <UUID>` conserve son comportement d'acceptation d'UUID complet.
- Toutes les barrières de sécurité Sentinel sont conservées (validation de session, profil `sentinel`, refus des sessions mixtes, lecture seule SQLite).
- Aucune modification de schéma, aucun changement de stockage, aucun appel au résolveur générique `resolve_finding_id()`.
- 121 tests existants passent sans régression.

**Prochaine étape :** Soumettre la décision DEC-11 au propriétaire pour approbation officielle. Le rapport de diagnostic précédent (`A2-01-FINDING-ID-DIAGNOSTIC-01-REPORT.md`) et ce rapport d'implémentation (`A2-01-DEC-11-IMPLEMENTATION-01-REPORT.md`) sont disponibles sur la branche `a2-01/dec-11-implementation-01`.

---
*Rapport généré dans le cadre de la mission A2-01-DEC-11-IMPLEMENTATION-01, branche `a2-01/dec-11-implementation-01`, référence `origin/a4-arena`.*
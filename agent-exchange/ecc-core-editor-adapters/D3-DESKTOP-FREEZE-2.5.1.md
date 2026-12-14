# D3-DESKTOP-FREEZE-2.5.1.md — Gel du tuple D3 OpenCode Desktop 2.5.1

**Statut :** `GELÉE — décision propriétaire 2026-12-14`
**Agent rédacteur :** Kiro (modèle Auto — identité non certifiable : `NOT ESTABLISHED`)
**Date de gel :** 2026-12-14
**Branche :** `sxag/migration-2026-12-11`

---

## 1. Décisions propriétaire enregistrées (2026-12-14)

Les décisions suivantes ont été approuvées explicitement par le propriétaire le **14 décembre 2026** :

| Décision | Valeur gelée |
|---|---|
| `runtime_id` | `opencode-desktop-2.5.1` |
| `adapter_id` | `opencode-desktop` |
| Périmètre D3 | Linux, architecture OpenCode Desktop/Electron, backend Desktop actif, permissions effectivement mesurées sur cette version |
| NV-06 (`instructions[]` pour `python-sentinelx.md`) | Hors périmètre D3 — reporté en Lot 5 P1 |
| V-05 (`agents{}.source` NOT SUPPORTED) | Échec circonscrit — ne bloque pas le gel D3 ; conserver FAIL tel quel |

> **Règle d'autorité :** Ces décisions sont closes. Elles ne peuvent être remises en question sans autorisation explicite du propriétaire. `activation_authorization_ref` reste `null` — aucune activation du pilote ou en production.

---

## 2. Tuple D3 gelé — OpenCode Desktop 2.5.1

Le tuple ci-dessous est fondé sur les preuves P0 établies dans :
- **Source des preuves :** `.agents/tasks/lot5-p0-tuple-revalidation-2.5.1.md` (rapport P0 du 2026-12-14)
- Les preuves détaillées (commandes, sorties brutes, comparaisons) **ne sont pas dupliquées ici**. Ce document référence le rapport P0 par son chemin dans le dépôt.

### 2.1 Tuple RunResult

| Champ | Valeur gelée | Statut de preuve |
|---|---|---|
| `os` | Linux Mint 22.1 (Xia), base Ubuntu 24.04 noble, kernel 7.0.0-43-generic, x86_64 | `PROVEN` |
| `runtime` | OpenCode Desktop 2.5.1 (dpkg `opencode` 2.5.1, `service.json` 2.5.1, crashpad `_version=2.5.1`, CLI `--version` → `opencode v2.5.1`) | `PROVEN` |
| `interface` | Application Electron 44.9.1, x86_64 ; backend service 2.5.1 sur `127.0.0.1:49374` (`opencode-cli serve --service`) | `PROVEN` |
| `core_release_id` | Figé par D5 au Lot 1 — inchangé | `PROVEN` (inchangé) |
| `adapter_release_id` | Non applicable — produit au Lot 5 | `NOT APPLICABLE` |
| `permissions` | Agent `build` : 7 règles (voir §2.2) ; surcharge de session `browser:allow` OBSERVED ; 0 approbation durable PROVEN | `PROVEN` (règles) |

### 2.2 Permissions agent `build` — 7 règles effectives (mesurées par `opencode debug agents`)

```
*:*=allow
read:*.env=ask
read:*.env.*=ask
read:*.env.example=allow
question:*=allow
browser:*=deny
skill:browser=deny
```

**Identiques aux 7 règles mesurées en 2.4.5.** Source : `opencode debug agents --server http://127.0.0.1:49374` avec CLI 2.5.1 (`~/.config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli`).

### 2.3 Métadonnées détaillées

| Composant | Valeur | Statut |
|---|---|---|
| Paquet dpkg `opencode` | `2.5.1` amd64, `/opt/OpenCode/` | `PROVEN` |
| Application Desktop (binaire) | `/opt/OpenCode/ai.opencode`, PID 235714, démarré à 10:47 | `PROVEN` |
| Annotation crashpad `_version` | `2.5.1` | `PROVEN` |
| Electron | `44.9.1` (annotation crashpad `ver=44.9.1`) | `PROVEN` |
| Service backend Desktop | `/home/anonymous/.config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli serve --service` | `PROVEN` |
| `/proc/230186/exe` | → `~/.config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli` | `PROVEN` |
| `service.json` version | `2.5.1`, PID 230186, `http://127.0.0.1:49374` | `PROVEN` |
| CLI Desktop 2.5.1 (`--version`) | `opencode v2.5.1` | `PROVEN` |
| CLI hérité (`~/.opencode/bin/opencode`) | `opencode v2.4.5` (binaire non mis à jour — coexistence hétérogène) | `PROVEN` |
| OS | Linux Mint 22.1 (Xia), base Ubuntu 24.04 noble | `PROVEN` |
| Kernel | `7.0.0-43-generic`, x86_64 | `PROVEN` |
| Surcharge de session browser | `browser:*=allow`, `skill:browser=allow` OBSERVED dans 2 sessions 2.5.1 récentes | `OBSERVED` (non testée pour précédence) |
| Approbations durables | 0 ligne (table `permission`) | `PROVEN` |
| `adapter_release_id` | Non applicable — Lot 5 | `NOT APPLICABLE` |
| `activation_authorization_ref` | `null` | — |

### 2.4 Tableau PASS / FAIL des vérifications P0

| ID | Vérification | Résultat |
|---|---|---|
| V-01 | Version réelle du backend Desktop = 2.5.1 | **PASS** |
| V-02 | Schéma config 2.5.1 : `instructions`, `agents`, `skills`, `permissions`, `policies` présents | **PASS** |
| V-03 | Permissions effectives agent `build` sous Desktop 2.5.1 | **PASS** |
| V-04 | AGENTS.md chargé dans les sessions Desktop actives (2004 chars, non tronqué) | **PASS** |
| V-05 | Propriété `source` dans `agents{}` | **FAIL** — `source` absente du schéma (`Config.AgentEncoded`, `additionalProperties: false`). Échec circonscrit, ne bloque pas D3. |

> **V-05 reste FAIL.** Cette valeur ne doit pas être transformée en PASS. L'absence de `source` dans `agents{}` est un fait établi (`PROVEN`). Son impact est limité à la stratégie d'injection des agents Core au Lot 5.

---

## 3. Identifiants gelés

```
runtime_id  : opencode-desktop-2.5.1
adapter_id  : opencode-desktop
```

Ces identifiants sont clos. Toute révision requiert une décision propriétaire explicite.

---

## 4. Points reportés en Lot 5 P1

Les points suivants sont explicitement hors périmètre D3 et reportés en Lot 5 P1 :

| Point | Description | Référence |
|---|---|---|
| Mécanisme de chargement des composants Core via `instructions[]` | Vérifier l'effet réel de `instructions[]` pour chaque composant Core ; portée et absence de troncature pour `python-sentinelx.md` | NV-06 (rapport P0 §5) |
| Alternative à `agents{}.source` | Tester si `system: string` accepte un chemin de fichier dans `agents{}` ; si non, définir la stratégie proxy (fichiers `.opencode/agents/<name>.md` sans duplication du contenu Core — invariant INV-2) | V-05 (§1.5 du rapport P0) |
| Portée et éventuelle troncature de `instructions[]` pour `python-sentinelx.md` | La clé `instructions` n'a pas été testée pour la portée réelle et l'absence de troncature sur Desktop 2.5.1 | NV-06 |

Ces points sont bloquants pour le Lot 5 P2 (mapping des 15 composants Core) mais n'étaient pas bloquants pour le gel de D3 selon les exigences normatives ECC (C8 §3.2).

---

## 5. Ce qui reste hors périmètre

- `activation_authorization_ref` : `null` — aucune activation du pilote ou en production
- Tests fonctionnels C01–C12, R01–R06 : hors périmètre D3, requis pour le Lot 4B
- Enforcement des permissions (NT-01, NT-02) : non testé, requis pour C02/C03/C04, non requis pour D3
- NV-04 (précédence surcharge de session `browser`) : OBSERVED, non testé ; requis pour C10/C11, non requis pour D3
- NV-05 (single-instance Desktop) : non testé, requis pour C12, non requis pour D3
- Développement Lot 5 : non autorisé par ce document
- `sxag/adapters/` : n'existe pas encore — créé au Lot 5 après autorisation propriétaire

---

## 6. Références documentaires

| Document | Rôle |
|---|---|
| `.agents/tasks/lot5-p0-tuple-revalidation-2.5.1.md` | Rapport P0 — preuves détaillées, commandes exécutées, sorties brutes |
| `.agents/tasks/lot5-opencode-desktop-reconnaissance.md` | Rapport de reconnaissance initial (DeepSeek, 2026-12-14) |
| `agent-exchange/ecc-core-editor-adapters/LOT-5-DESKTOP-RECONCILIATION-KIRO-ADDENDUM.md` | Réconciliation documentaire antérieure (Desktop 2.4.5) |
| `agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-VERIFICATION-DEEPSEEK.md` | Vérification D3 initiale (Desktop 2.4.5) — invalidée par la mise à jour vers 2.5.1 |
| `docs/MASTER-REFERENCE.md` §5 | Décisions verrouillées — entrée D3 ajoutée |
| `docs/IMPLEMENTATION-TRACKING.md` | Suivi opérationnel — section D3 ajoutée |

---

*Gel D3 — décision propriétaire 2026-12-14. Rédigé par Kiro dans `sxag/migration-2026-12-11`.*

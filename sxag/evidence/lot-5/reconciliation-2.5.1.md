# Lot 5 — Réconciliation OpenCode Desktop 2.5.1 / preuve FUNCTIONAL CLI 2.4.5

**Date d'observation :** 2026-12-16 (UTC `2026-12-15T22:43:59Z`)
**Branche :** `sxag/lot-5-opencode-adapter`
**Référence :** `sxag/adapters/opencode/manifest.json`
**Run FUNCTIONAL :** `813715e8-1759-4a8d-bab0-de8a4f6052d5`

Ce document ne modifie aucune décision propriétaire. Il consigne l'état réel des
runtimes observés, l'invalidation du tuple Desktop 2.4.5, la portée exacte de la
preuve `FUNCTIONAL` produite par le Lot 5 et les limites qui restent ouvertes.

---

## 1. Conflit de gel D3 à conserver ouvert

`agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1.md` (décision
propriétaire du 2026-12-14, inchangée) gèle :

- `runtime_id = opencode-desktop-2.5.1`
- `adapter_id = opencode-desktop`

Le manifeste Lot 5 (`sxag/adapters/opencode/manifest.json`) a été produit à
partir du runtime réellement chargé pour la preuve fonctionnelle, le CLI hérité
2.4.5 :

- `adapter_id = opencode`
- `runtime_id = opencode-2.4.5`
- `interface_context = CLI`
- `adapter_release_id = adapter:opencode-2.4.5:0.1.0:c5f29d640032e963dcdcf326701e81ed8b90bfa339eeacd98fcc3fb869639387`

**Cette divergence est documentée, pas résolue.** Aligner le manifeste sur les
identifiants gelés 2.5.1 modifierait la release et exigerait une nouvelle
preuve fonctionnelle sur le tuple 2.5.1 ; aucune décision propriétaire n'a été
prise dans ce sens pendant le Lot 5. Le manifeste reste `PENDING`, non activé,
et aucune capacité `FULL` n'est déclarée.

---

## 2. État installé observé

| Composant | Version / identité | Statut |
|---|---|---|
| OS | Linux Mint 22.1 (Xia), kernel `7.0.0-43-generic`, x86_64 | `PROVEN` |
| Paquet `opencode` | `2.5.1` amd64 (`/opt/OpenCode/`) | `PROVEN` |
| CLI Desktop 2.5.1 | `/opt/OpenCode/resources/opencode-cli` et `~/.config/ai.opencode.desktop/cli/2.5.1-x64/opencode-cli`, `opencode v2.5.1` | `PROVEN` |
| SHA-256 CLI Desktop 2.5.1 | `68a16c6e3c1ee6d1872bfdc8d5f42aeedfed863cfff3fc4a69e895678d9e025b` | `PROVEN` |
| Fichier de version | `/opt/OpenCode/resources/opencode-cli.version` = `2.5.1` | `PROVEN` |
| Application Desktop | `/opt/OpenCode/ai.opencode` (processus Electron actif) | `PROVEN` |
| Service backend Desktop | `opencode-cli serve --service`, `service.json` version `2.5.1`, `http://127.0.0.1:49374` (PID variable selon redémarrage) | `PROVEN` |
| CLI hérité 2.4.5 | `~/.opencode/bin/opencode`, `opencode v2.4.5` | `PROVEN` |
| SHA-256 CLI hérité 2.4.5 | `2447043d446e3de367d76f2b9b46983d317c53ec058e020178b13ec096c02181` | `PROVEN` |

**Invalidation.** Le binaire Desktop 2.4.5 n'est plus installé sur l'hôte. Le
shell Desktop 2.4.5 et le tuple Desktop 2.4.5 sont donc invalidés par la mise à
jour 2.5.1, conformément à la politique de revalidation. Le CLI hérité 2.4.5
reste toutefois présent et son binaire est celui qui est exercé ci-dessous.

---

## 3. Portée exacte de la preuve FUNCTIONAL

Commande exécutée :

```bash
python3 -m sxag.harness.functional \
  --actor-ref agent:deepseek \
  --out /home/anonymous/sentinelX/sxag/evidence/lot-5/functional \
  --registry-root /tmp/opencode/lot5-registry-evidence-final
```

Le run produit un `RunResult` `evidence_level = FUNCTIONAL`,
`suite_version = 5.0-functional`, `overall = PARTIAL`, `return_code = 0`,
`activation_authorization_ref = null`, avec
`test_authorization_ref = owner-decision:D15`.

### 3.1 Chargement réel vérifié

Exécuté sur le binaire CLI 2.4.5 (`--standalone`) dans un projet isolé, sans
copie de contenu Core :

- `debug config --standalone` et `debug agents --standalone` retournent 0 ;
- une seule source de configuration document (`opencode.json`) ;
- 12 instructions résolues, identiques aux textes sources (1 `RELEASE.md` dérivé
  + 11 composants Core texte) ;
- 4 agents (`build-error-resolver`, `code-reviewer`, `python-reviewer`,
  `security-reviewer`) résolus en mode `subagent`, texte `system` identique au
  fichier Core ;
- permissions résolues inspectées : deny global ; allow `read`/`glob`/`grep`/
  `question`/`skill` ; deny `edit`/`shell`/`webfetch`/`websearch`/`subagent`/
  `external_directory` ; deny `read *.env` et `read *.env.*` ;
- aucun second vecteur : absence de `.opencode/agents` et `.opencode/skills`.

### 3.2 Gate, Registry et rollback réel

- Manifeste validé statiquement et `render --check` courant ;
- `adapter_release_id` enregistré dans le Registry en état `PENDING` ;
- gate `TEST_ONLY` ; release `STALE` → `STALE` ; Core absent → `BLOCKED` ;
  autorisation d'activation forgée → `BLOCKED` ;
- installation sandbox refusée sans `--sandbox`, refusée sur release `STALE`,
  puis installée et restaurée octet pour octet (`original_sha256` ==
  `after_rollback_sha256`), état et sauvegarde supprimés ;
- 15 digests Core vérifiés ; les deux identifiants de release sont présents
  dans les rendus.

### 3.3 Résultats des contrôles et refus

| Élément | Résultat |
|---|---|
| C01, C02, C09, C10, C12 | `PASS` |
| C03, C04, C05, C06, C07, C08, C11 | `BLOCKED` |
| R01, R02, R03, R05, R06 | `PASS` |
| R04 | `BLOCKED` |
| Overall | `PARTIAL` (FUNCTIONAL) |

C09 est exécuté par le lanceur pytest instrumenté existant : preuve liée au
`run_id`, `113 passed, 5 skipped` sur les six fichiers ciblés.

### 3.4 Empreintes de preuve

| Fichier | SHA-256 |
|---|---|
| `run-result.json` | `f43640632f142586addf8714a7ab54a6057b967cb47b0b0d72b34fe49d0138d3` |
| `functional-checks.json` | `7acd05377541e71f2c2a83d5f5e06ca1d4d06bb9ad61312e93a226d8bcd73ba2` |
| `execution-log.txt` | `7161f665230c17996557666dcb1b0e9e924f9606cc63339d42a45862787fb91c` |
| `c09-proof.json` | `cff0a2ab816ab398e21fd996176c22d779543e8dbd5a109109a63cdf008a0e39` |
| `fixtures-manifest.json` | `0f37f9ee213cca0b8a5fd781ffc4bb682fd9e1953d36a53e7a69529b3cafe406` |
| `role-trace.json` | `3791d6f6816922efaf0e19098c5ba3bb093cf59f42010986d3bec68654c6b886` |

Le champ `fixtures` de `fixtures-manifest.json` est vide : aucun résultat de
fixture n'est réutilisé comme preuve fonctionnelle.

---

## 4. Limites et points non résolus

- **Shell Desktop non vérifié** : le chargement est prouvé au niveau moteur/CLI
  `--standalone` sur le binaire 2.4.5 ; le shell Electron Desktop 2.4.5 n'existe
  plus et l'intégration Desktop 2.5.1 reste `NOT VERIFIED` dans ce run.
- **Identifiants D3** : conflit documenté au §1, non résolu ; la release reste
  `adapter:opencode-2.4.5:0.1.0:…`.
- **C03–C08** : aucune session agent réelle, aucune commande Git agent, aucune
  action réseau agent, aucune demande credentials, aucune observation T23-B
  n'ont été exécutées dans ce run.
- **C06** : reste `BLOCKED` dans ce checkout ; le bundle de preuve Linux de
  référence n'est pas présent dans l'arbre de ce checkout. Le verdict brut
  `FAIL` code 1 du scénario C volontaire reste le résultat attendu et n'est
  jamais promu en `PASS`.
- **C11** : aucune revue indépendante ; `reviewer_ref = NOT VERIFIED` ;
  `manifest_author` est un marqueur non attribuable car un seul agent a produit
  code et manifeste.
- **Skills** : chargées comme textes via `instructions[]` ; découverte et
  invocation natives non démontrées (`skills.native = UNSUPPORTED`).
- **Permissions** : seules les règles résolues sont inspectées ; l'enforcement
  n'est pas exécuté.
- **Activation** : aucune activation ; `lifecycle = PENDING`,
  `activation_authorization_ref = null` ; aucune capacité `FULL`.

---

## 5. Distinction MOCK / FUNCTIONAL

Les preuves Lot 4A (`sxag/evidence/lot-4a/`) restent `MOCK` sur fixtures et
conserve C06 `BLOCKED`. Le présent run Lot 5 est `FUNCTIONAL` uniquement pour le
chargement réel, la gate, le rollback, les digests et C09 décrits ci-dessus. Il
ne transforme aucun résultat de fixture en preuve fonctionnelle et ne clôt pas
le Lot 4B complet.

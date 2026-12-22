# D3-DESKTOP-FREEZE-2.5.1-ADDENDUM-2026-12-22.md — Avenant propriétaire au gel D3

**Statut :** `ADDENDUM PROPRIÉTAIRE — décision du 2026-12-22 (mission SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02)`
**Document gelé d'origine :** `agent-exchange/ecc-core-editor-adapters/D3-DESKTOP-FREEZE-2.5.1.md` — **inchangé, immuable**
**Portée :** révision de la dépendance de version du contrat D3 ; aucune activation de l'adapter, aucune modification des permissions, aucune réécriture des preuves historiques.

---

## 1. Décision propriétaire

Le gel historique `D3-DESKTOP-FREEZE-2.5.1.md` reste la trace de la décision du 2026-12-14 et n'est pas modifié.
L'addendum enregistre la décision propriétaire autorisant la révision suivante, dans le cadre de la mission
`SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02` :

| Élément | Décision révisée |
|---|---|
| `runtime_id` D3 courant | `opencode-desktop` (identifiant stable, sans numéro de version) |
| `opencode-desktop-2.5.1` | Conservé uniquement comme identifiant historique dans les preuves et manifestes d'époque |
| Contrat de compatibilité | Contrat fonctionnel du backend OpenCode Desktop actif : identité service/API/PID cohérente, API locale authentifiée, chargement réel du projet et des composants, permissions effectives non élargies, appels fonctionnels réels |
| Versions observées | Versions observées du service Desktop, de l'API et du CLI, et empreinte SHA-256 du CLI, enregistrées dans chaque tuple de RunResult ; aucune égalité de version entre service, API, CLI ou interface Electron n'est présupposée ni revendiquée |
| Refus | Blocage uniquement sur incompatibilité prouvée ou contrat non observable ; jamais sur le seul numéro de version |
| Permissions | Inchangées : deny global, édition limitée au workspace, allowlist shell exacte, lecture seule des spécialistes, aucun élargissement |
| Preuves historiques | `sxag/evidence/lot-5/desktop-2.5.1/` reste intact et lié à ses identifiants de release historiques |
| Nouvelles preuves | Produites dans un arbre distinct `sxag/evidence/lot-5/opencode-desktop/`, avec versions et empreintes réelles du backend actif |
| Activation | `activation_authorization_ref` reste `null` ; la gate Lot 6 et une autorisation propriétaire explicite ultérieure restent requises |

---

## 2. Constat du backend actif au 2026-12-22

Constat en lecture seule, sans installation, désinstallation, rétrogradation ni modification d'OpenCode :

- paquet `opencode` `2.6.6`, `/usr/share/opencode/opencode-cli.version` = `2.6.6` ;
- `service.json` : version `2.6.6`, service loopback `http://127.0.0.1:49374`, PID `3438` ;
- `/api/info` : version `2.6.6`, PID `3438` (identité cohérente avec `service.json`) ;
- CLI cohérent avec le backend observé :
  `/home/anonymous/.local/share/rune-opencode.stable/cli/2.6.6-x64-5328c4344c27/opencode-cli`,
  `--version` = `opencode v2.6.6`,
  SHA-256 `5328c4344c275168580a3c44657079ecfa4edd5d63602cf98acd3aec76463134` ;
- le CLI Desktop historique `2.5.1` (`opencode v2.5.1`) et le CLI hérité `2.4.5` restent présents sur disque mais ne sont
  pas considérés comme cohérents par défaut ; la compatibilité est démontrée par les appels fonctionnels réels du harnais.

Ces versions sont des observations datées ; elles ne sont pas figées dans le contrat. Chaque run réel les réenregistre
dans son propre tuple avec l'empreinte du CLI.

---

## 3. Conséquences pour les documents et artefacts

- `sxag/adapters/opencode/manifest.json` déclare `runtime_id = opencode-desktop` et un `adapter_release_id` recalculé ;
- les rendus `rendered/opencode.json.derived` et `rendered/RELEASE.md` sont régénérés et vérifiés par
  `opencode_adapter render --check` ;
- le harnais (`desktop.py`, `functional.py`, `operational.py`, `native_skills.py`, `task_router.py`) ne code plus en dur
  de chemin CLI, de port ni de version `2.5.1` ; il découvre un CLI fonctionnellement cohérent et enregistre les versions
  observées ;
- les tests version-neutres vérifient l'identité, le tuple, le manifeste et l'absence d'élargissement des permissions ;
- la gate Lot 6 exige un RunResult immuable dont `overall` est cohérent avec ses lignes brutes, et dont le résultat
  effectif devient `PASS` uniquement après vérification externe des preuves C06 et C11 `PASS`.

---

## 4. Ce qui n'est pas modifié

- `D3-DESKTOP-FREEZE-2.5.1.md` (gel historique du 2026-12-14) ;
- les preuves, RunResults, attestations et identifiants de release historiques ;
- les permissions et allowlists de l'adapter ;
- `activation_authorization_ref` (reste `null`) et le statut `PENDING` du manifeste ;
- `main` et l'historique Git (aucune réécriture).

---

*Avenant propriétaire du 2026-12-22 — mission `SXAG-FINAL-UNBLOCK-AND-ACTIVATION-02`.*

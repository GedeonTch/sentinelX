# Procedure de rollback — adapter OpenCode

Cette procedure couvre deux modes stricts :

- l'installation de **test** en sandbox (`--sandbox`), reservee aux projets
  isoles ;
- l'installation **operationnelle fusionnee** dans un projet reel, uniquement
  avec une autorisation d'installation explicite
  (`--install-authorization-ref`), distincte de l'activation.

Elle n'autorise aucune activation en production et ne remplace pas la Gate du
Lot 6. `activation_authorization_ref` reste `null` dans les deux modes.

## Principes

- Une seule cible explicite, un seul fichier `opencode.json`.
- Sauvegarde de l'octet original avant remplacement, dans un fichier prive
  `0600`.
- Etat d'installation separe, `<cible>.sxag-install.json`, contenant le
  SHA-256 original, le SHA-256 installe, la sauvegarde, l'identifiant de
  release, le mode (`SANDBOX_ONLY` ou `OPERATIONAL_MERGE`) et, en mode
  operationnel, l'autorisation d'installation distincte de l'activation.
- En mode operationnel, la cible existante doit etre un objet JSON UTF-8
  valide. Le rendu derive y est fusionne de maniere deterministe : `$schema`,
  `automations`, `agents.sx-automation`, les autres cles/agents et les regles
  etrangeres sont preserves ; les entrees derivees absentes de `skills` et
  `instructions` sont ajoutees sans doublon ; les regles derivees de
  `permissions` sont ajoutees apres les regles existantes (politique shell
  `allow`/`ask`/`deny` incluse, ordre last-match-wins preserve) ; les quatre agents
  specialistes sont ajoutes et une collision avec un agent existant de
  definition differente est refusee ; `_sxag` reflete le rendu courant.
- Aucune suppression silencieuse, aucun `git add -A`, aucun `git reset`.
- Le rollback refuse une cible modifiee depuis l'installation.

## Installation de test

1. Verifier la gate :

   ```bash
   python3 -m sxag.tools.opencode_adapter gate --registry-root "$REGISTRY"
   ```

   La gate doit rendre `TEST_ONLY`. `STALE`, `BLOCKED` ou une release absente
   interdisent l'installation.

2. Verifier le rendu :

   ```bash
   python3 -m sxag.tools.opencode_adapter render --check
   ```

3. Installer dans un projet de test, jamais dans un projet de production :

   ```bash
   python3 -m sxag.tools.opencode_adapter install \
     --target "$SANDBOX/opencode.json" \
     --registry-root "$REGISTRY" \
     --backup-dir "$SANDBOX" \
     --sandbox
   ```

   Le mode sandbox remplace la cible par le rendu derive ; il n'accepte pas
   d'autorisation d'installation.

4. Verifier le chargement :

   ```bash
   cd "$SANDBOX"
   "$OPENCODE_DESKTOP_CLI" debug config --standalone
   "$OPENCODE_DESKTOP_CLI" debug agents --standalone
   ```

   Les deux commandes doivent reussir et contenir les 15 composants, chacun
   une seule fois.

## Installation operationnelle fusionnee

1. Verifier la gate et le rendu comme ci-dessus (`TEST_ONLY`, `render --check`).

2. Installer avec l'autorisation d'installation explicite, sans `--sandbox` :

   ```bash
   python3 -m sxag.tools.opencode_adapter install \
     --target "/chemin/projet/opencode.json" \
     --registry-root "$REGISTRY" \
     --backup-dir "/chemin/sauvegarde" \
     --install-authorization-ref "<reference proprietaire explicite>"
   ```

   Le mode operationnel exige une cible existante ou absente valide, un
   `install_authorization_ref` non vide et different de l'activation. En cas
   de cible existante, la configuration etrangere est preservee par fusion
   deterministe apres validation JSON. L'etat enregistre
   `mode = OPERATIONAL_MERGE` et `install_authorization_ref`.

3. Verifier le chargement et la preservation de la configuration etrangere
   (`$schema`, `automations`, `agents.sx-automation`, autres agents/cles).

## Rollback

1. Inspecter l'etat :

   ```bash
   cat "/chemin/projet/opencode.json.sxag-install.json"
   ```

2. Executer :

   ```bash
   python3 -m sxag.tools.opencode_adapter rollback \
     --state "/chemin/projet/opencode.json.sxag-install.json"
   ```

   Le rollback valide le mode et l'autorisation d'installation (mode
   operationnel : reference non vide ; mode sandbox : reference nulle),
   refuse toute `activation_authorization_ref` non nulle, puis restaure
   l'octet original exact avant de supprimer l'etat et la sauvegarde.

3. Verifier :

   ```bash
   sha256sum "/chemin/projet/opencode.json"
   test ! -e "/chemin/projet/opencode.json.sxag-install.json"
   ```

   Le SHA-256 doit egaler `original_sha256` de l'etat. Si la cible n'existait
   pas avant l'installation, le rollback doit rendre le fichier absent.

## Refus attendus

- cible non absolue ou symlink -> refus ;
- etat d'installation deja present -> refus ;
- cible existante non JSON valide ou conflit avec un agent SXAG -> refus ;
- cible modifiee depuis l'installation -> refus de rollback ;
- sauvegarde absente ou alteree -> refus ;
- `activation_authorization_ref` non nul -> refus ;
- installation hors `--sandbox` sans `--install-authorization-ref` valide ->
  refus ;
- combinaison `--sandbox` et `--install-authorization-ref` -> refus ;
- etat sandbox portant une autorisation d'installation ou etat operationnel
  sans autorisation valide -> refus ;
- mode d'installation inconnu -> refus.

## Preuve de retour

La preuve de rollback est le couple :

- `original_sha256` avant installation ;
- SHA-256 de la cible apres restauration, egal au precedent.

L'inventaire des fichiers du projet de test doit etre identique avant et
apres. Un residu (`.sxag-install.json`, sauvegarde, fichier temporaire)
invalide le rollback.

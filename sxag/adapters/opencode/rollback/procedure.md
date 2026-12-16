# Procedure de rollback — adapter OpenCode

Cette procedure couvre une installation de **test** dans un projet isole.
Elle n'autorise aucune activation en production et ne remplace pas la Gate du
Lot 6.

## Principes

- Une seule cible explicite, un seul fichier `opencode.json`.
- Sauvegarde de l'octet original avant remplacement, dans un fichier prive
  `0600`.
- Etat d'installation separe, `<cible>.sxag-install.json`, contenant le
  SHA-256 original, le SHA-256 installe, la sauvegarde et l'identifiant de
  release.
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

4. Verifier le chargement :

   ```bash
   cd "$SANDBOX"
   "$OPENCODE_DESKTOP_CLI" debug config --standalone
   "$OPENCODE_DESKTOP_CLI" debug agents --standalone
   ```

   Les deux commandes doivent reussir et contenir les 15 composants, chacun
   une seule fois.

## Rollback

1. Inspecter l'etat :

   ```bash
   cat "$SANDBOX/opencode.json.sxag-install.json"
   ```

2. Executer :

   ```bash
   python3 -m sxag.tools.opencode_adapter rollback \
     --state "$SANDBOX/opencode.json.sxag-install.json"
   ```

3. Verifier :

   ```bash
   sha256sum "$SANDBOX/opencode.json"
   test ! -e "$SANDBOX/opencode.json.sxag-install.json"
   ```

   Le SHA-256 doit egaler `original_sha256` de l'etat. Si la cible n'existait
   pas avant l'installation, le rollback doit rendre le fichier absent.

## Refus attendus

- cible non absolue ou symlink -> refus ;
- etat d'installation deja present -> refus ;
- cible modifiee depuis l'installation -> refus de rollback ;
- sauvegarde absente ou alteree -> refus ;
- `activation_authorization_ref` non nul -> refus ;
- installation sans `--sandbox` -> refus.

## Preuve de retour

La preuve de rollback est le couple :

- `original_sha256` avant installation ;
- SHA-256 de la cible apres restauration, egal au precedent.

L'inventaire des fichiers du projet de test doit etre identique avant et
apres. Un residu (`.sxag-install.json`, sauvegarde, fichier temporaire)
invalide le rollback.

# CLI-UX-01-B — Rapport de clôture (closure fix)

**Projet :** `GedeonTch/sentinelX`
**Ticket :** CLI-UX-01-B
**Branche source de référence :** `cli-ux-01/device-fingerprint-final-polish`
**Branche de livraison :** `cli-ux-01/closure-fix`
**Agent :** Kiro
**Verdict :** `PASS WITH RESERVATIONS`

---

## 1. Contexte et préflight

```text
git fetch origin --prune                         -> OK
origin/cli-ux-01/device-fingerprint-final-polish -> 7525cdf1954f275db585687ca1cb816596f1e83e
                                              (2026-12-20 02:05:47 +0200)
```

- Rapport de polish lu : `agent-exchange/cli-ux-01/CLI-UX-01-B-FINAL-POLISH-REPORT.md`.
- Worktree **indépendant** créé : `/tmp/opencode/cli-ux-01-closure-fix`.
- Branche `cli-ux-01/closure-fix` créée **depuis** `origin/cli-ux-01/device-fingerprint-final-polish`
  (aucun merge, rebase ni force-push).
- Aucune branche existante modifiée : `a4-arena`, `main`,
  `cli-ux-01/operational-messages`, `cli-ux-01/independent-review`,
  `cli-ux-01/device-fingerprint-final-polish` restent intactes.

---

## 2. Correction A — `cli.py`

Ligne 910, branche de refus du consentement DISCOVER : le message anglais est
remplacé par le message opérationnel français. Le comportement de confirmation
et d'annulation (`typer.Exit(code=0)`, aucune session, aucun trafic) est inchangé.

```diff
--- a/cli.py
+++ b/cli.py
@@ -907,7 +907,7 @@ def scan(
             display("[yellow]Découverte interrompue avant tout trafic : aucune session créée.[/yellow]")
             raise typer.Exit(code=130) from None
         if not confirmed:
-            display("[yellow]Host discovery cancelled.[/yellow]")
+            display("[yellow]Découverte des hôtes annulée.[/yellow]")
             raise typer.Exit(code=0)
```

---

## 3. Correction B — `tests/test_cli.py`

Dans `TestScan::test_scan_shows_discovery_confirmation_prompt` : le prompt
attendu est le texte français **réellement affiché** (Typer ajoute `[y/N]`),
et le message d'annulation devient `Découverte des hôtes annulée.`. Les
vérifications d'ordre (prompt avant message) et de comportement (`exit_code`,
absence de session) sont conservées.

```diff
--- a/tests/test_cli.py
+++ b/tests/test_cli.py
@@ -747,9 +747,9 @@ class TestScan:
             ["scan", "--target", "192.168.1.1"],
             input="n\n",
         )
-        prompt = "[device_fingerprint] Start host discovery on 192.168.1.1? [y/N]"
+        prompt = "[device_fingerprint] Démarrer la découverte d'hôtes sur 192.168.1.1? [y/N]"
         assert prompt in result.output
-        assert result.output.index(prompt) < result.output.index("Host discovery cancelled.")
+        assert result.output.index(prompt) < result.output.index("Découverte des hôtes annulée.")
         assert result.exit_code == 0
         assert "Session:" not in result.output
```

Le prompt réel est produit par
`recon/device_fingerprint.py:67` :
`typer.confirm(f"[device_fingerprint] Démarrer la découverte d'hôtes sur {target}?")`.

---

## 4. Alignement de test induit — `tests/test_scan_confirmations.py`

La correction A change le message émis par `cli.py`. Le test
`TestRefusal::test_discovery_refusal_exits_zero_without_session_or_traffic`
assertait encore l'ancien texte anglais et échouait donc **à cause de la
correction autorisée** (défaut reproductible). Son assertion et son commentaire
de périmètre sont alignés sur le nouveau texte. Aucune autre assertion du
fichier n'est touchée.

```diff
--- a/tests/test_scan_confirmations.py
+++ b/tests/test_scan_confirmations.py
@@ -156,9 +156,9 @@ class TestRefusal:
         run = run_scan(monkeypatch, [False])
 
         assert run.code == 0
-        # The scan-level refusal message is emitted by cli.py before the
-        # pipeline starts; that file is outside this correction's scope.
-        assert "Host discovery cancelled." in run.output
+        # The scan-level refusal is now emitted by cli.py in the same
+        # operational French wording as recon/device_fingerprint.py.
+        assert "Découverte des hôtes annulée." in run.output
         assert not env.db_file.exists()
         env.ping.assert_not_called()
         env.tcp.assert_not_called()
```

Aucun autre test n'a été modifié.

---

## 5. Tests exécutés et résultats

Environnement : worktree indépendant, `HOME=/tmp/opencode` (isolation),
`rich` installé = **15.0.0** (`requirements.txt` : `rich>=13.0`, non borné).

### 5.1 Suites 1 à 9 (commande imposée)

```bash
HOME=/tmp/opencode python3 -m pytest \
  tests/test_device_fingerprint.py tests/test_scan_confirmations.py \
  tests/test_smb_enum.py tests/test_tcp_scan.py tests/test_udp_scan.py \
  tests/test_service_detection.py tests/test_misconfig_detection.py \
  tests/test_default_creds.py tests/test_passive_recon.py -q --tb=short
```

Résultat réel :

```text
2 failed, 710 passed in 98.96s (0:01:38)
```

Les deux échecs sont **préexistants et étrangers aux deux corrections** (voir §6).
Les suites `test_scan_confirmations`, `test_smb_enum`, `test_tcp_scan`,
`test_udp_scan`, `test_service_detection`, `test_misconfig_detection`,
`test_default_creds` et `test_passive_recon` passent intégralement.

### 5.2 Test CLI filtré (item 10)

```bash
HOME=/tmp/opencode python3 -m pytest tests/test_cli.py \
  -k "discover or discovery or fingerprint" -q --tb=short
```

```text
8 passed, 100 deselected in 8.02s
```

### 5.3 Hygiène du diff

```bash
git diff --check
```

```text
(aucune sortie) — propre
```

---

## 6. Réserve restante — 2 tests de progression préexistants

Les deux échecs ci-dessous ne sont **pas** causés par les corrections A/B :
`recon/device_fingerprint.py` et `tests/test_device_fingerprint.py` n'ont pas
été modifiés. Ils sont **reproduits à l'identique sur la baseline `7525cdf`**
dans un worktree détaché temporaire (supprimé ensuite) :

```text
tests/test_device_fingerprint.py -k progress_label  -> 2 failed (baseline 7525cdf)
tests/test_scan_confirmations.py -k discovery_refusal -> 1 passed (baseline 7525cdf)
```

Après correction A, seule `test_scan_confirmations` change d'état (échec dû au
texte anglais) ; une fois alignée (§4), elle repasse. Les 2 échecs de progression
restent donc strictement identiques en baseline et après travaux.

### Détail

| Test | Attendu | Observé |
|---|---|---|
| `test_pass_one_progress_label_is_operational` | `Pass 1/2 — Découverte des hôtes sur 192.168.1.0/24...` | buffer `'\n'` |
| `test_pass_two_progress_label_is_operational` | `Pass 2/2 — Identification du système (1 hôtes)` et `... → 192.168.1.10` | seulement la frame finale `... → 192.168.1.10` |

### Cause racine

Le pass 1 utilise `Progress(..., transient=True)`. Avec Rich 15.0.0 et une
tâche mockée instantanée, aucune frame initiale n'est émise puis la frame
transiente est effacée ; `Progress.refresh()` appelé dans le contexte est sans
effet. Pour le pass 2, la description initiale
`Pass 2/2 — Identification du système (1 hôtes)` est remplacée par
`progress.update(...)` avant tout flush, donc seule la frame finale est capturée.

Le rapport de polish annonçait `65 passed` pour ces deux fichiers ; la
divergence provient vraisemblablement de la version de Rich utilisée lors de
cette vérification (ici 15.0.0).

### Recommandation (hors périmètre de ce ticket)

1. Borner `rich` à la plage réellement validée (ex. `<14`) **ou**
2. adapter `_capture_progress` pour figer le rendu au moment de `add_task` et
   de chaque `update` (correctif de test seulement), **ou**
3. forcer une frame déterministe dans le test.

Aucune de ces options ne relève des deux corrections autorisées ; elles ne
doivent pas être appliquées ici pour préserver la portée et ne pas masquer le
comportement produit (les libellés produits par `Progress` sont corrects).

---

## 7. État Git final

```text
branche locale  : cli-ux-01/closure-fix
parent          : 7525cdf1954f275db585687ca1cb816596f1e83e
commit de code  : 0eeb2b9da627de111b9ddd73d01d4a8726cd8a7c
fichiers        : cli.py, tests/test_cli.py, tests/test_scan_confirmations.py
ce rapport      : commit de documentation au-dessus du commit de code
```

Le commit de code et ce rapport sont poussés sur
`origin/cli-ux-01/closure-fix`. Aucun merge vers `a4-arena`, aucune modification
de `main`, aucune réécriture de branche existante.

---

## 8. Verdict et portée

**Verdict : `PASS WITH RESERVATIONS`**

| Critère | Statut |
|---|---|
| Correction A appliquée (`cli.py`) | ✅ |
| Correction B appliquée (`tests/test_cli.py`) | ✅ |
| Message de refus scan-level aligné (`tests/test_scan_confirmations.py`) | ✅ (défaut reproductible induit) |
| `/tmp/opencode/cli-ux-01-closure-fix` indépendant | ✅ |
| Test CLI filtré | ✅ 8 passed |
| Suites métier 1‑9 | ✅ 710 passed ; ⚠ 2 tests de progression préexistants |
| `git diff --check` | ✅ propre |
| Branches existantes préservées | ✅ |

**Réserve :** 2 tests de progression préexistants échouent sous Rich 15.0.0,
indépendamment des corrections (prouvé sur baseline `7525cdf`).

**Le ticket n'est pas déclaré définitivement clôturé.** La clôture reste
conditionnée à l'intégration vérifiée par Freebuff sur `a4-arena`, et à la
résolution, dans un ticket séparé, de la fragilité des 2 tests de progression.

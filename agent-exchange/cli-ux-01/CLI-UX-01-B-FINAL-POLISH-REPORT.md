# CLI-UX-01-B — Correctif final Device Fingerprint

**Rapport de correction ciblée**

- **Projet :** `GedeonTch/sentinelX`
- **Commit de départ :** `4be01dcc62e0953cfd50d4b1299f3a26b87f086a`
  (`origin/cli-ux-01/operational-messages` au même SHA, vérifié avant création)
- **Branche de correction :** `cli-ux-01/device-fingerprint-final-polish`
- **Commit de code :** `06795ad1e8d937c54c6f35f19019037c9e3de5ab`
- **Tête de branche :** commit de code `06795ad` + commit(s) de documentation du
  présent rapport (voir `git log cli-ux-01/device-fingerprint-final-polish`)
- **Verdict :** `PASS WITH RESERVATIONS`

---

## 1. État vérifié avant travaux

```text
git rev-parse HEAD                       -> 4be01dc
git ls-remote origin cli-ux-01/*         -> operational-messages = 4be01dc
                                            independent-review   = fc12ade
```

La branche de destination `cli-ux-01/device-fingerprint-final-polish` n'existait
ni en local ni sur `origin` : elle a été créée depuis `4be01dc` sans toucher aux
branches `a4-arena`, `main`, `cli-ux-01/operational-messages` ni
`cli-ux-01/independent-review`. Aucun merge, rebase ni force-push.

## 2. Fichiers modifiés

| Fichier | Nature |
|---|---|
| `recon/device_fingerprint.py` | Libellés opérationnels (8 messages) |
| `tests/test_device_fingerprint.py` | 1 assertion mise à jour + 7 tests ciblés ajoutés |
| `tests/test_scan_confirmations.py` | Commentaire de périmètre sur le message CLI |

Aucun autre fichier produit n'a été modifié.

## 3. Messages corrigés

| Avant | Après |
|---|---|
| `Host discovery cancelled.` | `Découverte des hôtes annulée.` |
| `No response from nmap ping scan.` | `La découverte des hôtes n'a fourni aucun résultat exploitable.` |
| `No active hosts found on {target}.` | `Aucun hôte actif détecté sur {target}.` |
| `OS detection unavailable for {ip}; host retained without an OS fingerprint (no OS inferred).` | `Identification du système indisponible pour {ip} ; hôte conservé sans empreinte du système (aucun système déduit).` |
| `OS detection returned no usable fingerprint for {ip}; no OS inferred.` | `Aucune empreinte du système exploitable obtenue pour {ip} ; aucun système déduit.` |
| `Pass 1/2 — Ping scan sur {task.description}...` | `Pass 1/2 — Découverte des hôtes sur {task.description}...` |
| `Pass 2/2 — Identification OS ({n} hôtes)` | `Pass 2/2 — Identification du système ({n} hôtes)` |
| `Pass 2/2 — Identification OS → {ip}` | `Pass 2/2 — Identification du système → {ip}` |

Le sens fonctionnel est conservé : une absence de réponse, une absence d'hôte
actif et une absence d'empreinte restent trois situations distinctes ; aucune
n'est transformée en preuve d'absence d'hôte ou de système.

## 4. Diagnostics techniques préservés

Dans `recon/device_fingerprint.py`, restent inchangés et en anglais technique :

- `nmap not found. Run 'netlab doctor' to check dependencies.`
- `nmap timed out after {timeout}s — skipping.`
- `nmap error: {exc}`
- `Failed to parse nmap XML output.`

Les exceptions internes (`DiscoveryCancelled("User cancelled host discovery")`,
`DiscoveryFailed("Nmap ping scan returned no result")`) sont inchangées : elles
alimentent les statuts de pipeline, pas l'affichage.

## 5. Garanties vérifiées

- `Evidence.command` et `Evidence.raw` : aucune ligne du diff ne les touche ;
  les commandes `nmap -sn -oX -`, `nmap -O --osscan-guess -oX -` et le parsing
  XML sont identiques.
- Contrat `Finding`, enum `Confidence`, attribution de confiance et scoring :
  inchangés.
- Conditions des prompts, gestion des exceptions, progression des deux phases :
  inchangées (seuls les textes affichés changent).
- Le diff complet ne contient que des chaînes d'affichage et des tests.

## 6. Tests exécutés

Commande imposée :

```bash
python -m pytest tests/test_device_fingerprint.py tests/test_scan_confirmations.py -q --tb=short
```

Résultat réel :

```text
65 passed in 56.94s
```

Dont les 7 nouveaux tests de rendu :

1. refus de la découverte ;
2. absence de résultat exploitable (et absence du mot `nmap` dans le message) ;
3. absence d'hôte actif (retour `[]`, pas d'échec) ;
4. identification OS indisponible (hôte conservé, `service_version == ""`) ;
5. absence d'empreinte exploitable (`OS_XML_NO_MATCH`) ;
6. libellé réellement rendu par la barre de progression de la phase 1 ;
7. libellés réellement rendus par la barre de la phase 2 (description initiale
   puis mise à jour par hôte).

Les tests 6 et 7 remplacent la classe `Progress` du module par la vraie classe
Rich écrivant dans un `Console(file=StringIO)`, afin de vérifier le texte rendu
et pas seulement une constante. Aucun mock de `Progress` ne simule la logique.

`git diff --check` :

```text
(aucune sortie) — propre
```

## 7. Réserve 1 — message de refus au niveau `netlab scan`

Le message `Host discovery cancelled.` existe à deux endroits :

- `recon/device_fingerprint.py:99` (corrigé) — branche de refus de
  `fingerprint()` quand `auto_confirm=False` ;
- `cli.py:910` — refus du consentement DISCOVER avant création de session.

Le chemin réellement emprunté par `netlab scan` affiche donc encore la version
anglaise, car elle est émise par `cli.py`, explicitement hors du périmètre
autorisé de cette correction (« Ne pas modifier les autres modules de
CLI-UX-01-B »). Le test `tests/test_scan_confirmations.py` conserve pour cette
raison l'assertion sur le message CLI, avec un commentaire de périmètre.

Correctif proposé pour une autorisation ultérieure (2 lignes) :

```diff
--- a/cli.py
+++ b/cli.py
@@ -907,7 +907,7 @@
         if not confirmed:
-            display("[yellow]Host discovery cancelled.[/yellow]")
+            display("[yellow]Découverte des hôtes annulée.[/yellow]")
             raise typer.Exit(code=0)
```

```diff
--- a/tests/test_cli.py
+++ b/tests/test_cli.py
@@ -750,3 +750,3 @@
-        prompt = "[device_fingerprint] Start host discovery on 192.168.1.1? [y/N]"
+        prompt = "[device_fingerprint] Démarrer la découverte d'hôtes sur 192.168.1.1? [y/N]"
         assert prompt in result.output
-        assert result.output.index(prompt) < result.output.index("Host discovery cancelled.")
+        assert result.output.index(prompt) < result.output.index("Découverte des hôtes annulée.")
```

## 8. Réserve 2 — test hérité cassé par la livraison précédente

La vérification filtrée de `tests/test_cli.py` a révélé une régression déjà
présente dans `4be01dc`, sans lien avec ce correctif :

```text
tests/test_cli.py::TestScan::test_scan_shows_discovery_confirmation_prompt FAILED
  assert '[device_fingerprint] Start host discovery on 192.168.1.1? [y/N]' in output
  output contient : "[device_fingerprint] Démarrer la découverte d'hôtes sur 192.168.1.1?"
```

Le prompt produit par `confirm_discovery` a été traduit dans `4be01dc`, mais
cette assertion de `tests/test_cli.py` n'a pas été mise à jour. Le correctif
correspondant figure dans le patch de la section 7 (deuxième bloc). Le fichier
n'étant pas dans la liste autorisée, il n'a pas été modifié ici.

Exécution de contrôle (hors périmètre, à titre informatif) :

```text
python -m pytest tests/test_cli.py -q -k "discover or discovery or fingerprint"
1 failed, 7 passed, 100 deselected
```

## 9. Checkpoints Shared Memory

Le module `sxag/memory/checkpoint.py` (SM-CP-01) n'est pas présent sur la
baseline `4be01dc` ; il n'existe que sur les branches `sxag/shared-memory-*`.
Les checkpoints sont donc consignés ici sans écraser aucun checkpoint antérieur.

```text
START — CLI-UX-01-B final polish
Objective: corriger les messages opérationnels résiduels de Device Fingerprint
State: branche cli-ux-01/device-fingerprint-final-polish créée depuis 4be01dc
Risk: cli-ux-01/operational-messages ne doit pas être réécrite ; aucun push forcé
Preservation: committed-and-pushed (voir section 10)

STEP — code et tests
Objective: appliquer les 8 libellés et couvrir les 7 situations
State: recon/device_fingerprint.py + 7 tests ciblés ; 65 passed
Risk: ne pas transformer une absence de résultat en preuve d'absence
Preservation: committed-and-pushed

RISK — messages hors périmètre
Objective: refus au niveau scan et test_cli hérité
State: cli.py:910 et tests/test_cli.py:750 restent en anglais, non modifiés
Risk: wording résiduel visible sur netlab scan ; régression test_cli depuis 4be01dc
Preservation: committed-and-pushed

END — correction poussée
Objective: livrer la branche et le rapport
State: commit 06795ad + ce rapport, poussés sur origin
Risk: réserves 1 et 2 à traiter après autorisation propriétaire
Preservation: committed-and-pushed
```

## 10. État Git final

```text
branche locale  : cli-ux-01/device-fingerprint-final-polish
commit de code  : 06795ad1e8d937c54c6f35f19019037c9e3de5ab
parent          : 4be01dcc62e0953cfd50d4b1299f3a26b87f086a
rapport         : commit(s) de documentation au-dessus du commit de code
branche distante: origin/cli-ux-01/device-fingerprint-final-polish
```

Aucun merge dans `a4-arena`. Aucun merge dans `main`. Aucune modification de
`cli-ux-01/operational-messages` ni de `cli-ux-01/independent-review`.

## 11. Critères de fin

| Critère | Statut |
|---|---|
| Messages opérationnels résiduels harmonisés | ✅ dans `recon/device_fingerprint.py` ; ⚠ `cli.py:910` hors périmètre |
| Diagnostics techniques préservés | ✅ |
| Tests ciblés passent | ✅ 65 passed |
| Diff strictement limité | ✅ 3 fichiers + rapport |
| Branche et rapport poussés | ✅ après push final |

**Verdict : `PASS WITH RESERVATIONS`** — la réserve Copilot est corrigée dans
`recon/device_fingerprint.py`, les garanties fonctionnelles sont intactes, mais
deux points hors périmètre subsistent : le message de refus émis par `cli.py`
et l'assertion héritée de `tests/test_cli.py`, tous deux documentés avec leur
patch exact.

# SCAN-SUDO-01 — Revue indépendante

**Reviewer :** GitHub Copilot CLI 1.0.128 (modèle rapporté : `gpt-6-luna`)
**Session :** `e634c5f1-e56d-4bec-a69b-50a8e4a6a19d`
**Date :** 2026-12-20
**Branche révisée :** `scan/privileged-nmap-sudo-01`
**Commit révisé :** `f4ec78ac71469db748ad3cf3098627a7be6e9831`
**Base de comparaison :** `8d08f5886b23171e66f21421fb799dae9ff23242`
**Méthode :** worktree détaché `/tmp/opencode/scan-sudo-review`, lecture seule
(écriture, `sudo`, scan réseau et opérations Git destructives refusés).
Aucun fichier du dépôt n'a été modifié par le reviewer.

> Transcription fidèle du rapport rendu par Copilot. Le verdict, les constats et
> les tests ci-dessous sont ceux du reviewer ; aucune correction n'a été
> appliquée. Le journal brut de la session est conservé hors dépôt dans
> `/tmp/opencode/scan-sudo-copilot-review.log`.

---

## Verdict

# FAIL

Le commit publié est bien `f4ec78ac71469db748ad3cf3098627a7be6e9831`, sur la
base demandée. Aucun fichier n'a été modifié ; aucun `sudo` ni scan réseau n'a
été exécuté.

| # | Sévérité | Fichier | Lignes | Constat | Confiance |
|---|---|---|---|---|---|
| 1 | HIGH | `detect/udp_scan.py` | 141–152, 225–279 | Un XML bien formé mais sémantiquement vide est présenté comme un scan UDP réussi sans port ouvert. | 10/10 |
| 2 | MEDIUM | `recon/device_fingerprint.py`, `cli.py` | 143–168, 1032–1052 | Un échec d'élévation OS est affiché, mais l'étape `discover` reste marquée `ok`, sans statut partiel. | 9/10 |
| 3 | LOW | `tests/test_scan_sudo.py` | 304–311 | Le test de l'avertissement échoue à cause des codes ANSI de Rich, pas du texte affiché. | 10/10 |

---

## 1. HIGH — UDP : XML valide mais incomplet accepté comme succès vide

**Fichiers :** `detect/udp_scan.py:141-152`, `detect/udp_scan.py:225-279`

Le code vérifie que la chaîne XML est analysable, puis transforme l'absence de
Findings en « no confirmed open ports ». Le reviewer a reproduit le chemin sans
réseau : avec `'<nmaprun/>'` injecté dans `_run_nmap_udp`, `udp_scan()` renvoie
zéro Finding et affiche une fin normale.

Le XML mal formé et la sortie réellement vide échouent bien ; c'est la
**complétude sémantique** du document qui n'est pas vérifiée. À l'inverse, le TCP
du pipeline, de Sentinel et du baseline exige un XML de run terminé et une table
de ports complète (`detect/tcp_scan.py:569-649` ; `sentinel/monitor.py:306-310` ;
`sentinel/baseline.py:101-104`).

**Correction recommandée (non appliquée) :** refuser les XML UDP sans preuve de
run complet (run terminé, hôte et couverture de ports), sur le modèle de la
validation TCP, avant de considérer une liste vide comme un succès.

## 2. MEDIUM — OS : échec visible mais statut `discover` non partiel

**Fichiers :** `recon/device_fingerprint.py:143-168`, `cli.py:1032-1052`

Pour l'OS, l'échec est visible (« no usable fingerprint » / « no OS inferred »),
mais `fingerprint()` conserve les hôtes et renvoie ses résultats, puis le
pipeline enregistre `discover` comme `ok`. Cela ne satisfait pas le critère d'un
statut échoué ou partiel explicite.

**Correction recommandée (non appliquée) :** représenter les échecs OS comme un
résultat partiel distinct et le propager au statut de l'étape `discover`.

## 3. LOW — Test d'avertissement sensible aux codes ANSI

**Fichier :** `tests/test_scan_sudo.py:304-311`

`test_warning_is_displayed_on_linux_non_root` cherche la chaîne littérale
`UDP (-sU)`, mais Rich insère des séquences ANSI autour des parenthèses lorsque
la couleur est forcée. Ce n'est pas un défaut produit, mais le test n'est pas
stable selon l'environnement.

**Correction recommandée (non appliquée) :** normaliser la sortie (suppression
ANSI) ou désactiver explicitement la couleur dans le test, et asserter le texte
affiché plutôt que le balisage.

---

## Périmètre et protections vérifiés

- `core/nmap_privileges.py:93-132` vérifie le nom de l'exécutable et ne préfixe
  que les commandes Nmap. Ses seuls appelants de production sont UDP
  (`detect/udp_scan.py:173-176`), OS (`recon/device_fingerprint.py:208-215`) et
  TCP selon les flags du profil (`detect/tcp_scan.py:434-448`), avec `-sS` pour
  `stealth`.
- Root et non-Linux gardent la commande inchangée ; si `geteuid` est
  indisponible, le helper n'élève pas.
- Recherche statique : aucun `sudo -E`, `sudo -S`, `shell=True`, prompt de mot de
  passe artisanal ni environnement explicitement transmis ; `sudo` simple laisse
  son mécanisme de terminal gérer l'authentification.
- L'absence de `sudo`, les retours non nuls, l'absence de terminal et le timeout
  UDP aboutissent à `None`, puis à un échec UDP/TCP explicite. L'échec OS est
  affiché mais n'est pas propagé comme statut partiel (constat #2).
- La CLI place l'avertissement après le refus root et avant le panneau
  (`cli.py:884-898`). Son diff ne touche aucun rendu des Findings.
- Les fichiers de stockage, chemins utilisateur, base SQLite, scoring et contrôle
  des processus sont absents du diff ; le refus root de `netlab scan` et les
  gardes DEC-05 restent en place.
- Le worktree de revue est resté propre et détaché à HEAD.

## Tests exécutés par le reviewer

| Commande | Résultat |
|---|---|
| `python -m pytest tests/test_scan_sudo.py tests/test_udp_scan.py tests/test_device_fingerprint.py tests/test_tcp_scan.py -q` | **231 passed, 1 failed** (12,48 s) — `test_warning_is_displayed_on_linux_non_root`, ANSI entre `UDP` et `(-sU)`. Le résultat « 232 passed » du rapport de livraison n'est pas reproduit dans cet environnement. |
| `python -m pytest tests/test_storage_paths.py tests/test_database_paths.py tests/test_user_paths.py tests/test_creds_security.py tests/test_creds_cli.py -q` | **95 passed, 2 failed** (51,05 s) — deux assertions de texte dans `tests/test_creds_cli.py` échouent sur le balisage ANSI de Rich. |
| `python -m pytest tests/test_storage_paths.py tests/test_database_paths.py tests/test_user_paths.py tests/test_creds_security.py -q` | **70 passed** (16,52 s) |
| Sonde locale `_run_nmap_udp = lambda: '<nmaprun/>'` puis `udp_scan(...)` | Confirme le faux résultat vide du constat #1 |

## Reproduction complémentaire de l'écart ANSI (hors reviewer)

Dans le worktree de la branche, avec la même couleur forcée :

```text
FORCE_COLOR=1 python -m pytest tests/test_scan_sudo.py::TestScanWarning -q
→ 1 failed, 1 passed : `'UDP (-sU)'` absent de la sortie à cause des séquences ANSI.

FORCE_COLOR=1 python -m pytest tests/test_creds_cli.py -q \
  -k "custom_file_to_vault_not_session_findings or declined_confirmation_makes_zero_attempts"
→ 2 failed : mêmes assertions de texte que dans la revue.
```

Sans `FORCE_COLOR`, les 32 tests `test_scan_sudo.py` passent. L'échec est donc
lié à l'environnement de couleur, pas à une régression produit ; il touche
cependant le nouveau test ajouté et deux tests préexistants.

## Réserves et limites du reviewer

- Seuls des tests simulés ont exercé les processus ; l'authentification réelle et
  la politique `sudoers` de transfert d'environnement ne sont pas prouvées.
- Les tests ne couvrent pas directement : `sudo` trouvé mais non exécutable,
  `geteuid` indisponible, variations de `PATH`, timeout des chemins TCP/OS.
- Le constat #1 porte sur un comportement UDP préexistant, hors des lignes
  modifiées par ce diff ; le reviewer le retient néanmoins comme bloquant pour
  l'acceptation, car il ne permet pas de garantir qu'un XML incomplet ne devient
  jamais un succès.
- Le constat #2 relève du contrat de dégradation OS existant ; le reviewer le
  retient comme non conforme au critère « échoué ou partiel explicite ».

## Décision

**Aucune correction appliquée. Aucun push supplémentaire. Aucun merge.**
La branche publiée reste à `f4ec78ac71469db748ad3cf3098627a7be6e9831`.
L'acceptation, les corrections et toute nouvelle publication relèvent du
propriétaire.

# OS-01-REAL-VM-MEASUREMENT-02 — Mesure réelle du timeout Nmap OS

- **Date :** 2026-12-24
- **Dépôt :** `GedeonTch/sentinelX`
- **Branche de référence :** `a4-arena` (`origin/a4-arena`)
- **HEAD distant vérifié :** `7d4b1204b4fe6e0f589f04c1696e7556abdbbc95` (`git ls-remote origin refs/heads/a4-arena`)
- **Branche de travail :** `os-01/real-vm-measurement-02`
- **Worktree :** isolé, chemin local non publié
- **Nature :** mesure réelle uniquement — **aucune modification de code de production**
- **Verdict :** `NOT REPRODUCED — 60s sufficient on tested VM`

> Aucun verdict `PASS` n'est revendiqué pour OS-01. La mesure ne reproduit pas le timeout de 60 s sur la VM de laboratoire testée ; DEC-12 reste ouverte et aucun correctif n'est proposé comme livré.

---

## 1. Git, HEAD et branche

| Élément | Valeur observée |
|---|---|
| `origin/a4-arena` vérifié par `git ls-remote origin refs/heads/a4-arena` | `7d4b1204b4fe6e0f589f04c1696e7556abdbbc95` |
| Base du worktree `os-01/real-vm-measurement-02` | `7d4b1204b4fe6e0f589f04c1696e7556abdbbc95` |
| Branche de travail | `os-01/real-vm-measurement-02` |
| Branches `main` et `a4-arena` | Non modifiées |
| Fichiers de production modifiés | Aucun (`recon/device_fingerprint.py`, `core/process_control.py`, `core/nmap_privileges.py` inchangés) |
| Timeout de production modifié | Non (`_run_nmap_os()` conserve `timeout=60`) |

---

## 2. Cible et confidentialité

- **Version publiée :** la cible est désignée par `VM-LAB-A` ; son adresse IPv4 exacte n'est pas publiée dans ce rapport Git.
- **Version privée :** une copie privée du rapport, conservée hors Git, contient l'adresse IPv4 exacte de la VM ainsi que les identifiants d'environnement nécessaires à la traçabilité.
- Le réseau de laboratoire utilisé est bien `192.168.57.0/24`. Aucune cible `182.168.57.0/24` n'a été utilisée.
- Une seule adresse IPv4 confirmée a été ciblée. Aucun CIDR, aucun ping sweep, aucune découverte de plage et aucun scan du `/24` n'ont été exécutés.

---

## 3. Identification de la VM et rattachement au réseau `192.168.57.0/24`

Preuves recueillies avant tout scan, sans exploration de plage :

| Vérification | Commande / source | Résultat observé |
|---|---|---|
| Interfaces et routes locales | `ip -br addr`, `ip route` | Interface host-only dédiée `UP`, préfixe `192.168.57.0/24` ; route `192.168.57.0/24` associée à cette interface |
| VM actives | `VBoxManage list runningvms` | Une seule VM active identifiable |
| Configuration de la VM | `VBoxManage showvminfo <VM> --machinereadable` | VM `running`, carte réseau 1 en mode `hostonly`, attachée au réseau host-only du laboratoire |
| Configuration invité | `VBoxManage guestproperty get <VM> /VirtualBox/GuestInfo/Net/0/V4/IP` et `/V4/Netmask` | Adresse IPv4 `VM-LAB-A` avec masque `/24`, appartenant à `192.168.57.0/24` |
| Cohérence MAC | `guestproperty .../Net/0/MAC` et `ip neigh show dev <interface-lab>` | MAC de la carte virtuelle, de l'information invité et du voisin ARP cohérente |
| Route vers la cible | `ip route get <CIBLE_LAB>` | La route emprunte l'interface host-only du laboratoire, avec la source locale du même préfixe |

Aucun autre hôte du segment n'a été scanné ou contacté.

---

## 4. Environnement, Nmap et privilèges

| Élément | Valeur observée |
|---|---|
| Version Nmap | `Nmap version 7.94SVN` (`x86_64-pc-linux-gnu`) |
| Python | `3.12.3` |
| Utilisateur effectif initial | non-root (`euid=1000`) |
| Mécanisme SentinelX | `build_nmap_command(..., privileged=True)` ajoute `/usr/bin/sudo` uniquement pour Nmap si SentinelX n'est pas root |
| `sudo -n true` | Échec : mot de passe requis (pas de NOPASSWD exploitable) |
| Capacités de `/usr/bin/nmap` | Aucune capability POSIX (`security.capability` absent) |
| Capacités du processus | `CapEff=0`, `CapPrm=0`, `NoNewPrivs=0` |
| Sudoers / politique / capabilities modifiés | **Non** |
| Autorisation temporaire | Le propriétaire a fourni un mot de passe sudo temporaire pendant la session ; il n'a été ni écrit dans un fichier, ni dans le rapport, ni dans Git, et a été retiré de l'environnement avant exécution du script de mesure |

**Conditions réelles de la mesure :** une première invocation non privilégiée de `fingerprint()` a exécuté uniquement le pass de découverte (`nmap -sn`), qui n'a vu aucun hôte actif sur le segment host-only (3,963 s, 0 finding, chemin OS non atteint). L'unique mesure OS demandée a ensuite été réalisée avec l'autorisation sudo fournie par le propriétaire : le harnais de mesure a lancé le code de production `fingerprint()` sous droits élevés, sans patch ni monkeypatch. Dans ce processus, `build_nmap_command(privileged=True)` n'ajoute pas de préfixe `sudo` supplémentaire pour Nmap puisque l'utilisateur effectif était root.

### Commandes exactes exécutées et résultats

| Commande | Résultat |
|---|---|
| `git ls-remote origin refs/heads/a4-arena` | `7d4b1204b4fe6e0f589f04c1696e7556abdbbc95` |
| `git worktree add <worktree-isolé> -b os-01/real-vm-measurement-02 7d4b1204b4fe6e0f589f04c1696e7556abdbbc95` | Worktree créé sur la branche de travail |
| `ip -br addr` ; `ip route` ; `ip route get <CIBLE_LAB>` | Interface host-only `UP`, route vers la cible via cette interface |
| `VBoxManage list runningvms` ; `VBoxManage showvminfo <VM> --machinereadable` ; `VBoxManage guestproperty get <VM> ...` | VM active et adresse `VM-LAB-A` confirmée sur `192.168.57.0/24` |
| `ip neigh show dev <interface-lab>` | Voisin `VM-LAB-A` présent avec la MAC attendue |
| `nmap --version` | `Nmap version 7.94SVN ( https://nmap.org )` |
| Vérification privilèges (script Python sans écriture) | `euid=1000`, `sudo` présent, `sudo -n` nécessite un mot de passe, aucune capability sur Nmap |
| `pytest tests/test_device_fingerprint.py -k 'os_detection_failures or unavailable_os' --tb=short -q` avec `HOME` isolé et `umask 022` | `3 passed, 54 deselected` (exit 0) |
| Invocation non privilégiée de `fingerprint()` sur `VM-LAB-A`, `auto_confirm=True` | `0` hôte actif, chemin OS non atteint, durée `3,963 s` |
| Mesure via `fingerprint()` sous autorisation sudo temporaire, `auto_confirm=True`, `session_id` unique | `1` finding, durée `9,100183 s`, `os_detection_failures=0`, aucun timeout |

Commande Nmap effectivement construite par le chemin de production pour la mesure OS :

```text
nmap -O --osscan-guess -oX - <CIBLE_LAB>
```

Pass de découverte associé, construit par `fingerprint()` :

```text
nmap -sn -oX - <CIBLE_LAB>
```

---

## 5. Résultat réel avec le plafond de 60 secondes

- **Date et heure du test :** 2026-12-24, environ 21:12 CAT (19:12 UTC).
- **`session_id` :** `os01-real-vm-02-cc17ce13-8a95-440f-b97c-14e950346630`
- **Durée mesurée avec `time.monotonic()` :** `9,1001832869988 s`
- **Statut de sortie du harnais :** `0`
- **Timeout atteint :** **Non**
- **XML présent :** **Oui**
- **XML valide :** **Oui** (`xml.etree.ElementTree.fromstring()` sans erreur)
- **`osmatch` présent :** **Oui**
- **Empreinte OS obtenue :** `Microsoft Windows Server 2022` (meilleure précision `96`)
- **`os_detection_failures` :** `0`
- **Hôte conservé dans les résultats SentinelX :** **Oui**

Sortie opérationnelle observée :

```text
Découverte des hôtes en cours sur <CIBLE_LAB>...
✓ Découverte terminée — 1 hôte(s) actif(s) trouvé(s).
  Pass 2/2 — Identification du système → <CIBLE_LAB> 100%
Identification des hôtes terminée — 1 résultat(s).
```

Le pipeline n'a pas été perturbé : la découverte a conservé l'hôte, l'étape d'identification OS a produit un résultat, et `os_detection_failures` est resté à `0`.

---

## 6. Comparaison à 120 secondes

**Non exécutée.**

La seconde mesure était autorisée uniquement si la mesure SentinelX à 60 secondes atteignait réellement le timeout. Ici, le chemin de production a terminé normalement en `9,10 s` avec code de sortie `0` et XML valide. La condition d'exécution de la comparaison à 120 s n'est donc pas remplie. Aucun scan supplémentaire n'a été lancé.

---

## 7. XML et `osmatch`

Le XML complet a été récupéré par le chemin de production et parsé sans erreur. Les correspondances OS retournées, par ordre de meilleure précision, sont :

| `osmatch` | Précision |
|---|---:|
| `Microsoft Windows Server 2022` | `96` |
| `Microsoft Windows Server 2016` | `91` |
| `Microsoft Windows 11 21H2` | `90` |

La meilleure correspondance (`Microsoft Windows Server 2022`, `96`) a été conservée dans `Finding.service_version`. L'hôte a conservé `confidence=CONFIRMED` côté présence ; la preuve OS est présente dans `evidence.raw` avec la section `[os]` et `[os-confidence]`.

---

## 8. Preuve de conservation de l'hôte

| Élément | Valeur observée |
|---|---|
| Nombre de findings retournés | `1` |
| `target_ip` du finding | `VM-LAB-A` (exact dans la version privée) |
| `service_version` | `Microsoft Windows Server 2022` |
| `confidence` de l'hôte | `CONFIRMED` |
| Section `[os]` dans `evidence.raw` | Présente |
| Section `[os-confidence]` dans `evidence.raw` | Présente |
| `os_detection_failures` | `0` |

L'échec OS n'étant pas survenu, la conservation de l'hôte est directement observée sur un résultat OS réussi ; les phases suivantes ne sont pas interrompues par une étape OS en échec sur cette cible.

---

## 9. Analyse des sorties partielles stdout / stderr

- Aucun timeout n'a été rencontré lors de la mesure réelle : il n'y a donc **aucune sortie partielle liée à `TimeoutExpired`** à examiner sur ce test.
- Le XML observé est un document complet et valide, pas un XML tronqué ; il n'a pas été nécessaire de distinguer un XML partiel d'un XML complet sur cette exécution.
- Le chemin `_run_nmap()` n'a pas eu à masquer de `stdout` ou `stderr` partiels issus d'un timeout dans ce scénario. La démonstration hors réseau de la perte de `exc.stdout`/`exc.stderr` établie dans `OS-01-MEASUREMENT-01-REPORT.md` reste valide pour le cas timeout, mais n'a pas été reproduite en conditions réelles sur cette VM.
- Aucun XML partiel n'a été transformé en empreinte OS valide.

---

## 10. Limites et tests non exécutés

- **Comparaison 120 s :** non exécutée, car le plafond de 60 s n'a pas été atteint.
- **Cible unique :** une seule VM de laboratoire autorisée a été testée ; le résultat n'est pas généralisé à d'autres cibles ou d'autres systèmes d'exploitation.
- **Mesure unique :** une seule mesure OS réelle via le chemin de production a été effectuée, conformément à la mission.
- **Pass de découverte non privilégié :** il n'a pas découvert la VM sur le segment host-only dans cet environnement ; la mesure OS a donc été exécutée dans un processus disposant de l'autorisation sudo temporaire fournie par le propriétaire.
- **Sorties partielles réelles :** non observées pendant cette mesure car aucun timeout n'est survenu.
- **Suite complète de tests :** non exécutée ; seuls les tests ciblés `os_detection_failures` / `unavailable_os` ont été joués (`3 passed`).
- **Aucune exploration réseau :** pas de ping sweep, pas de découverte `/24`, pas de cible externe.
- **Aucune modification de production :** timeout de production, `recon/device_fingerprint.py`, `core/process_control.py`, `core/nmap_privileges.py`, politique Shell SXAG, sudoers, capabilities et DEC-12 restent inchangés.

---

## 11. Conclusion

**Verdict : `NOT REPRODUCED — 60s sufficient on tested VM`**

Sur la VM de laboratoire autorisée `VM-LAB-A` (`192.168.57.0/24`, adresse exacte dans la version privée), le chemin de production `fingerprint()` → `_run_nmap_os()` → `_run_nmap()` → `run_process()` a terminé l'identification OS en **9,10 s**, sans timeout, avec un **XML valide**, un **`osmatch` « Microsoft Windows Server 2022 » à 96 %**, `os_detection_failures=0` et conservation de l'hôte. Le plafond actuel de 60 secondes n'apparaît donc pas insuffisant pour cette cible dans ces conditions ; la mesure comparative à 120 secondes n'était pas déclenchée.

---

## 12. Traçabilité SXAG

- **Skills chargés :** `verification-loop` (vérifications finales en lecture seule ; aucune modification de production).
- **Skills non déclenchés :** `tdd-workflow`, `security-review` (mission de mesure pure sans modification de comportement ni de surface de code).
- **Spécialistes :** non sollicités ; aucune modification de code ni de contrat.
- **Shared Memory :** checkpoints de la tâche `OS-01-REAL-VM-MEASUREMENT-02` enregistrés sous `project_id="sentinelx-os-01-real-vm-measurement-02"`.
- **Contrôles finaux :** `git diff --check` propre, aucun fichier de production modifié, aucun secret ni adresse IP exacte de la cible dans ce rapport publié.

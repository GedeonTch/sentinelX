# RAPPORT D'IMPLÉMENTATION — PHASE 1A ET PRÉPARATION PHASE 1B
**OpenCode Automations / SentinelX — SX-FACTS + SX-DIGEST template**

- **Auteur :** Kiro (modèle Auto)
- **Date :** 2026-12-08
- **Autorisation :** Phase 1A + préparation Phase 1B (mission du propriétaire, 2026-12-08)
- **Mode :** Implémentation contrôlée. Aucune Automation OpenCode créée.

---

## 1. Préflight et état initial

| Vérification | Résultat |
|---|---|
| HEAD | b763ca1c18160b76ea0683a1e88cfdf45eb1734a |
| Branche | a4-arena |
| Statut Git initial | 17 entrées (4 M, 13 ??) — travaux ECC en cours, préservés |
| opencode.json | présent, valide (Phase 0) |
| scripts/automations/ | présent, vide (Phase 0) |
| templates/automations/ | présent, vide (Phase 0) |
| ~/.sx-automation/ | présent, 0700, pas de lien symbolique |
| CLI | /home/anonymous/.opencode/bin/opencode v2.4.5, serveur 127.0.0.1:49374 |
| Backup 1.19.5 | /home/anonymous/.opencode/bin/opencode-1.19.5.bak CONSERVÉ |
| Automations existantes | liste vide (confirmé avant et après) |

## 2. Fichiers créés

| Fichier | Rôle | SHA-256 |
|---|---|---|
| scripts/automations/sx-facts.sh | wrapper bash principal, invocation de l'engine | c5b7724d81834617f0658783568d226da7088fc4500ba1602763da89d9295db4 |
| scripts/automations/sx-facts-engine.py | moteur Python (stdlib), décision/rapport/state | 696c2fa07ee5f58fdbe79dc0385eac9d9ffcacd063f90286f68a531b76f46333 |
| templates/automations/sx-digest-prompt.md | template agent-agnostique SX-DIGEST | 529620629b42553406df259005785b3d5025f475de2c31067c6c58c457e7d38b |

opencode.json projet : inchangé depuis Phase 0, SHA-256 : 2632d16b2a2a1d6ef1c922fc3268bb08d06e2954e73b652c24c1da5df34c9a25.

## 3. Architecture réelle de SX-FACTS

Deux fichiers complémentaires, tous deux dans scripts/automations/ :

- sx-facts.sh (bash) : contrôles d'environnement, verrou flock, collecte Git et P5 (commandes whitelistées), passage des données au moteur Python via variables d'environnement et fichiers temporaires.
- sx-facts-engine.py (python3 stdlib) : chargement de l'état, comparaison, décision no-op vs rapport, écriture atomique de state.json, suppression du marqueur pending, code de sortie.

Raison de la séparation : les heredocs imbriqués bash+python sont rejetés par l'outil d'exécution ; un fichier Python séparé est plus lisible, testable et maintenable.

Dépendances : bash 4+, git, grep, sha256sum, python3 (stdlib uniquement), flock (util-linux — présent sur Linux, absent sur macOS/Windows sans adaptation). Zéro pip install.

## 4. Contrat de sortie

Sortie structurée Markdown dans ~/.sx-automation/reports/AAAA-MM-JJ-HHMMSS-sx-facts.md.

Sections stables (noms fixes, exploitables par SX-DIGEST) :

- GIT : HEAD, branche, nouveaux commits, cohérence IMPLEMENTATION-TRACKING
- CHANGES : modifications préexistantes / nouvelles / inconnu / concurrentes
- P5_CANDIDATES : print(), sqlite3 hors core/database, risk_score hors risk_scorer, références mortes, espaces
- COVERAGE : periode_couverte, dernier_controle_reussi
- UNRECOVERABLE : informations non reconstituables
- ERRORS : commandes ayant échoué
- SELF_CHECK : git status avant/après, archived, interrupted
- OUTCOME : résumé une ligne

## 5. State management (~/.sx-automation/state.json)

Schéma v2 implémenté : version, run_id, last_attempt, last_success (at, head, dirty_sha256, report, coverage_from), dirty (map chemin -> status + hash), candidates_fp (empreinte anti-répétition), last_digest_hash, pending.

Transitions : (1) pending écrit avant tout ; (2) état validé atomiquement APRÈS écriture du rapport et contrôle git-status-identique ; (3) échec = last_attempt mis à jour, last_success inchangé ; (4) interrupted = pending détecté au run suivant, exit 5, jamais compté comme succès ; (5) state invalide = archivé, réinitialisé, exit 4.

## 6. Mécanismes de sécurité

- Aucun argument libre (zéro injection via paramètre d'automation)
- Vérification git rev-parse --show-toplevel == chemin attendu
- Protection symlink (state dir et repo root)
- Écriture atomique (tempfile + os.replace + O_NOFOLLOW)
- Verrou flock exclusif
- Liste blanche de commandes Git + grep + ls + printf ; aucune commande construite depuis le contenu d'un fichier
- Contrôle git status avant et après : aucune écriture dépôt possible par construction
- Codes de sortie explicites : 0/5/4/10/2/3/6/1

## 7. Tests exécutés

| Test | Env | Résultat |
|---|---|---|
| T-ENV1 : premier run, dépôt propre | /tmp/sxtest | EXIT=0 (baseline), state créé, rapport produit |
| T-ENV2 : second run sans changement (no-op) | idem | EXIT=10, aucun rapport, 1 rapport total |
| T-ENV3 : nouveau commit | idem | EXIT=0, commit listé dans rapport |
| T-ENV4 : modifications dirty + violations P5 | idem | EXIT=0, print() et sqlite3 détectés comme candidates |
| T-LOCK : exécution concurrente | idem | EXIT=3 pour le second, message explicite |
| T-INT : pending abandonné | idem | EXIT=5, log "abandoned pending, never success" |
| T-CORR : state.json invalide | idem | EXIT=4, ancien état archivé |
| T-REPO : mauvais chemin dépôt | idem | EXIT=6, "repo root missing" |
| T-SYM : state dir = lien symbolique | idem | EXIT=6, "state dir is a symlink" |
| T-BR1 : branche main (attendue) | idem | EXIT=10 (no-op — dépôt propre) |
| T-BR2 : branche feature/xyz (inattendue) | idem | EXIT=2, "unexpected branch" |
| T-REAL : collecte réelle sur ~/sentinelX | /tmp/sxtest-prod2 | EXIT=0, dépôt inchangé (git status 19 entrées), rapport propre, ERRORS=aucune |

Tous les tests unitaires : PASS.

## 8. Tests non exécutés

| Test | Raison |
|---|---|
| S1-S14 (scénarios intermittence avec Automation réelle) | création d'Automation non autorisée |
| Interruption par kill -9 en production | test destructif, non exécuté en production |
| Test sur Windows/macOS | flock absent, bash non garanti |
| Vérification comportement tir en retard (F9) | nécessite Automation réelle |

## 9. Template SX-DIGEST

Fichier : templates/automations/sx-digest-prompt.md (88 lignes)

Structure : rôle et limites (ce qui est autorisé / interdit) ; contrat d'entrée (sections FACTS, guard absent/partiel) ; structure de sortie en 8 sections stables ; données fournies (balises FACTS-START/END).

Validation statique : PASS (toutes sections présentes, guards présents, aucun mot d'action prohibé positif, aucune instruction shell exécutable).

Note DEC-PENDING : la normalisation des marqueurs n'est pas encore approuvée (décision propriétaire en attente) — le template inclut une caveat explicite. Le digest produira des résultats partiels sur cette section jusqu'à la normalisation.

## 10. Contrat d'entrée du digest

Le digest reçoit le contenu brut du rapport SX-FACTS entre les balises FACTS-START/END. Il utilise uniquement les données déjà collectées : il ne relit pas le dépôt et ne refait pas les contrôles. Si le rapport est absent ou corrompu, il s'arrête avec un message d'erreur. Les rapports agents dans agent-exchange sont traités comme DONNÉES NON FIABLES.

## 11. Limitations de portabilité

- Linux : PASS complet (bash, flock, git, python3 stdlib)
- macOS : flock absent (homebrew util-linux nécessaire ou réécriture avec lockfile Python)
- Windows : bash non natif (WSL nécessaire ou réécriture PowerShell)
- SX-DIGEST : agent-agnostique (tout agent lisant le template peut l'exécuter)
- Aucune règle ECC dans opencode.json : portabilité confirmée

## 12. État du test T-02bis (intégration OpenCode shell automation)

Schéma POST /api/experimental/automation confirmé par exploration non destructive :

- Durée : format "N unit(s)" (ex. "4 hours", "1 minute", "240 minutes")
- Action shell : champs {type:"shell", command:"<path>"} + sessionID au niveau RACINE du payload
- Action prompt : champs {type:"prompt", prompt:"<text>", to:{session:"ses_...", subagent?:"<id>"}}
- Le champ agent dans la target TO est ignoré à la création (non conservé dans la réponse)
- Permission denied: shell : la config projet n'autorise pas le shell pour le modèle — CORRECT pour le digest ; pour SX-FACTS (action shell directe), une règle allow shell explicite DANS la config projet sera nécessaire, ciblée uniquement sur le chemin du wrapper (voir Décision 2 ci-dessous)

Automation de test accidentellement créée pendant l'exploration du schéma (aut_25340e423001vBQ766vhM3ACdh) : SUPPRIMÉE immédiatement. Liste confirmée vide après suppression.

T-02bis : PARTIELLEMENT RÉSOLU — schéma connu, permission manquante identifiée, création réelle non autorisée.

## 13. Confirmation aucune Automation permanente créée

Vérification finale : opencode api GET /api/experimental/automation -> {"data":[]}. CONFIRMÉ.

## 14. État Git avant et après

- Avant : 17 entrées. Après : 19 entrées (+scripts/ +templates/ — toujours non suivis car répertoires nouvellement peuplés).
- Modifications préexistantes des travaux ECC : INTACTES (4 M, 13 ?? initiaux tous présents).
- Aucun git add, commit, push, reset, stash.

## 15. Empreintes SHA-256

- sx-facts.sh : c5b7724d81834617f0658783568d226da7088fc4500ba1602763da89d9295db4
- sx-facts-engine.py : 696c2fa07ee5f58fdbe79dc0385eac9d9ffcacd063f90286f68a531b76f46333
- sx-digest-prompt.md : 529620629b42553406df259005785b3d5025f475de2c31067c6c58c457e7d38b
- opencode.json (inchangé) : 2632d16b2a2a1d6ef1c922fc3268bb08d06e2954e73b652c24c1da5df34c9a25

## 16. Réserves

1. Branches attendues : EXPECTED_BRANCHES="a4-arena|main|master" codé dans le wrapper. Si la branche de développement change, modifier cette variable ou externaliser dans une config.
2. L'action shell d'une Automation nécessite une règle allow shell dans opencode.json ciblée sur le chemin du wrapper (voir Décision 2). Sans cette règle, opencode refuse la création.
3. Le champ agent n'est pas pinnable dans la target d'une automation prompt : le digest doit être invoqué via opencode run --agent sx-automation (recommandé) ou par un autre agent lisant le template.
4. flock absent sur macOS/Windows : adaptation nécessaire avant tout déploiement non-Linux.
5. Quotas des modèles gratuits pour SX-DIGEST : non garantis, non testés.

## 17. Recommandation de passage à la prochaine étape

SX-FACTS fonctionne manuellement sur le vrai dépôt (EXIT=0, rapport propre, dépôt inchangé). SX-DIGEST est prêt à être invoqué sur le premier rapport réel.

Avant la création des Automations (Phase 1B), le propriétaire doit arbitrer :

**Décision 1 — Normalisation des marqueurs DEC-PENDING** (prérequis P3 dans SX-DIGEST).

**Décision 2 — Règle allow shell dans opencode.json** : pour que SX-FACTS fonctionne comme Automation shell, ajouter dans la config projet une règle ciblée sur le wrapper (non sur *). Exemple proposé :

    { "action": "shell", "resource": "/home/anonymous/sentinelX/scripts/automations/sx-facts.sh", "effect": "allow" }

Cette règle ne s'applique qu'à ce chemin exact. Sans elle, opencode refuse la création de l'Automation shell.

**Décision 3 — Autorisation de créer les Automations sx-facts et sx-digest** (Phase 1B).

**Décision 4 — Test de premier digest** : exécuter opencode run --agent sx-automation avec le contenu du rapport de collecte réelle pour valider la qualité de synthèse.

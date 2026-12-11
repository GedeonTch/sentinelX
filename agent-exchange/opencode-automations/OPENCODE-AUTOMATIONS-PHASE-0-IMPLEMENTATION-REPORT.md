# RAPPORT D'IMPLÉMENTATION — PHASE 0
**OpenCode Automations / SentinelX — Gouvernance et préparation**

- **Auteur :** Kiro (modèle Auto)
- **Date :** 2026-12-08
- **Autorisation :** propriétaire (mission Phase 0 du 2026-12-08) — la Phase 1 nécessite une autorisation distincte
- **Spécification de référence :** OPENCODE-AUTOMATIONS-PHASE-0-SPEC.md v2.0

---

## 1. Préflight initial (exécuté)

| Vérification | Résultat |
|---|---|
| Chemin du dépôt | /home/anonymous/sentinelX (git rev-parse --show-toplevel) |
| HEAD / branche | b763ca1c18160b76ea0683a1e88cfdf45eb1734a / a4-arena |
| Statut Git initial | 16 entrées : 4 modifiées, 12 non suivies (dont agent-exchange/opencode-automations/ et .kiro/specs/ecc-core-editor-adapters/ — agent ECC actif) |
| opencode.json projet | ABSENT avant l'opération (créé, section 5) |
| scripts/, scripts/automations/ | ABSENTS avant (créés) |
| templates/, templates/automations/ | ABSENTS avant (créés) |
| ~/.sx-automation/ | ABSENT avant (créé) — pas de lien symbolique, realpath conforme |
| CLI PATH | /home/anonymous/.opencode/bin/opencode, v2.4.5 |
| Serveur | http://127.0.0.1:49374 opérationnel, endpoint automations OK, liste vide |
| Backup 1.19.5 | /home/anonymous/.opencode/bin/opencode-1.19.5.bak — CONSERVÉ |

## 2. État Git avant / après

- Avant : 16 entrées (4 M, 12 ??) — détails section 1.
- Après : 17 entrées : les 16 préexistantes INTACTES + ?? opencode.json (nouveau, autorisé).
- Aucune commande Git d'écriture (add/commit/push/reset/checkout/clean/stash) exécutée.
- Note : scripts/automations/ et templates/automations/ sont vides, donc invisibles à git status (Git ne suit pas les répertoires vides) ; présence sur disque vérifiée ; ils entreront dans le suivi dès les fichiers Phase 1.

## 3. Répertoires créés ou vérifiés

| Répertoire | Action | Permissions |
|---|---|---|
| ~/sentinelX/scripts/ | créé (parent) | 775 (umask du dépôt) |
| ~/sentinelX/scripts/automations/ | créé, vide (Phase 1) | 755 |
| ~/sentinelX/templates/ | créé (parent) | 775 |
| ~/sentinelX/templates/automations/ | créé, vide (Phase 1) | 755 |
| ~/.sx-automation/ | créé | 700, owner anonymous |
| ~/.sx-automation/locks/ | créé | 700 |
| ~/.sx-automation/logs/ | créé | 700 |

Aucune donnée préexistante à préserver. state.json NON créé, conformément au mandat (initialisation par SX-FACTS en Phase 1).

## 4. Permissions appliquées

~/.sx-automation et sous-répertoires : mode 0700, propriétaire anonymous, pas de lien symbolique (vérifié). Répertoires du dépôt : permissions par défaut (rien de sensible à protéger à ce stade).

## 5. Configuration projet avant / après

Avant : aucun fichier ~/sentinelX/opencode.json (vérifié négatif).

Après : création du fichier (empreinte en section 13). Contenu effectif :

- $schema officiel.
- automations: true (explicite ; documente l'intention).
- agents.sx-automation : agent primary dédié aux sessions d'automatisation (SX-DIGEST), permissions : read/glob/grep allow ; edit, shell, webfetch, websearch, subagent, external_directory, skill, execute (Code Mode), read *.env, read *.env.*, read *opencode.json* : DENY.

Décision de conception (mandat 5.B) : AUCUNE règle restrictive au niveau racine. Les sessions interactives ordinaires dans le dépôt ne perdent AUCUNE capacité (shell, édition, web, sous-agents intacts). Les restrictions ciblent exclusivement l'agent sx-automation, sélectionnable via --agent sx-automation (ou le champ agent de l'automation, à confirmer en Phase 1 — test T-02bis).

Portée de chaque règle de l'agent (dernière gagnante) :

| Règle | Portée | Effet |
|---|---|---|
| read/glob/grep allow | dépôt (Location) | lecture fluide pour la synthèse |
| edit deny | tout chemin | aucun edit/write/patch par le modèle |
| shell deny | toute commande | aucun shell par le modèle |
| execute deny | Code Mode | aucun code arbitraire exécutable |
| webfetch/websearch deny | toute URL | aucune exfiltration |
| subagent/skill deny | tout | pas d'agents ni skills engendrés |
| external_directory deny | hors dépôt | config globale, secrets, .sx-automation : refusés |
| read *.env et *opencode.json* deny | secrets | jamais lus |

Vérification réelle exécutée (session de test, modèle gratuit, une requête) : tentatives shell, edit, lecture de la config globale. Observé : SHELL denied, EDIT denied, EXTERNAL_READ denied, avec preuve directe « Error: Permission denied: external_directory » sur ~/.config/opencode/opencode.json. Le deny execute (Code Mode) a été ajouté après le test (le modèle avait pu lancer un search Code Mode) et revalidé : l'agent charge ses règles, ordre conforme.

## 6. Policies globales — diff proposé, NON APPLIQUÉ

La configuration globale (~/.config/opencode/opencode.json) n'a PAS été modifiée (interdit par le mandat). Diff théorique prêt (lignes + à ajouter, le reste inchangé) :

    {
      ... contenu existant inchangé ...
    + "policies": [
    +   { "action": "shell", "resource": "git push *",    "effect": "deny" },
    +   { "action": "shell", "resource": "git commit *",  "effect": "deny" },
    +   { "action": "shell", "resource": "nmap *",        "effect": "deny" },
    +   { "action": "shell", "resource": "*masscan*",      "effect": "deny" }
    + ]
    }

Portée : TOUTES les sessions OpenCode de l'utilisateur, tous projets (les policies globales priment la config projet).

Conséquences : Copilot / Freebuff / tout projet utilisant OpenCode — git push et git commit deviendraient refusés depuis les sessions agent (pas depuis un terminal) ; tout workflow interactif demandant à l'agent de committer serait impacté. nmap/masscan refusés depuis toute session agent. Les approbations sauvegardées ne contournent pas un deny, mais les AUTOMATIONS shell existantes ne seraient PAS arrêtées par ces policies (approbation unique à la création) — limite documentée.

Alternatives projet (si refus des policies globales) : (a) compter sur le deny shell de l'agent sx-automation (déjà actif — couvre l'automatisation, pas l'interactif) ; (b) rules ask au lieu de deny (interactif protégé, non assisté bloqué). Recommandation : appliquer G1-G4 — risque minimal pour les workflows agent, bénéfice de sécurité global. DÉCISION AU PROPRIÉTAIRE (arbitrage Copilot/Freebuff inclus).

## 7. Tests et vérifications exécutés

| Test | Résultat |
|---|---|
| JSON opencode.json valide | PASS (python json.load) |
| Enregistrement de l'agent sx-automation | PASS (opencode debug agents : id, mode primary, 18 règles, ordre correct) |
| Deny de lecture externe (secrets) | PASS (preuve : Permission denied: external_directory) |
| Shell/edit refusés à l'agent | PASS (session de test ; les outils sont retirés à l'agent) |
| Endpoint automations propre | PASS (liste vide, aucune parasite) |
| CLI 2.4.5 / serveur 49374 | PASS |
| Sessions interactives préservées | PASS PAR CONSTRUCTION (aucune règle racine) — vérification comportementale complète NON EFFECTUÉE |
| Règles exigeant une Automation réelle (approbation unique, pause, redémarrage) | NOT PERFORMED (création non autorisée) — tests préparés pour la Phase 1 |

## 8. Résultats et limites

Réussi : préflight complet, répertoires, configuration projet, validation d'agent avec preuve, traçabilité complète.
Limites : (a) le champ agent d'une automation prompt n'est pas confirmé (schéma POST inconnu — si non pinnable, le digest passera par opencode run --agent sx-automation, recommandé de toute façon) ; (b) policies globales en attente d'arbitrage ; (c) vérification interactive structurelle, pas comportementale.

## 9. Procédure de sécurité et rollback

Sécurité (faits établis, à conserver comme référence) :

- Une approbation shell d'automation est valable UNE FOIS, à la création ; modifier une règle de permission ne révoque PAS une automation existante.
- Hiérarchie d'arrêt : 1) pause de l'automation (immédiat, ciblé, historique conservé) ; 2) suppression (immédiat, définitif) ; 3) automations: false global (coupe tout ; à la réactivation, pause+reprise de chaque entrée) ; 4) opencode service stop.
- Aucune automation ne peut être arrêtée « en changeant une règle » : seule pause/suppression/désactivation agit réellement. La protection continue est dans le wrapper (couche 2, Phase 1).
- Audit permanent : opencode api GET /api/experimental/automation (ou panneau Desktop).

Rollback (complet, testable) :

- Config projet : rm ~/sentinelX/opencode.json (le fichier n'existait pas avant — retour à l'état antérieur exact).
- Répertoires dépôt : rmdir scripts/automations scripts templates/automations templates (vides, sans perte).
- Runtime : rm -rf ~/.sx-automation (régénérable — aucune donnée stockée à ce jour).
- CLI : restaurer opencode-1.19.5.bak si un retour 1.19.5 était voulu.
- Le rollback total de la Phase 0 = les trois suppressions ci-dessus. Rien d'autre n'a été modifié.

## 10. État du CLI et du service

CLI : /home/anonymous/.opencode/bin/opencode — v2.4.5 — communique avec le serveur Desktop (127.0.0.1:49374). Service actif, aucune perturbation des sessions en cours (aucune commande invasive exécutée). Aucune mise à jour, aucune suppression, backup 1.19.5 intact.

## 11. Travaux Phase 1 volontairement non exécutés

sx-facts.sh, sx-digest-prompt.md, state.json, création des automations sx-facts et sx-digest, trigger every 4h, marqueurs DEC-PENDING, tests S1-S14. Tout est spécifié (Document B v2.0) et prêt pour autorisation.

## 12. Critères d'acceptation

| # | Critère | Statut |
|---|---|---|
| 1 | Chemins approuvés préparés et vérifiés | PASS |
| 2 | Permissions 0700 du répertoire runtime | PASS |
| 3 | CLI 2.4.5 confirmé | PASS |
| 4 | Fonctionnement du serveur documenté | PASS |
| 5 | Configuration projet sûre, sans régression interactive | PASS (structurel ; comportemental partiel) |
| 6 | Policies globales en diff, non appliquées | PASS (en attente d'arbitrage) |
| 7 | Procédure sécurité/rollback disponible | PASS |
| 8 | Opérations traçables | PASS |
| 9 | Aucun changement non autorisé | PASS |
| 10 | Dépôt et modifications préexistantes préservés | PASS |

## 13. Empreintes SHA-256

- ~/sentinelX/opencode.json : 2632d16b2a2a1d6ef1c922fc3268bb08d06e2954e73b652c24c1da5df34c9a25
- Répertoires créés vides : pas d'empreinte applicable.

## 14. Décisions restant au propriétaire

1. Appliquer (ou non) les policies globales G1-G4 (diff section 6) — arbitrages Copilot/Freebuff inclus.
2. Autoriser la Phase 1 (wrappers + automations) — autorisation distincte.
3. Conserver ou archiver la session de test sx-perm-test.

## 15. Modèle utilisé

Auto (sélection dynamique serveur). Aucune vérification non exécutée n'est présentée comme réussie.

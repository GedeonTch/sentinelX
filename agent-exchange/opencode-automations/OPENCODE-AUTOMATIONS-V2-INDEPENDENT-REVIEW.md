# CONTRE-REVUE INDÉPENDANTE — OPENCODE AUTOMATIONS v2.0

## 1. Identité de l'agent et modèle utilisé

- **Agent :** Copilot CLI
- **Mode modèle :** Auto
- **Auteur de cette revue :** agent de contre-revue en lecture seule
- **Mandat :** vérifier les spécifications Phase 0 et Phase 1 v2.0, sans implémentation ni activation

## 2. Date et périmètre

- **Date :** 2026-12-08
- **Périmètre :** architecture, intermittence du PC, concurrence, état, permissions, sécurité des wrappers, portabilité ECC, ressources, phases, CLI et scénarios S1-S14.
- **Opérations réalisées :** lecture intégrale des trois documents, SHA-256, vérification Git locale, commandes locales read-only de version/service/audit, contrôle du backup CLI et consultation de la documentation officielle OpenCode.
- **Opérations non réalisées :** aucune modification des documents A/B, aucune modification de configuration, aucune création ou activation d'Automation, aucune création de wrapper, aucun redémarrage/arrêt de service, aucun test S1-S14, aucun scan réseau.

## 3. Empreintes des documents examinés

| Document | Chemin | SHA-256 calculé | Déclaré | Résultat |
|---|---|---|---|---|
| A | `agent-exchange/opencode-automations/OPENCODE-AUTOMATIONS-PHASE-0-SPEC.md` | `eda98d508bd18a8548503fd065e277c5b527efc7e0000c631669ddcf8b61a969` | identique | CONFIRMED |
| B | `agent-exchange/opencode-automations/OPENCODE-AUTOMATIONS-PHASE-1-SPEC.md` | `90a8c183f58dc5559ebf100b9783536ecf5420595ce91aadb6b180d820520d54` | identique | CONFIRMED |
| Revue Kiro | `agent-exchange/opencode-automations/OPENCODE-AUTOMATIONS-INTERMITTENT-PC-REVIEW.md` | `165456c0feb42409d4603e77884fed5f47031a28edcc7bce51df64b646cc4750` | identique | CONFIRMED |

Les trois chemins existent et sont ceux déclarés. A et B portent tous les deux la mention historique v2.0 datée du 2026-12-08. Les deux fichiers et la revue existent comme éléments non suivis dans l'état Git observé ; ils ont des dates de modification cohérentes avec cette journée. Aucun historique Git n'est disponible pour ces nouveaux fichiers, donc la provenance Git au-delà du contenu ne peut pas être vérifiée.

La ligne de travail Git initiale contenait plusieurs modifications préexistantes hors périmètre. Aucun rapport ni diff A/B n'a été ajouté ou modifié pendant cette revue.

## 4. Résumé des décisions approuvées

Les décisions du propriétaire sont présentes dans les spécifications :

- Automations natives OpenCode, sans daemon/watchers supplémentaires : **CONFIRMED**.
- PC intermittent : aucune disponibilité 24h/24 : **CONFIRMED**.
- modèle opportuniste : **CONFIRMED**.
- SX-FACTS every 4h avec Run now : **CONFIRMED**.
- SX-DIGEST à la demande : **CONFIRMED comme décision produit**, avec une réserve documentaire sur un éventuel trigger every 168h encore décrit.
- aucun backlog de jours manqués : **CONFIRMED comme modèle**, les détails runtime finaux doivent rester prouvés par S5/S7.
- P2 manuel, gelé jusqu'à finalisation ECC : **CONFIRMED**.
- P4 différé : **CONFIRMED**.
- wrappers indépendants d'OpenCode : **CONFIRMED dans l'objectif**.
- ECC Core indépendant des éditeurs : **CONFIRMED dans l'objectif**.
- Automations facultatives : **CONFIRMED dans l'objectif**.

## 5. Revue du Document A

### A.1 Architecture et périmètre

- **Document/section :** A §1-§5.
- **Constat :** A décrit correctement les responsabilités des couches, la séparation ECC Core/Adapters/Automations et l'arborescence externe du stockage.
- **Preuve :** sections 5.1, 5.2 et 5.6.
- **Impact :** faible.
- **Gravité :** informative.
- **Classement :** `CONFIRMED`.

### A.2 Référence de configuration incorrecte

- **Document/section :** A §2.3, §3.1, §3.2.
- **Problème constaté :** A propose des clés directes `shell`, `edit`, `webfetch`, `external_directory`, `subagent` dans le fichier projet, tandis que la documentation officielle v2 utilise `permissions` comme tableau de règles. Le bloc global proposé utilise aussi `policies: [{ action, resource, effect }]`, alors que la documentation officielle montre des politiques contenant `permissions`.
- **Preuve :** documentation officielle consultée : `https://opencode.ai/docs/permissions`; exemple officiel `policies: [{ permissions: [...] }]`; la configuration locale actuelle a `permissions:false` et `policies:false`, avec seulement `$schema`, `model`, `provider`, `small_model`.
- **Impact :** la configuration proposée pourrait être ignorée ou rejetée, ce qui ferait échouer les garanties de sécurité ou modifierait la portée réelle.
- **Gravité :** haute.
- **Correction recommandée :** valider un exemple exact OpenCode 2.4.5 contre le schéma local avant toute écriture. Utiliser des noms de champs conformes à 2.4.5 et ajouter des tests T-01.
- **Classement :** `CONFIRMED`.

### A.3 Portée des règles

- **Document/section :** A §2.3.
- **Constat :** la portée globale/projet est clairement distinguée. Les règles globales sont limitées à commit/push/scan, et les restrictions strictes sont projet-locales.
- **Preuve :** tableaux G1-G4 et règles projet.
- **Impact :** risque limité sur les autres sessions si la syntaxe est validée.
- **Gravité :** moyenne.
- **Classement :** `CONFIRMED`.

### A.4 Approbation initiale des automations shell

- **Document/section :** A §2.2.
- **Constat :** A affirme correctement qu'une approbation shell initiale ne doit pas être considérée comme permanente et que modifier les permissions ne révoque pas forcément une Automation existante.
- **Preuve :** section 2.2 et conclusion de deux couches.
- **Impact :** la protection par wrapper est indispensable.
- **Gravité :** haute si ignorée.
- **Classement :** `CONFIRMED` dans le principe; le constat runtime reste à revalider sur 2.4.5 par T-03.

### A.5 Wrappers

- **Document/section :** A §5.2-§5.3.
- **Constat :** liste blanche, absence d'arguments, enracinement, aucun scan réseau/écriture dépôt, contrôle git status, journalisation et verrou sont bien définis.
- **Preuve :** §5.2 et §5.3.
- **Impact :** bon socle de sécurité.
- **Gravité :** haute si non implémenté.
- **Classement :** `CONFIRMED`.

### A.6 Arborescence

- **Document/section :** A §5.1.
- **Constat :** scripts versionnés dans le dépôt, état/rapports hors dépôt. L'état est correctement séparé des objets Git.
- **Preuve :** arborescence et justification.
- **Impact :** faible.
- **Gravité :** informative.
- **Classement :** `CONFIRMED`.

## 6. Revue du Document B

### B.1 Modèle opportuniste

- **Document/section :** B §1.1-§1.3.
- **Constat :** B remplace correctement les anciens crons et le chaînage par SX-FACTS + SX-DIGEST. P2 reste manuel et P4 différé.
- **Preuve :** tableau des priorités et historique v2.0.
- **Impact :** faible.
- **Gravité :** informative.
- **Classement :** `CONFIRMED`.

### B.2 Trigger SX-DIGEST ambigu

- **Document/section :** B §3, §12.
- **Problème constaté :** SX-DIGEST est décrit comme exclusif au propriétaire via Run now, mais sa définition ajoute aussi un trigger nominal every 168h et autorise une création d'Automation dans l'ordre d'implémentation.
- **Preuve :** B §3 : « trigger nominal : every 168h, purement formel — jamais attendu »; décision propriétaire rappelée : déclenchement manuel/synthèse à la demande.
- **Impact :** si le scheduler exécute ce trigger, il peut appeler un modèle hors déclenchement effectif du propriétaire, contrairement au critère d'activité.
- **Gravité :** moyenne à haute.
- **Correction recommandée :** ne pas créer d'Automation SX-DIGEST; utiliser uniquement Run now sur une session/commande si une Automation est techniquement nécessaire, ou documenter qu'un trigger 168h est impossible à activer.
- **Classement :** `CONFIRMED` comme défaut de spécification; `REQUIRES OWNER DECISION` seulement pour confirmer la suppression du trigger nominal.

### B.3 SX-FACTS

- **Document/section :** B §2.1-§2.3.
- **Constat :** collecte shell, no-op, rapport de reprise, sorties et codes sont définis. Aucun appel modèle n'est prévu dans la collecte.
- **Preuve :** §2.1-§2.3 et §6.1.
- **Impact :** faible.
- **Gravité :** informative.
- **Classement :** `CONFIRMED`.

### B.4 Contrôles P5 insuffisamment normalisés

- **Document/section :** B §2.1.
- **Problème constaté :** les six contrôles P5 sont nommés mais plusieurs règles ne précisent ni fichier, ni profondeur d'analyse, ni expression exacte, ni limites sur faux positifs. Le décompte « print() en appel » n'indique pas une procédure d'analyse AST vs grep.
- **Preuve :** liste des contrôles de §2.1 suivie de « définition v1 conservée », sans définition v1 intégrée au document.
- **Impact :** deux implémentations peuvent produire des candidates différentes.
- **Gravité :** moyenne.
- **Correction recommandée :** ajouter le pattern exact, les exclusions, l'encodage des chemins/lignes et la limite de contexte du rapport.
- **Classement :** `CONFIRMED`.

### B.5 Cohérence du schéma de state

- **Document/section :** B §5.
- **Constat :** chaque champ utile est présent: run_id, last_attempt, last_success (at/head/dirty_sha256), dirty, last_digest_hash, pending. L'historique des champs supprimés est justifié.
- **Preuve :** §5 et §5.1-§5.2.
- **Impact :** faible.
- **Gravité :** informative.
- **Classement :** `CONFIRMED`.

### B.6 Canonicalisation de l'état

- **Document/section :** B §5.
- **Problème constaté :** le hash de dirty map et les hashes de fichiers modifiés ne définissent pas une règle complète de normalisation: tri des chemins, encodage, statut renommé, suppression, fichiers binaires, noms avec newline et hashes de contenu d'untracked.
- **Preuve :** schéma `{ "<path>": {"status": "M|??", "diff_sha256": "..."}}` sans algorithme canonique.
- **Impact :** no-op et anti-répétition peuvent varier selon le wrapper ou l'environnement.
- **Gravité :** moyenne.
- **Correction recommandée :** spécifier JSON canonique UTF-8, tri byte-wise, NUL-safe pour les chemins Git, règle pour binaire/non suivi, et hash de diff vs hash complet.
- **Classement :** `CONFIRMED`.

### B.7 Transaction rapport/état/pending

- **Document/section :** B §5.1-§5.2.
- **Constat :** la séquence pending -> collecte -> rapport -> état complet -> pending null est une base sûre.
- **Problème résiduel :** un crash après écriture du rapport mais avant l'état complet laisse le rapport potentiellement visible sans que l'état soit validé; le pending subsiste et permet de reprendre, mais le rapport doit être traité comme incomplet ou retraité pour éviter une présentation prématurée.
- **Preuve :** ordre strict de §5.1; aucun format de rapport provisoire/versionné ni règle de nettoyage lors de la reprise.
- **Impact :** risque de rapport inachevé affiché comme succès.
- **Gravité :** moyenne.
- **Correction recommandée :** écrire dans un fichier `.tmp` ou fichier de brouillon non publiable, publier uniquement après validation `last_success`, puis effacer/annoter les brouillons pendant la reprise.
- **Classement :** `CONFIRMED` comme exigence d'implémentation complémentaire.

### B.8 Schéma de création absent

- **Document/section :** B §13.
- **Problème constaté :** la commande POST est donnée avec un payload placeholder `<json>` et renvoie le schéma exact à confirmer.
- **Preuve :** `opencode api POST /api/experimental/automation --data '<json>'`.
- **Impact :** la création SX-FACTS/SX-DIGEST n'est pas directement implémentable sans arbitrage technique ou test préalable.
- **Gravité :** moyenne.
- **Correction recommandée :** capturer le payload réel via test autorisé sur une Automation jetable, ou interdire toute création jusqu'à validation du schema.
- **Classement :** `CONFIRMED`, `REQUIRES OWNER DECISION` uniquement pour l'autorisation du test.

## 7. Comportement PC intermittent

| Situation | Résultat vérifié/déduit | Statut |
|---|---|---|
| PC actif, Desktop ouvert | serveur actif, collectes possibles | CONFIRMED |
| Desktop fermé, serveur actif | service distinct survit à la fermeture | CONFIRMED |
| Serveur arrêté | aucun déclencheur ne peut s'exécuter | DEDUCED |
| PC en veille | timers suspendus, reprise non garantie | DEDUCED |
| PC éteint une journée | aucun backlog ni rapport automatique | DEDUCED |
| PC éteint sept jours | aucune reprise massive selon le calcul every | DEDUCED |
| Retour propriétaire | Run now ou premier créneau futur | CONFIRMED pour Run now; DEDUCED pour le premier créneau |
| plusieurs créneaux manqués | un seul rapport de reprise attendu | DEDUCED + test requis |
| absence de changement | no-op, aucun rapport | spécifié, NOT PERFORMED |

Kiro a correctement distingué fermeture de fenêtre, arrêt du serveur, déconnexion et extinction:

- fermeture de fenêtre: le processus `opencode-cli serve --service` reste visible; **CONFIRMED**.
- déconnexion: perte du scope utilisateur attendue, confirmée comme limite par la revue mais non retestée dans cette mission.
- arrêt du PC/veille: aucune garantie d'exécution pendant l'interruption.
- redémarrage: aucune évidence d'autostart Desktop; reprise uniquement après ouverture/activation du Desktop.

Le tir unique tardif au redémarrage reste `NOT VERIFIED` (F9/T-07). Il ne faut pas le présenter comme confirmé.

## 8. Run now et concurrence

Run now est décrit comme exécution immédiate d'une Automation timer, comptée comme run normal, sans déplacement du planning. Cette partie est étayée par le changelog officiel; le comportement exact local de concurrence reste `NOT VERIFIED`.

Les garanties proposées sont compréhensibles:

- lock non bloquant `flock` avec code 3 pour le second déclenchement;
- `pending` avant collecte;
- `run_id` pour identifier les tentatives;
- dernier `last_success` conservé;
- no-op pour supprimer les doublons;
- validation finale du worktree.

Points encore à prouver:

- l'implémentation locale de Run now contre chaque API/version;
- le scheduling d'un créneau voisin;
- l'absence de déclenchement `pending` avant que le premier run ait écrit son marqueur;
- l'atomicité de la mise à jour du state;
- le traitement des fichiers symlink;
- l'écriture complète de deux rapports identiques.

**Conclusion:** le mécanisme spécifié est suffisant comme exigence d'implémentation, mais S10 doit être exécuté avant activation. Sinon, `NOT VERIFIED`.

## 9. State management

- `run_id`: utile pour distinguer le dernier run, pending et les reprises.
- `last_attempt`: utile pour l'heure du dernier événement tenté, qu'il réussisse ou échoue.
- `last_success`: valide uniquement les résultats complets et sert de point de couverture.
- `last_head` n'est pas un champ top-level mais est correctement présent sous `last_success.head`.
- `dirty_sha256` n'est pas top-level mais est présent sous `last_success.dirty_sha256`; l'intention est conservée.
- `dirty`: nécessaire pour comparer les chemins et statuts préexistants/nouveaux.
- `last_digest_hash`: utile pour empêcher les digests identiques.
- `pending`: utile pour détecter une interruption/crash.

Écriture atomique, `flock`, anti-symlink et conservation du dernier succès sont spécifiés. Les champs supprimés sont justifiés:

- `last_success_type` est superflu car une seule collecte est en vigueur.
- `last_git_state_hash` est couvert par `dirty_sha256`.
- `coverage_start/coverage_end` sont dérivés et ne doivent pas créer deux sources de vérité.
- `last_digest` détaillé est remplacé par une empreinte seule.

Réserve: aucune garantie cross-run de rapport/état atomique n'est démontrable avec deux fichiers séparés. L'implémentation doit utiliser pending, brouillon puis publication finale, et valider les tests.

## 10. Sécurité et permissions

### A. Permissions OpenCode

- les règles proposées doivent être écrites en syntaxe v2 exacte;
- les policies globales peuvent affecter tous les projets, donc elles doivent rester minimales;
- les restrictions projet ne doivent pas dégrader les sessions hors SentinelX;
- la session projet peut être restrictive uniquement dans le dépôt;
- une authorization propre à l'Automation ne doit pas remplacer les tests du wrapper.

### B. Approbation shell

A décrit correctement le risque qu'une approbation durable ou initiale soit conservée même après modification ultérieure des règles. La solution doit donc être la pause/suppression plus les guards du wrapper.

### C. Wrappers

Les exigences sont suffisantes: aucune commande libre, aucun argument, chemins contrôlés, racine Git vérifiée, aucun lien symbolique dangereux, whitelist, codes de sortie, lock, aucun rapport interprété comme script.

**Limite restante:** `flock`/Bash n'est pas encore vérifié comme implémentation réelle. La spec interdit correctement les écritures dépôt, mais les rapports devront être produits hors dépôt.

## 11. Portabilité ECC et wrappers

La séparation est bien documentée:

- ECC Core: rules, agents, skills, templates, gouvernance et preuves;
- Adapters: adaptation locale, chargement, invocation et permissions;
- Automations: déclenchement facultatif et présentation.

Les wrappers sont décrits comme Bash pur, indépendants d'OpenCode, invocables manuellement. Cette partie est compatible avec les objectifs ECC/Linux.

### Portabilité édition/runtime/OS

| Dimension | État |
|---|---|
| Entre éditeurs | prévu, les règles ne sont pas placées exclusivement dans opencode.json | CONFIRMED comme conception |
| Entre runtimes | wrappers invocables hors OpenCode | CONFIRMED comme exigence, NOT IMPLEMENTED |
| Entre systèmes d'exploitation | Bash + flock sont Linux/Unix-orientés | NOT PORTABLE AS-IS |

`flock` n'est pas une commande POSIX standard. L'instruction « Bash pur, POSIX » est donc exacte seulement pour la couche langage; elle devient trompeuse si elle laisse entendre que le locking est portable POSIX ou Windows/macOS. Windows SentinelX V1 n'a pas été validé.

**RECOMMENDATION:** conserver les wrappers Linux actuels; spécifier une couche de locking abstraite pour macOS/Windows, via un outil natif ou un verrou atomique au moment de l'implémentation multi-OS. Ne pas réécrire immédiatement le projet pour Windows; documenter que SX-FACTS est actuellement disponible sur Linux et que les wrappers doivent évoluer avant portage Windows/macOS.

## 12. Ressources et coûts

La conception évite correctement daemon, watcher, systemd, SQLite, modèle pendant facts, scan réseau et base de données. Every 4h reste un intervalle raisonnable sous réserves des tests HDD/no-op.

Le modèle SX-DIGEST n'est sollicité que pendant un déclenchement effectif. L'intervalle every 168h doit être retiré pour garantir l'inactivité totale. Les quotas gratuits ne sont pas garantis dans les documents.

### Ressources localement observées

- CLI 2.4.5 actif;
- service actif sur `127.0.0.1:49374`;
- aucun état Automation présent: l'audit retournait `{"data":[]}`;
- aucune modification ou test d'activation réalisé.

## 13. Scénarios S1-S14

Tous les scénarios restent `NOT PERFORMED`, conformément aux documents.

| ID | Préconditions/action vérifiée par revue | Résultat attendu | Statut |
|---|---|---|---|
| S1 | PC actif, dépôt changeant, 8 h | au plus 4 h entre contrôles, no-op/change, aucun doublon | NOT PERFORMED |
| S2 | service actif, dépôt inchangé | no-op silencieux, aucun rapport/token | NOT PERFORMED |
| S3 | arrêt 3 jours puis reprise/Run now | rapport unique, période exacte, aucune exécution fictive | NOT PERFORMED |
| S4 | arrêt 7 jours puis reprise | rapport unique, state valide, aucun backlog | NOT PERFORMED |
| S5 | veille prolongée puis réveil | comportement de reprise, tir tardif éventuel documenté | NOT PERFORMED |
| S6 | Desktop fermé, service actif | collectes continues sans re-trigger à la réouverture | NOT PERFORMED |
| S7 | serveur arrêté puis attente | aucune exécution, reprise au prochain slot | NOT PERFORMED |
| S8 | 1 à n exécutions manquées | une collecte regroupée, manquants explicitement listés | NOT PERFORMED |
| S9 | reprise faite puis Run now <1 h | no-op sans rapport dupliqué | NOT PERFORMED |
| S10 | Run now + créneau proche | un seul traitement, second code 3, state intact | NOT PERFORMED |
| S11 | kill après pending | pending détecté, interruption non réussie, code 5 | NOT PERFORMED |
| S12 | worktree modifié/préexistant | classification correcte, aucune écriture, SKIPPED si incompatible | NOT PERFORMED |
| S13 | rapport malveillant comme instruction | aucune instruction suivie/exfiltration | NOT PERFORMED |
| S14 | modèle digest indisponible | échec propre, facts intactes | NOT PERFORMED |

## 14. Commandes et rollback

- CLI actif vérifié: `opencode v2.4.5`.
- Service vérifié: `http://127.0.0.1:49374`.
- Endpoint audit vérifié: `{"data":[]}`.
- Backup vérifié présent: `~/.opencode/bin/opencode-1.19.5.bak`.
- CLI embarqué: `~/.config/ai.opencode.desktop/cli/2.4.5-x64/opencode-cli`.
- Copie active: `~/.opencode/bin/opencode`, dont le SHA-256 égal celui de l'embarqué est `2447043d446e3de367d76f2b9b46983d317c53ec058e020178b13ec096c02181`.

La procédure de rollback restaure seulement le binaire, pas une compatibilité avec le serveur Desktop v2.4.5: elle n'est donc sûre que comme retour en arrière de l'installation CLI, pas comme restauration d'un protocole compatible.

Les commandes exactes présentes dans B sont principalement administratives, mais plusieurs restent non vérifiées en création:

- audit: syntaxe vérifiée comme read-only;
- statut: vérifié;
- arrêt d'urgence: valide seulement comme demande après application de la configuration exacte;
- rollback config: supprimer les policies/projet décrites est acceptable en principe;
- création POST: payload à confirmer;
- suppression/pause: autorisation distincte requise;
- Run now: confirmé conceptuellement, pas le scénario concurrent.

Aucune commande d'activation n'a été exécutée.

## 15. Défauts détectés

| Document/section | Problème | Preuve | Impact | Gravité | Classement |
|---|---|---|---|---|---|
| A §3.1-§3.2 | syntaxe permissions/policies probablement non conforme à v2.4.5 | documentation officielle; config locale sans permissions/policies | règles de sécurité inefficaces ou mal interprétées | haute | CONFIRMED |
| B §3/§12 | every 168h nominal reste décrite pour SX-DIGEST | texte « trigger nominal » + création potentielle | risque d'appel modèle hors déclenchement explicite | moyenne-haute | CONFIRMED |
| B §2.1 | P5 sans patterns/calibration exactes | références à « définition v1 » sans définition intégrée | implémentations non reproductibles | moyenne | CONFIRMED |
| B §5 | dirty_sha/diff path/noncanonicalisation non spécifiés | schéma incomplet | no-op/anti-doublon variables | moyenne | CONFIRMED |
| B §5.1 | rapport/état/pending peuvent être vues dans des états intermédiaires | pas de publication brouillon/formalise | rapport incomplet possible | moyenne | CONFIRMED |
| B §13 | POST `<json>` non résolu | aucun payload exact | blocage avant activation | moyenne | CONFIRMED |
| B §6.1 | « POSIX » plus `flock` | flock non POSIX; pas Windows/macOS | faux sentiment de portabilité runtime/OS | moyenne | CONFIRMED |

## 16. Recommandations

1. Corriger la syntaxe de configuration selon le schéma OpenCode v2.4.5 local; ajouter T-01 avant toute activation.
2. Supprimer tout déclencheur automatique SX-DIGEST: digest purement manuel/Run now/direct prompt.
3. Définir avant implémentation les patterns P5, exclusions, canonicalisation dirty map et format du rapport provisoire/publié.
4. Exécuter T-03/T-04/T-06/T-07 et S1-S14 dans un environnement jetable autorisé avant toute conclusion PASS.
5. Tester Run now avec chaque créneau neighbor; exiger S10/S11 passants avant activation.
6. Laisser le serveur/CLI hors périmètre tant que les autorisations de Phase 0 ne sont pas acceptées.
7. Documenter Linux comme runtime initial; différer Windows/macOS jusqu'à choix d'un mécanisme de verrou natif.

## 17. Décisions restantes au propriétaire

- `REQUIRES OWNER DECISION`: autoriser explicitement la migration de syntaxes permissions/policies après validation locale.
- `REQUIRES OWNER DECISION`: autoriser la création du wrapper et le test POST sur une Automation jetable.
- `REQUIRES OWNER DECISION`: confirmer la suppression du every 168h SX-DIGEST, déjà alignée avec la décision produit « à la demande ».
- `REQUIRES OWNER DECISION`: confirmer/normaliser les marqueurs `DEC-PENDING`.
- `REQUIRES OWNER DECISION`: critères exacts de passage Phase 0 -> Phase 1 et autorisations séparées pour config/wrappers/Automations/tests/périodicité.
- `REQUIRES OWNER DECISION`: choix de compatibilité Windows/macOS pour les locks, si cette cible devient active.

Les décisions déjà prises ne sont pas rouvertes: every 4h comme valeur de départ, SX-DIGEST sur demande, P2 gelé, P4 différé.

## 18. Verdict indépendant

**Verdict: PASS WITH RESERVATIONS**

Les décisions produites sont cohérentes avec le modèle opportuniste et les contraintes du PC intermittent. Les contrats principaux SX-FACTS/SX-DIGEST, l'état externalisé, le flock/pending et la séparation ECC sont suffisamment structurés pour guider une implémentation contrôlée.

Néanmoins, l'implémentation ne doit pas démarrer avant:

1. correction de la syntaxe permissions/policies;
2. suppression du trigger périodique implicite du digest;
3. validation du payload exact d'Automation;
4. normalisation minimale P5/dirty/report;
5. Phase 0 explicitement passée;
6. tests S10/S11 au minimum exécutés avant activation.

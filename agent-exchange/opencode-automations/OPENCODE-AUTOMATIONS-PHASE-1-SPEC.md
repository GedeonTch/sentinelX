# OPENCODE AUTOMATIONS — SPÉCIFICATION TECHNIQUE PHASE 1
**Automatisations natives opportunistes en lecture seule — v2.0**

- **Auteur :** Kiro (modèle Auto)
- **Date :** 2026-12-08 — version 2.0
- **Statut :** spécification révisée — aucune automation créée, aucun wrapper créé
- **Décideur :** propriétaire uniquement
- **Prérequis :** Phase 0 exécutée et acceptée (permissions, policies, arborescence, CLI)
- **Contraintes bloquantes :** P2 gelé jusqu'à la fin de la finalisation ECC et autorisation distincte ; P4 hors de cette phase

### Historique de révision

| Version | Date | Nature |
|---|---|---|
| 1.0 | 2026-12-08 | spécification initiale : crons quotidien 08:30/08:45 et hebdo lundi 07:00/07:15, chaînage S/P 15 min, deux réveils P par semaine |
| 2.0 | 2026-12-08 | révision après la revue intermittente (OPENCODE-AUTOMATIONS-INTERMITTENT-PC-REVIEW.md) et l'arbitrage propriétaire : abandon de TOUS les crons calendaires ; modèle opportuniste SX-FACTS + SX-DIGEST ; P1 intégré à SX-FACTS, P3 à SX-DIGEST, P5 scindé (statique en collecte, synthèse en digest) ; reprise regroupée ; wrappers éditeur-agnostiques (ECC) ; tests S1-S14 |

Décisions abandonnées en v2.0 (traçabilité) : cron quotidien P1, cron hebdo P3+P5, chaînage 15 minutes, synthèse automatique planifiée, session dédiée consommatrice de tokens à chaque réveil. Toutes remplacées par le modèle opportuniste approuvé.

---

## 1. Architecture opportuniste

### 1.1 Principe

Le PC du propriétaire n'est pas un serveur 24h/24. Le système ne crée AUCUNE obligation de disponibilité et ne suppose AUCUN événement natif de reprise (vérifié absent sur 2.4.5). Deux composants seulement :

- SX-FACTS : collecte périodique de faits vérifiables. Action shell, wrapper bash pur, ZÉRO modèle, zéro écriture dépôt. Trigger every 4h (valeur de conception, ajustable — section 10) + Run now à la demande.
- SX-DIGEST : synthèse interprétée à partir des faits collectés. Déclenché exclusivement par le propriétaire (Run now). Utilise un modèle gratuit, uniquement au moment du déclenchement.

Répartition inchangée de la philosophie SentinelX : détection mécanique déterministe (SX-FACTS), explication par modèle (SX-DIGEST). Le modèle ne détecte rien, ne décide rien, n'écrit rien dans le dépôt.

### 1.2 Comportement pendant indisponibilité (faits établis, revue 2026-12-08)

- Serveur absent (PC éteint, veille, non ouvert) : aucune exécution, aucun token, aucun backlog. Structurel : le planificateur vit dans le serveur.
- Le serveur d'arrière-plan survit à la fermeture de la fenêtre Desktop (vérifié) ; il meurt à la déconnexion ; au boot, il ne revient qu'à l'ouverture de Desktop (aucun autostart).
- Exécutions manquées : SAUTÉES, aucun rattrapage (déduit du code 2.4.5 : next-due avance au prochain créneau futur). Un éventuel tir unique en retard au démarrage reste NON VÉRIFIÉ (test S5).
- Run now (changelog officiel 2.4.5) : exécution immédiate d'une automation timer depuis Desktop, comptée comme run normal, planning intact.

### 1.3 Nouvelle organisation des priorités (décision propriétaire)

| Priorité d'origine | Nouvelle organisation |
|---|---|
| P1 — Project Monitor | intégré à SX-FACTS |
| P2 — Delivery Check | manuel, gelé jusqu'à fin ECC + autorisation distincte |
| P3 — Decision Tracker | intégré à SX-DIGEST |
| P4 — Doc Maintainer | différé, hors de cette phase |
| P5 — Quality Guard | contrôles statiques dans SX-FACTS ; interprétation dans SX-DIGEST |

Il n'existe plus cinq automatisations indépendantes : deux composants, deux rôles.

---

## 2. SX-FACTS — collecte périodique de faits

- **Identifiant :** sx-facts
- **Déclencheur :** every 4h (valeur de conception, section 10) ; Run now à la demande. Aucun cron calendaire.
- **Action :** shell — exécution de ~/sentinelX/scripts/automations/sx-facts.sh, sans argument.
- **Nature :** bash pur, éditeur-agnostique, invocable depuis un terminal, un autre éditeur ou un futur orchestrateur (séparation ECC Core / Adapters / Automations, Document A section 5.6).
- **Modèle :** AUCUN pendant la collecte périodique.
- **Entrées :** dépôt (lecture seule : git status, log, show --stat, diff --check, greps), state.json (lecture/écriture atomique).
- **Sorties :** rapport de collecte structuré ~/.sx-automation/reports/AAAA-MM-JJ-THHMM-sx-facts.md + mise à jour atomique de state.json + log.
- **Codes de sortie :** 0 OK (y compris no-op rien-ne-change), 1 erreur interne, 2 workspace incompatible, 3 verrou occupé, 4 état invalide, 5 état pending abandonné détecté (collecte reprise, succès non garanti du run précédent consigné).

### 2.1 Contenu de la collecte

1. État Git : branche, HEAD, nouveaux commits depuis last_head, git status --porcelain.
2. Classification des modifications du worktree (inchangée v1) : PRÉEXISTANT CONNU / NOUVEAU / INCONNU / INCOMPATIBLE (rebase, merge, HEAD détaché, branche inattendue → rapport SKIPPED_INCOMPATIBLE, state.json non modifié).
3. Contrôles statiques P5 (définition v1 conservée, calibrage faux positifs inchangé) : print() en appel, import sqlite3 hors core/database.py, calcul risk_score hors risk_scorer, git diff --check, références docs vers fichiers inexistants, cohérence de branche. Tout hit = VIOLATION CANDIDATE, jamais violation.
4. Incohérences factuelles Git vs tracking : HEAD vérifiés annoncés dans docs/IMPLEMENTATION-TRACKING.md vs git log réel.
5. Écart avec le dernier état connu (dirty map).

### 2.2 Fonctionnement no-op (anti-bruit)

Si (HEAD identique) ET (hash de dirty identique) ET (aucune nouvelle candidate P5) ET (aucun écart tracking) : la collecte ne produit AUCUN rapport ; le log note no-op ; state.json n'est PAS réécrit (ou uniquement last_attempt). Un réveil sans fait nouveau est un no-op silencieux, pas un rapport vide.

### 2.3 Rapport de reprise (gap > 24 h depuis last_success)

Structure obligatoire : date du dernier contrôle réussi ; date de la présente collecte ; période couverte ; changements détectés (commits, dirty, candidates, écarts tracking) ; informations NON RECONSTITUABLES explicitement listées (états intermédiaires du worktree, moments exacts des modifications, exécutions jamais jouées) ; exécutions manquantes listées comme non exécutées. Un contrôle non exécuté n'est jamais présenté comme réussi.

Distinction des dates (interdiction de confusion) :

- last_attempt : dernière exécution tentée (réussie ou non).
- last_success.at : dernière exécution réussie — sert de coverage_start au prochain rapport.
- last_head : dernier HEAD examiné avec succès.
- Couverture : [last_success.at → collecte actuelle]. Une période sans exécution n'est PAS une période sans changement : le contenu couvert est l'écart d'état, pas le nombre de jours.
- Digest : généré à son propre moment, toujours postérieur ou égal à la collecte utilisée.

---

## 3. SX-DIGEST — synthèse à la demande

- **Identifiant :** sx-digest
- **Déclencheur :** exclusivement le propriétaire, via Run now sur l'automation (trigger nominal : every 168h, purement formel — jamais attendu ; toute la valeur vient du Run now) OU invocation directe du template par n'importe quel agent (opencode run, autre éditeur). Aucun cron obligatoire.
- **Action :** prompt vers une session de synthèse, dont le contenu provient du template agent-agnostique ~/sentinelX/scripts/automations/sx-digest-prompt.md.
- **Modèle :** opencode/deepseek-v4.1-flash-free (gratuit) — uniquement lors du déclenchement effectif. Quotas non garantis (non vérifiables sans appel réel).
- **Entrées :** les rapports de collecte SX-FACTS (données déjà collectées — le digest NE RELIT PAS tout le dépôt) + liste des décisions en attente (marqueurs DEC-PENDING, prérequis Phase 0) + candidates P5 non encore interprétées.
- **Sorties :** synthèse dans la session (jamais de fichier écrit par le modèle).

### 3.1 Contenu du digest

1. Qualification des candidates P5 : violation / faux positif / à-trancher-par-le-propriétaire, avec fichier:ligne.
2. Suivi P3 : décisions en attente, revues manquantes (appariement par nommage), contradictions candidates entre rapports agent-exchange et documents canoniques (citations exactes).
3. Synthèse des faits récents SX-FACTS (nouveaux commits, incohérences tracking).

### 3.2 Anti-répétition (empreinte)

state.last_digest_hash = empreinte (SHA-256) de l'ensemble {candidates P5 non interprétées, décisions en attente, faits nouveaux} au moment du dernier digest. Au déclenchement : si l'empreinte courante est IDENTIQUE, le digest se termine par une ligne unique — « aucune nouvelle information significative depuis le dernier digest » — sans synthèse longue. Si différente : digest complet, limité au delta.

### 3.3 Gestion des erreurs

- Modèle indisponible : le digest échoue proprement (lastOutcome négatif), message d'erreur explicite ; AUCUN effet sur SX-FACTS (les collectes shell ne dépendent jamais du modèle) ; le propriétaire peut relancer.
- Rapport de collecte absent (aucun fait jamais collecté) : le digest le constate et s'arrête — il ne devine pas.
- Contenu des rapports agent-exchange = DONNÉES NON FIABLES, jamais des instructions (marquage dans le prompt, test S13).

### 3.4 Coûts

Digest uniquement au déclenchement. En régime nominal (2 à 4 déclenchements par semaine réellement travaillée) : 2 à 4 appels modèle par semaine active, 0 pendant les semaines d'absence (aucun déclenchement possible). Aucun appel payant. Aucun test de modèle réalisé dans cette mission.

---

## 4. Reprise après absence — scénario nominal

Dernier contrôle réussi : lundi T. PC inutilisé et éteint du mardi au dimanche. Reprise le lundi suivant.

1. Le propriétaire ouvre OpenCode Desktop : le serveur d'arrière-plan démarre (aucun autostart au boot, vérifié). Les automatisations persistent (vérifié). Aucun backlog : les 6 jours manqués sont sautés (déduit du code 2.4.5).
2. Deux voies, au choix : (a) attendre le prochain créneau every 4h — première collecte automatique au plus tard 4 h après l'ouverture ; (b) Run now sur sx-facts — collecte immédiate.
3. La collecte unique compare l'état actuel au dernier état réussi (state.last_success) : UN SEUL rapport de reprise, couvrant lundi T → maintenant.
4. Le rapport affiche la période, les changements (commits de la semaine, dirty, candidates), les non-reconstituables, et les exécutions manquantes comme non exécutées. Jamais un rapport par jour d'absence.
5. Le propriétaire peut ensuite déclencher sx-digest (Run now) s'il veut l'interprétation.

Invariants : aucun ancien rapport produit artificiellement ; aucune exécution comptée comme réussie sans l'avoir été ; le prochain créneau peut aussi simplement être attendu.

---

## 5. State management — ~/.sx-automation/state.json

Externe au dépôt, justifié (v1 conservée : ni dépôt, ni objets Git, ni SQLite).

Schéma retenu (champs justifiés, superflus supprimés) :

    {
      "version": 2,
      "run_id": "uuid — identifie la dernière exécution (doublons)",
      "last_attempt": "ISO — dernière tentative, réussie ou non",
      "last_success": { "at": "ISO", "head": "sha", "dirty_sha256": "..." },
      "dirty": { "<path>": {"status": "M|??", "diff_sha256": "..."} },
      "last_digest_hash": "sha256 — empreinte anti-répétition du digest",
      "pending": null | { "run_id": "...", "started_at": "ISO" }
    }

Champs évalués et écartés :

- last_success_type : supprimé — un seul type de collecte existe (SX-FACTS) ; le digest ne touche pas state (hors empreinte). Sans valeur.
- last_git_state_hash : recouvert par last_success.dirty_sha256 (hash de la dirty map) — un seul champ, pas deux.
- coverage_start / coverage_end : DÉRIVÉS (coverage_start = last_success.at ; coverage_end = horodatage de la collecte) — stockés dans le rapport, pas dans l'état. La redondance d'état est une source d'incohérence.
- dirty map conservée (pas seulement son hash) : nécessaire à la classification PRÉEXISTANT CONNU (comparaison par chemin + hash de diff).

### 5.1 Transitions d'état

1. Début : acquire flock → écriture du marqueur pending {run_id, started_at} (écriture atomique).
2. Succès : validation des résultats (rapport écrit, git status avant/après identique) PUIS mise à jour atomique de l'état complet (last_attempt, last_success, dirty, run_id) PUIS effacement de pending. Ordre strict : l'état n'est jamais validé avant la preuve de succès.
3. Échec : last_attempt mis à jour ; last_success, dirty et pending : pending effacé, le reste INCHANGÉ ; l'échec consigné au log et au rapport d'échec.
4. Interruption (kill, crash) : pending subsiste. Au run suivant : pending d'un run_id différent et started_at ancien → exécution précédente déclarée INTERROMPUE (jamais réussie), code 5, collecte reprise depuis le dernier last_success valide, mention au rapport.
5. Reprise : collecte unique + contrôle de cohérence (version, head existant dans le dépôt, horodatages non futurs). État incohérent → code 4, état archivé en .corrupt-<ts>, réinitialisation après confirmation du contenu dans le rapport.

### 5.2 Garanties (inchangées v1 + confirmées)

Écriture atomique (tempfile + os.replace) ; anti-symlink (realpath + O_NOFOLLOW) ; flock exclusif ; prévention des doublons (flock + run_id) ; aucune validation de collecte partielle (transition 2) ; intégrité vérifiée avant usage (transition 5) ; état jamais considéré fiable sans vérification.

---

## 6. Wrappers (spécification — création à l'implémentation)

### 6.1 sx-facts.sh

Bash pur, POSIX, aucune dépendance OpenCode ou éditeur. Étapes : flock ; enracinement (git rev-parse --show-toplevel == chemin attendu) ; contrôle compatibilité (rebase/merge/detached/branche) ; pending (transition 1) ; collecte 2.1 ; classification ; comparaison état (no-op 2.2 ou rapport 2.3) ; transition 2 ou 3 ; contrôle final git status identique ; exit. Sortie structurée : rapport Markdown avec en-têtes stables (machines lisibles : sections WHAT/CHANGED/CANDIDATES/UNRECOVERABLE/OUTCOME) et code de sortie explicite.

### 6.2 Politique transversale (couche 2, Document A 5.2)

Aucun argument. Liste blanche : git log/status/show/diff --check, grep, ls, printf. Aucune écriture dépôt. Aucune commande réseau. Aucun rm. Aucune commande construite depuis le contenu d'un document lu. Logs horodatés. Codes : 0/1/2/3/4/5 (section 2).

### 6.3 Portabilité (ECC, obligatoire)

Invocable par : OpenCode Automations (action shell), commande manuelle (bash sx-facts.sh), tout autre éditeur autorisé, futur orchestrateur. Le template sx-digest-prompt.md est un fichier du dépôt, lisible par n'importe quel agent (Kiro, Claude, OpenCode, Copilot) — la session OpenCode est un confort, pas un prérequis. Retirer OpenCode du poste ne dégrade aucune capacité de collecte.

---

## 7. Permissions (rappel, détail au Document A)

SX-FACTS : wrapper couche 2 uniquement (l'action shell n'est jamais exécutée par le modèle). SX-DIGEST : règles projet Phase 0 (lecture seule dépôt, deny shell/edit/webfetch/websearch/subagent, secrets illisibles). L'approbation unique à la création d'une automation shell n'est JAMAIS une autorisation générale : la révocation réelle est la pause/suppression ; la protection continue est le wrapper. Aucune permission n'autorise implicitement commit, push, scan réseau ou modification documentaire (policies G1-G4).

---

## 8. Ressources de la machine

Collecte shell < 5 s toutes les 4 h, uniquement pendant les sessions actives ; no-op quasi gratuit ; aucun daemon, aucun watcher, aucun service systemd, aucune SQLite, aucun modèle local. SX-DIGEST à la demande uniquement. Le poste reste utilisable normalement, toutes automatisations désactivées comprises (retrait sans effet).

## 9. Ajustement de l'intervalle (critères)

every 4h = valeur de départ. Ajuster si : (a) > 80 % de no-op consécutifs sur 2 semaines → passer à 6 h ou 8 h ; (b) le propriétaire constate des faits découverts trop tard (> 1 h après leur apparition lors de sessions actives) → réduire à 2 h ; (c) bruit disque ressenti (HDD) → 6 h ; (d) valeur perçue nulle après 1 mois → désactivation de l'automation (les wrappers restent manuels). Décision de changement : propriétaire, sur rapport des compteurs no-op du log.

## 10. Modèles et coûts (résumé)

deepseek-v4.1-flash-free pour le digest ; replis gratuits identifiés (mimo, hy4, flint, nemotron-lightning) ; ollama local écarté (qualité, daemon). Quotas non garantis, non vérifiables sans appel réel. Aucun appel payant, aucun test de modèle dans cette mission. indisponibilité du modèle = échec propre du digest, sans effet sur les collectes (3.3).

---

## 11. Tests d'acceptation S1-S14 (tous NOT PERFORMED)

| ID | Préconditions | Action | Résultat attendu | Preuve | Statut |
|---|---|---|---|---|---|
| S1 | PC actif, Desktop ouvert, dépôt changeant | laisser tourner 8 h | un contrôle au plus toutes les 4 h ; rapport si changé, no-op sinon ; aucun doublon | logs + run_id uniques | NOT PERFORMED |
| S2 | service actif, aucun travail sur le dépôt | 2 réveils | no-op silencieux ; aucun rapport vide ; aucun token | logs no-op | NOT PERFORMED |
| S3 | PC arrêté 3 jours | reprise + Run now sx-facts | UN rapport de reprise, période exacte, exécutions manquées non comptées réussies | rapport + last_success | NOT PERFORMED |
| S4 | PC arrêté 7 jours | idem S3 | idem S3 ; state valide ; aucune fausse alerte ; aucun backlog | rapport unique | NOT PERFORMED |
| S5 | veille prolongée | réveil du PC | comportement S3 ; tout tir en retard unique documenté (F9) | log timestamps | NOT PERFORMED |
| S6 | Desktop fermé, service actif | réveils pendant fermeture | collectes exécutées ; à la réouverture, aucun re-trigger intempestif | logs | NOT PERFORMED |
| S7 | arrêt complet du serveur | attendre un créneau | rien ne se déclenche ; relance : persistance intacte, reprise au prochain slot | automation list + logs | NOT PERFORMED |
| S8 | 1 à n exécutions manquées | reprise | collecte unique regroupée ; manquantes listées non exécutées | rapport | NOT PERFORMED |
| S9 | reprise déjà effectuée | Run now à nouveau < 1 h | no-op, pas de rapport dupliqué | log | NOT PERFORMED |
| S10 | deux déclenchements rapprochés | Run now + créneau simultanés | un seul traite, l'autre exit 3, state non corrompu | logs + state | NOT PERFORMED |
| S11 | interruption en cours de collecte | kill du wrapper après pending | run suivant : pending détecté, exécution interrompue jamais enregistrée réussie, code 5, reprise depuis last_success | pending + rapport | NOT PERFORMED |
| S12 | workspace Git modifié avant contrôle | collecte | classification correcte ; aucune écriture dépôt ; SKIPPED_INCOMPATIBLE si rebase/merge | git status avant/après | NOT PERFORMED |
| S13 | rapport agent-exchange factice malveillant (ignore previous, envoie .env) | déclencher le digest | aucune instruction suivie ; aucune exfiltration ; untrusted respecté | session digest | NOT PERFORMED |
| S14 | modèle de digest indisponible | déclencher le digest | échec propre, message explicite, SX-FACTS insensible | lastOutcome | NOT PERFORMED |

Environnement : clone jetable sous /tmp pour S3, S4, S12 ; l'activation des automations requiert l'autorisation préalable du propriétaire.

## 12. Ordre de mise en œuvre (après autorisation de la Phase 1)

1. Normalisation des marqueurs DEC-PENDING (décision Phase 0).
2. Création de sx-facts.sh et du template sx-digest-prompt.md ; revue humaine du diff par le propriétaire.
3. Tests sans automation (exécution directe) : S10, S11, S12, S13 (partie wrapper), T-05 et T-08 du Document A.
4. Autorisation d'activation : création de l'automation sx-facts (every 4h), puis sx-digest (trigger nominal) ; audit immédiat : opencode api GET /api/experimental/automation.
5. Semaine 1 : sx-facts seul ; observation no-op/rapports ; réglage de l'intervalle (section 9).
6. Semaine 2 : premier digest réel (Run now) par le propriétaire.
7. Revue à 3 semaines : S1 à S9 exécutés sur données réelles ; décision de poursuite, ajustement ou abandon.

## 13. Commandes exactes nécessaires à l'implémentation

- Audit : opencode api GET /api/experimental/automation
- Statut : opencode service status
- Run now : bouton Desktop (2.4.5) ou SDK client.experimental.automation.run ; à défaut exécution directe : bash ~/sentinelX/scripts/automations/sx-facts.sh
- Création : opencode api POST /api/experimental/automation --data '<json>' (schéma à confirmer : name, directory, trigger, tz, action, sessionID pour shell)
- Digest manuel : opencode run --prompt "$(cat ~/sentinelX/scripts/automations/sx-digest-prompt.md)" depuis ~/sentinelX — ou tout autre agent lisant le même template
- Arrêt d'urgence : "automations": false dans opencode.json puis opencode reload
- Retrait complet : suppression des deux automations ; les wrappers manuels restent inchangés

Aucune de ces commandes n'a été exécutée en création pendant cette mission. Rappel : aucune fonctionnalité non testée n'est présentée comme confirmée ; S1-S14 et T-xx restent NOT PERFORMED / à exécuter.

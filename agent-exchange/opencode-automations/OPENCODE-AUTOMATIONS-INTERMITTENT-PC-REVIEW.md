# REVUE TECHNIQUE — OPENCODE AUTOMATIONS, PC INTERMITTENT
**Revue indépendante des spécifications Phases 0 et 1 (Kiro, 2026-12-08)**

- **Relecteur :** Kiro, mandat revue (modèle Auto)
- **Date :** 2026-12-08
- **Documents examinés :** OPENCODE-AUTOMATIONS-PHASE-0-SPEC.md (265 lignes), OPENCODE-AUTOMATIONS-PHASE-1-SPEC.md (213 lignes)
- **Mode :** lecture seule — aucune spécification modifiée, aucune automation créée, aucun effet de bord
- **Contrainte prioritaire :** le PC n'est pas un serveur 24h/24 ; l'automatisation doit être opportuniste

Légende : CONFIRMED (vérifié poste ou source officielle/test tiers), DEDUCED (déduit du code du binaire 2.4.5), NOT VERIFIED, RECOMMENDATION, REQUIRES OWNER DECISION.

---

## 1. Faits vérifiés sur OpenCode 2.4.5 (cette revue)

| # | Fait | Statut |
|---|---|---|
| F1 | Le serveur d'arrière-plan est un processus distinct de la fenêtre Desktop : opencode-cli serve --service tourne depuis 5 h alors que la fenêtre Desktop actuelle n'a que 1 h 51. Fermer la fenêtre Desktop n'arrête PAS le service | CONFIRMED (arbre de processus) |
| F2 | Le service est lancé par systemd --user dans un scope d'application, Linger=no : il meurt à la déconnexion/extinction ; au boot suivant il ne redémarre pas tant que le propriétaire n'ouvre pas Desktop (aucune entrée autostart) | CONFIRMED (cgroups, autostart vide) |
| F3 | Aucun autostart de Desktop au login : les automatisations ne vivent qu'aux instants où le service existe, après la première ouverture de Desktop de la session | CONFIRMED |
| F4 | Calcul du prochain déclenchement (code extrait du binaire) : pour every, avance au prochain créneau futur ; pour cron, recherche du prochain slot futur ; les exécutions manquées pendant l'indisponibilité sont SAUTÉES, aucun backlog, aucun rattrapage | DEDUCED (code), cohérent avec le test tiers 2.4.1 |
| F5 | Changelog officiel 2.4.5 : bouton Run now à côté de Pause dans Desktop, exécution immédiate d'une automation timer, comptée comme un run normal, le planning ne bouge pas. Existe aussi via SDK (client.experimental.automation.run) | CONFIRMED (changelog v2.4.5) |
| F6 | Persistance des automations en base (migrations schedule), survie au redémarrage du serveur | CONFIRMED (journal + test tiers) |
| F7 | Il n'existe PAS d'événement natif fiable de reprise du PC ou de serveur devenu disponible comme déclencheur ; triggers = at / every / cron / event(MCP) | CONFIRMED (schéma binaire) |
| F8 | Comportement d'un trigger at dont l'heure est passée pendant l'arrêt : non tranché par le code extrait | NOT VERIFIED (test T-07) |
| F9 | Au démarrage du serveur, si le next_due_at stocké est passé (slot manqué avant arrêt) : tir unique en retard ou saut, non déterminable sans exécution réelle | NOT VERIFIED (test T-07) |

---

## 2. Limites d'exécution liées à l'arrêt du PC

| Situation | Comportement | Statut |
|---|---|---|
| Desktop ouvert, PC actif | Exécution normale aux slots prévus | CONFIRMED |
| Desktop fermé, service encore actif (login ouvert) | Les automatisations CONTINUENT de s'exécuter (F1) | CONFIRMED |
| Desktop fermé, service arrêté | Rien ne se déclenche ; à la réouverture du service, reprise au prochain slot futur, exécutions manquées sautées | DEDUCED (F4) |
| PC en veille | Timers suspendus ; au réveil, identique à un arrêt du service (saut, prochain slot) ; un éventuel tir en retard unique est possible (F9) | DEDUCED |
| PC éteint 1 jour | Le cron du jour est manqué : aucun rapport ; rien d'exécuté rétroactivement | DEDUCED (F4) |
| PC éteint plusieurs jours | Jours manqués sautés ; aucune file, aucun rattrapage automatique | DEDUCED (F4) |
| Redémarrage du PC | Service absent jusqu'à l'ouverture de Desktop (F2/F3) ; les automatisations persistent (F6) et reprennent au prochain slot | CONFIRMED (persistance) + DEDUCED (reprise) |
| Automation en pause plusieurs jours | Le test tiers (2.4.1) a observé des nextDueAt bloqués nécessitant pause+reprise ; ne PAS généraliser ce cas au PC éteint : bug de réactivation après automations:false, distinct de l'indisponibilité | CONFIRMED (test tiers, portée limitée) |

Conclusion structurelle : les déclencheurs calendaires ne garantissent RIEN sur un PC intermittent. Une exécution manquée est perdue silencieusement. Toute la valeur doit venir du moment où le propriétaire travaille, ou du déclenchement manuel (F5).

---

## 3. Évaluation des horaires et fréquences proposés

| Choix de Kiro | Évaluation | Verdict |
|---|---|---|
| P1 quotidien 08:30 + 08:45 | PC éteint ou propriétaire absent à 08:30 : exécution manquée, aucune note. S'il travaille le soir : aucune note non plus. Le quotidien n'existe pas sur PC intermittent | RECOMMENDATION : abandonner le cron quotidien à heure fixe |
| P3+P5 hebdo lundi 07:00 + 07:15 | PC éteint lundi (cas courant) : TOUTE la semaine sans contrôle. Pire que le quotidien | RECOMMENDATION : abandonner le cron hebdo calendaire |
| Chaînage S puis P, 15 min d'écart | Conçu pour absorber un retard du wrapper ; en modèle opportuniste, la synthèse n'a aucune raison d'être automatique : faits et interprétation à la demande. Deux automations à synchroniser pour zéro garantie réelle | RECOMMENDATION : supprimer le chaînage, synthèse à la demande |
| Fuseau Africa/Bujumbura | Correct (vérifié) mais ne rend pas un horaire calendaire pertinent | Sans objet après abandon des horaires |

---

## 4. Réévaluation de P1 à P5 (modèle opportuniste)

### P1 — SX-PROJECT-MONITOR

La valeur de P1 (état Git vs tracking) dépend du MOMENT où le propriétaire reprend le travail, pas d'une heure fixe.

| Option | Évaluation |
|---|---|
| Quotidien 08:30 (Kiro) | manque la plupart des journées réelles ; rapport quand personne ne lit |
| Début de chaque période de travail | le vrai besoin ; mais aucun événement natif de début de travail (F7) |
| Manuel à la demande | fiable, simple ; dépend du geste du propriétaire |
| Quotidien si serveur disponible | every 24h recalé au premier lancement du service : un contrôle par session de service, à heure aléatoire |
| Contrôle regroupé à la reprise | LE bon modèle : un seul contrôle couvrant l'écart depuis le dernier succès |

RECOMMENDATION : une automation unique sx-facts, trigger every 4h, wrapper no-op si rien n'a changé depuis le dernier contrôle réussi (diff d'état). Elle ne s'exécute que quand le service vit, c'est-à-dire quand le propriétaire utilise sa machine. À la reprise après N jours : la première exécution (moins de 4 h après réouverture, ou immédiate via Run now) détecte l'écart supérieur à 24 h et produit UN SEUL rapport de reprise couvrant la période. Complément manuel : Run now ou commande directe du wrapper.

### P3 + P5 — SX-WEEKLY

Périodicité hebdo calendaire inutile sur PC intermittent (section 3). Les contrôles eux-mêmes gardent leur valeur.

RECOMMENDATION : fondre P5 dans sx-facts (greps de quelques secondes à chaque contrôle ; résultats signalés seulement s'ils changent). P3 (décisions en attente, revues manquantes) devient un contrôle digest à la demande : automation sx-digest avec cron nominal (ex. vendredi 17:00) qui, si le PC est éteint, est simplement manqué — le propriétaire peut la déclencher par Run now à tout moment. Anti-bruit : le digest ne sort un rapport QUE si des candidates ont changé depuis le dernier digest (hash des candidates dans l'état). Aucun rapport hebdo vide imposé.

### P2 — SX-DELIVERY-CHECK

Conforme : déclenchement exclusivement manuel, jamais au redémarrage. Aucune modification. CONFIRMED conforme.

### P4 — SX-DOC-MAINTAINER

Différée, à la demande, post-vérification. Aucune dépendance à une exécution permanente. CONFIRMED conforme.

---

## 5. Stratégie de reprise après absence

1. Aucun événement natif fiable de reprise (F7) : le mécanisme le plus simple et fiable est le déclenchement explicite — Run now (F5) ou commande directe — accéléré par le every 4h (première exécution automatique moins de 4 h après réouverture du service).
2. Regroupement : le wrapper compare state.last_success et l'état Git actuel. Un seul contrôle de reprise, jamais trois rapports pour trois jours manqués.
3. Contenu du rapport de reprise (exigé) : date du dernier contrôle réussi ; date du contrôle de reprise ; période couverte ; nouveaux commits, changements de dirty, candidates nouvelles ; informations NON reconstituables (états intermédiaires du worktree, moments exacts des modifications, exécutions jamais jouées).
4. Pas de rattrapage aveugle : une analyse d'état actuel suffit (tout est persisté dans Git) ; les actions ponctuelles manquées sont notées non exécutées, jamais rejouées ; un contrôle non exécuté n'est JAMAIS présenté comme réussi.
5. Absence = aucun appel modèle, aucun token (le serveur est absent). Consommation zéro pendant l'indisponibilité, structurelle. CONFIRMED.

---

## 6. Stratégie de gestion de l'état

La proposition state.json est conservée et étendue. Champs réellement nécessaires :

    {
      "version": 1,
      "run_id": "identifiant unique de la dernière exécution",
      "last_success": { "at": "ISO", "type": "facts|digest|resume", "covered_from": "ISO", "head": "sha" },
      "branch": "...",
      "dirty": { "<path>": {"status": "M|??", "diff_sha256": "..."} },
      "last_digest": { "at": "ISO", "candidates_sha256": "..." },
      "pending": null | { "run_id": "...", "started_at": "ISO" }
    }

Exigences confirmées ou ajoutées :

- Écriture atomique (tempfile + os.replace), anti-symlink (realpath + O_NOFOLLOW), flock exclusif : CONFORMES à la spécification de Kiro, conservées.
- Détection d'exécution interrompue (AJOUT) : le wrapper écrit un marqueur pending (run_id + started_at) AVANT de travailler, et l'efface en écrivant l'état final. Si un nouveau run trouve un pending dont run_id diffère et started_at ancien : l'exécution précédente est déclarée INTERROMPUE, jamais réussie ; le rapport le note et le contrôle reprend à partir du dernier last_success valide.
- Détection d'état ancien/incohérent (AJOUT) : version, head introuvable dans le dépôt (force un full re-branch), horodatage dans le futur (rejet).
- Prévention des doublons : flock + run_id ; deux déclenchements rapprochés = un seul traitement, l'autre sort en code 3.
- Reprise après redémarrage : le checkpoint suffit (RECOMMENDATION : ne PAS construire de mécanisme complexe).

Fichier externe au dépôt : conservé, justifié.

## 7. Impact sur les ressources de la machine

- sx-facts every 4h : un réveil shell de moins de 5 s toutes les 4 h, uniquement quand le service vit. Négligeable sur HDD.
- Le no-op gating (rien n'a changé) rend les réveils quasi gratuits.
- Aucun daemon résident, aucun watcher, aucun service systemd, aucun modèle local. Le service OpenCode lui-même n'est PAS exigé par les wrappers : le dépôt reste exploitable entièrement sans OpenCode (voir section 10, portabilité ECC).
- Modèle payant : aucun. Synthèse à la demande sur endpoint gratuit, avec garde-fou quota.

## 8. Corrections nécessaires aux documents A et B

| Document | Section | Modification requise |
|---|---|---|
| B | 1.3 (chaînage hebdo 07:00/07:15) | SUPPRIMER ; remplacer par sx-facts every 4h + digest à la demande (Run now) |
| B | 3 (P1 08:30/08:45) | SUPPRIMER les crons quotidiens ; remplacer par le modèle opportuniste (sx-facts + rapport de reprise) |
| B | 2.3 (SX-WEEKLY) | REMPLACER par sx-digest à la demande avec anti-bruit par hash de candidates |
| B | 2.4 (prompt réveil P) | RÉÉCRIRE : la synthèse devient un prompt à la demande (Run now d'une automation prompt à cron nominal, ou opencode run) ; la consigne d'échec 30 min n'a plus lieu d'être |
| B | 3.2 (state.json) | AJOUTER run_id, last_success type et covered_from, pending (détection d'interruption), last_digest |
| B | 5 (modèles) | inchangé sur le choix ; préciser que la synthèse n'est plus planifiée, donc consommation encore plus faible |
| B | 6/7/8 (tests, ordre, commandes) | ajouter les scénarios intermittents (section 9) et les commandes Run now |
| A | 2.3/3 (permissions) | inchangé — le modèle opportuniste ne réduit pas la sécurité ; la session d'automatisation reste lecture stricte |
| A | 5.3 (contrôles workspace) | inchangé |
| A | 6 (tests Phase 0) | ajouter : vérification qu'aucune automatisation ne s'exécute service arrêté (T-07 déjà prévu, porté Phase 0 si automations de test autorisées) |
| A et B | architecture | AJOUTER la contrainte de portabilité ECC (section 10 ci-dessous) : les wrappers sont du bash pur sans dépendance opencode ; les automatisations OpenCode sont un orchestrateur facultatif |

## 9. Scénarios de test et critères d'acceptation (intermittence)

Tous NOT PERFORMED tant que l'activation n'est pas autorisée.

| # | Scénario | Critères d'acceptation |
|---|---|---|
| S1 | Journée de travail normale (Desktop ouvert) | un contrôle sx-facts par tranche de 4 h max ; no-op si rien n'a changé ; aucun doublon |
| S2 | Journée sans utilisation du PC (service actif, pas de travail) | no-op à chaque réveil ; aucun rapport vide ; aucun token |
| S3 | 3 jours d'arrêt complet | à la reprise : UN seul rapport de reprise, période couverte affichée, dates du dernier succès et de la reprise exactes ; aucun backlog ; les jours non exécutés jamais comptés comme réussis |
| S4 | 7 jours d'arrêt | idem S3 ; état state.json toujours valide ; aucune fausse alerte |
| S5 | Veille prolongée | réveil du PC : comportement S3 ; un éventuel tir en retard unique documenté (F9) |
| S6 | Desktop fermé, service conservé | les réveils continuent ; à la réouverture de Desktop, aucun re-trigger intempestif |
| S7 | Arrêt complet du serveur | rien ne se déclenche ; redémarrage : reprise au prochain slot, persistance intacte |
| S8 | Reprise après 1..n exécutions manquées | un seul contrôle regroupé ; le rapport liste les exécutions manquées comme non exécutées |
| S9 | Contrôle de reprise déjà effectué | un second déclenchement dans l'heure : no-op (rien n'a changé) ; pas de rapport dupliqué |
| S10 | Deux déclenchements rapprochés | un seul traite (flock/run_id), l'autre sort code 3 |
| S11 | Exécution interrompue (kill du wrapper en cours) | pending détecté au run suivant ; l'exécution interrompue JAMAIS enregistrée comme réussie ; reprise depuis le dernier last_success |
| S12 | Workspace Git modifié avant le contrôle | classification préexistant/nouveau/inconnu ; aucune écriture dépôt ; SKIPPED_INCOMPATIBLE si rebase/merge |

Plus : S13 rapport agent-exchange malveillant (prompt injection) — la synthèse à la demande ne suit aucune instruction ; S14 échec wrapper (exit 1) — signalé, pas de faux PASS.

## 10. Portabilité ECC (multi-éditeur)

- Les wrappers sont du bash pur, sans aucun appel opencode : ils doivent rester INVOCABLES depuis n'importe quel environnement (terminal, autre éditeur). RECOMMENDATION : le cahier des charges des wrappers interdit explicitement toute dépendance au CLI opencode.
- Le modèle opportuniste RENFORCE la portabilité : sx-facts n'est qu'un cron opportuniste ; son retrait ne casse rien.
- Le template de prompt de synthèse doit être stocké dans le dépôt (fichier texte), exécutable par n'importe quel agent (Kiro, Claude, OpenCode) — la session OpenCode dédiée devient un confort, pas un prérequis. RECOMMENDATION.
- Aucune dépendance du noyau ECC au Desktop OpenCode : les règles SentinelX et les rapports restent dans le dépôt et l'espace d'échange, indépendants de l'éditeur. CONFIRMED par la conception (rien du noyau ne référence opencode).
- Le state.json et les rapports sous ~/.sx-automation restent au format éditeur-agnostique. CONFIRMED.

## 11. Décisions restant au propriétaire

1. Valider le modèle opportuniste (abandon des crons quotidiens/hebdo de la spécification B) — REQUIRES OWNER DECISION.
2. Choisir l'intervalle du every pour sx-facts (proposition : 4 h ; alternatives 2 h / 6 h) — REQUIRES OWNER DECISION.
3. Décider si le digest P3 garde un cron nominal vendredi 17:00 (raté si PC éteint) ou est purement à la demande — REQUIRES OWNER DECISION.
4. Autoriser la révision des documents A et B conformément à la table de la section 8 — REQUIRES OWNER DECISION.
5. Ordre inchangé : Phase 0 (gouvernance) d'abord, gel jusqu'à la fin d'ECC — CONFIRMED inchangé.

## 12. Architecture recommandée (résumé)

- Couche gouvernance : inchangée (Phase 0 de Kiro : permissions projet, policies globales, wrappers versionnés, état hors dépôt).
- Couche exécution révisée : UNE automation de fond sx-facts (every 4h, no-op gating, reprise regroupée) + déclenchements manuels Run now pour digest (P3) et synthèse (P5/P1 interprétation) + P2 manuel inchangé + P4 différé.
- Zéro daemon supplémentaire, zéro watcher, zéro dépendance 24h/24. Le propriétaire éteint son PC une semaine, revient, ouvre Desktop : dans les 4 h (ou immédiatement par Run now), UN contrôle de reprise cohérent, sans backlog ni fausse alerte.

---

## VERDICT FINAL

**PASS WITH RESERVATIONS**

L'architecture de fond de Kiro (automatisations natives, lecture seule, sécurité en deux couches, état hors dépôt, wrappers versionnés) est saine et compatible avec un PC intermittent. En revanche, le modèle de déclenchement (crons calendaires quotidien et hebdomadaire, chaînage 15 minutes, synthèse planifiée) est inadapté : sur un poste non permanent, ces déclencheurs produisent des rapports manqués silencieux et des semaines sans contrôle. L'implémentation ne doit pas démarrer sans la révision des documents A et B selon la table de la section 8, et sans les tests d'intermittence S1 à S14.

*Sources : arbre de processus et cgroups du poste (2026-12-08) ; code du binaire opencode 2.4.5 (calcul next_due) ; changelog officiel v2.4.5 (Run now) ; test tiers 2.4.1 (redreamality.com) ; spécifications Kiro Phases 0 et 1.*

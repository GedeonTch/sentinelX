# AGENTS.md — SentinelX

Tout agent (humain ou automatique) travaillant sur ce dépôt doit commencer par lire, dans cet ordre :

1. `docs/project-reference/README.md` — point d'entrée documentaire centralisé
2. `docs/MASTER-REFERENCE.md` — décisions et ordre approuvés (référence canonique)
3. `docs/IMPLEMENTATION-TRACKING.md` — état réel des livraisons et statuts
4. `sxag/AGENT-ROUTING.md` — politique de routage des missions et agents (Skills, spécialistes, checkpoints)

La consultation de `sxag/AGENT-ROUTING.md` est obligatoire avant de sélectionner un Skill, de solliciter un spécialiste ou d'écrire un checkpoint. Cette politique est non normative : elle organise le routage mais ne remplace jamais les sources canoniques ci-dessus ni les décisions du propriétaire.

Ensuite seulement : consulter le ticket et les documents techniques concernés, vérifier le statut Git réel, et respecter les décisions et autorisations du propriétaire.

Les documents historiques (`docs/project-reference/historical-references/`) et les propositions n'ont aucune autorité actuelle. Ne jamais choisir un ticket à partir d'un ancien rapport ou d'une mémoire de conversation.

Le protocole d'exécution (rôles, étapes, revue, format de rapport, contrôle d'impact
documentaire) est `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md`. Il organise
le travail ; il ne fait pas autorité sur le produit, qui reste `docs/MASTER-REFERENCE.md`.

## Checkpoints de travail (obligatoire)

Tout agent ecrit un checkpoint dans Shared Memory pendant son travail, et pas
seulement a la fin.

Quand ecrire :

1. au demarrage de la tache ;
2. apres chaque etape significative ;
3. avant toute operation risquee (rebase, reecriture, suppression, migration) ;
4. avant une interruption ou une passation a un autre agent ;
5. a la fin de la tache.

Comment :

- ecrire : `write_checkpoint(...)` dans `sxag/memory/checkpoint.py` ;
- retrouver le dernier checkpoint : `latest_checkpoint(task, project_id=...)` ;
- reprendre une tache : lire le dernier checkpoint avec `latest_checkpoint`
  puis `resume_brief(...)` avant de poursuivre ;
- ceder une tache : `write_handover(...)`, avec un destinataire different de
  l'emetteur et une prochaine action explicite.

Un checkpoint ne sauvegarde **pas** le code. Pour un changement important,
faire un commit de travail sur la branche de travail (et le pousser si
l'autorisation existe), puis declarer `preservation="committed"` ou
`"committed-and-pushed"`. Sinon declarer `preservation="local-only"` et le
signalement dans `local_changes`. Ne jamais presenter un travail non preserve
comme recuperable.

Documentation complete et API : `sxag/memory/README.md`.

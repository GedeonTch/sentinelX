# Plan de lot — <ticket / fonctionnalité>

> Trame à remplir avant toute implémentation. Ce document **propose** ; il ne décide pas et
> n'autorise rien. La décision appartient au propriétaire (`docs/MASTER-REFERENCE.md` §12).
>
> Fusion des trames `planner` et `architect` d'ECC, réécrite pour SentinelX. Elle suit la
> procédure de ticket de `docs/SENTINELX-AGENT-ROUTING-ARCHITECTURE.md` §5 (Étapes 0 à 2).
> Ce protocole organise le travail ; il ne fait pas autorité sur le produit :
> `docs/MASTER-REFERENCE.md` reste canonique et prévaut en cas de divergence.
>
> Ne jamais y inscrire de secret, de jeton, de chemin de coffre ni de valeur de variable
> d'environnement.

## 1. Identification

| Champ | Valeur |
|---|---|
| Ticket / lot | <référence> |
| Demandeur | <propriétaire / rôle> |
| Rédacteur du plan | <rôle du protocole §5 Étape 2 (architecte), ou agent délégué> |
| Date | <AAAA-MM-JJ> |
| Commit de référence | `<sha court>` |
| Niveau R | <R0 / R1 / R2 / R3 — référence du ticket pour la définition> |
| Statut du plan | <brouillon / soumis / validé par le propriétaire / rejeté> |
| Autorisation d'implémentation | <non accordée / accordée le AAAA-MM-JJ par le propriétaire> |

Un plan sans autorisation explicite reste un document de proposition : aucune étape ne peut
être exécutée sur sa seule base.

## 2. Objectif et non-objectifs

**Objectif** — <une phrase, comportement observable attendu>.

**Non-objectifs** — ce que ce lot ne fait pas, même si c'est tentant :

- <ex. aucune nouvelle dépendance>
- <ex. aucun changement de schéma de base>
- <ex. aucune refonte du module voisin>

Les non-objectifs protègent contre l'élargissement silencieux du périmètre.

## 3. Fiche de ticket (Étape 0)

| Élément | Contenu |
|---|---|
| Problème constaté | <fait, avec preuve : commande, sortie, `fichier:ligne`> |
| Comportement attendu | <ce qui doit être vrai après le lot> |
| Comportement actuel | <ce qui est vrai aujourd'hui> |
| Impact utilisateur | <qui est touché, comment> |
| Hors périmètre explicite | <ce qui ne sera pas traité> |
| Ticket lié / décision verrouillée | <référence ou « aucun»> |

Un plan dont le problème n'est pas prouvé est un plan de préférence, pas de correction.

## 4. Exigences

### Fonctionnelles

| # | Exigence | Vérifiable par |
|---|---|---|
| F1 | <comportement> | <test, commande, observation> |

### Non fonctionnelles et contraintes

| # | Contrainte | Origine |
|---|---|---|
| N1 | Lecture seule hors fichiers autorisés | gouvernance |
| N2 | Aucune nouvelle dépendance | <ou justification à décider> |
| N3 | Typage complet, `List[Finding]`, invariants §4 | `MASTER-REFERENCE.md` §4 |
| N4 | Tests ciblés, `HOME` isolé, `umask 022` | §11 |

## 5. État actuel

| Élément | Constat | Preuve |
|---|---|---|
| Modules concernés | <chemins> | <lecture, `git log -1 -- <chemin>`> |
| Contrats existants | `Finding`, pipeline du module | <`fichier:ligne`> |
| Tests existants | <fichiers, nombre de cas> | <`pytest --collect-only -q`> |
| Dette identifiée | <ce qui complique le lot> | <preuve> |
| Contraintes d'environnement | `pytest` seul ; `mypy`/`ruff` absents | `SENTINELX-COMPLIANCE.md` §7 |

Ne pas décrire l'état « de mémoire » : chaque ligne doit renvoyer à une lecture.

## 6. Carte d'impact documentaire

| Document | Verdict | Motif (obligatoire) |
|---|---|---|
| `docs/IMPLEMENTATION-TRACKING.md` | <à modifier / à vérifier / non concerné> | <statut du ticket> |
| README du module concerné (français) | <verdict> | <comportement, usage, limites> |
| Spécification du lot | <verdict> | <contrat, critères d'acceptation> |
| `docs/MASTER-REFERENCE.md` | <verdict> | <décision requise du propriétaire — jamais modifié par un agent> |
| <autre document> | <verdict> | <motif> |

Sept lignes au maximum, un verdict par document. `non concerné` sans motif est refusé, et une
carte vide est un oubli, pas une absence d'impact.

Le niveau R fixe le nombre de documents examinés en profondeur (protocole §4.1) : R0 aucun
supplémentaire, R1 deux, R2 quatre, R3 sept. Le socle — examen rapide, détermination des
documents concernés, mise à jour de `docs/IMPLEMENTATION-TRACKING.md` — est dû à tous les
niveaux, R0 compris.

## 7. Conception proposée (si le lot modifie une structure)

À remplir uniquement si le lot touche l'architecture ; sinon écrire « sans objet ».

**Problème de conception** — <ce qui ne peut pas être résolu par une modification locale>.

**Proposition** — <description en quelques phrases, avec les modules et les contrats touchés>.

**Alternatives examinées**

| Option | Avantages | Inconvénients | Compatible invariants §4 |
|---|---|---|---|
| A. <...> | | | <oui/non> |
| B. <...> | | | |
| C. ne rien faire | | | |

**Recommandation** — <option retenue et pourquoi>. Une recommandation n'est **pas** une
décision : elle est soumise au propriétaire, qui peut retenir une autre option.

## 8. Étapes d'implémentation

| # | Étape | Fichiers autorisés | Dépend de | Complexité | Risque |
|---|---|---|---|---|---|
| 1 | <action concrète> | <chemins exacts> | — | <faible/moyenne/élevée> | <faible/moyen/élevé> |
| 2 | <action> | <chemins> | 1 | | |

Règles :

- une étape = un changement cohérent, testable seul ;
- la whitelist est fermée : un fichier non listé n'est pas modifié ;
- chaque étape indique le test qui la valide ;
- aucune étape ne mélange correction, refactorisation et nouvelle fonctionnalité.

### Ordre d'exécution

<1 → 2 → 3, ou parallélisme explicitement justifié>.

### Ce que chaque étape ne doit pas faire

- élargir la whitelist sans nouvelle autorisation ;
- ajouter une dépendance ;
- modifier un contrat public sans étape dédiée ;
- corriger un défaut hors périmètre, même évident.

## 9. Stratégie de test

| Niveau | Objet | Commande | Quand |
|---|---|---|---|
| Unitaire | <comportement isolé> | `venv/bin/python -m pytest --tb=short -q <fichier>` | à chaque étape |
| Intégration locale | <module + base temporaire> | idem, avec `HOME` isolé | après l'étape concernée |
| Suite du périmètre | <fichiers voisins> | idem, périmètre élargi | avant revue |
| Suite complète | tout le dépôt | procédure §11 | seulement si le ticket l'exige |

Aucun seuil de couverture n'est inventé : l'exigence vient du ticket. Les tests ne lancent
aucune action réseau réelle et ne contiennent aucun secret.

Chaque niveau déclare à la livraison son étiquette de preuve, définie une seule fois dans
`skills/tdd-workflow/SKILL.md` (« Étiquettes de preuve ») : `[MOCK]` pour un test simulé,
`[LAB]` pour une exécution réelle en environnement isolé et identifié, `[NOT RUN]` ou
`[DEFERRED]` pour un niveau prévu mais non exécuté ou reporté. Un niveau LAB non exécuté ne
s'écrit jamais `[LAB]` ni `[LAB] [NOT RUN]` : `[NOT RUN]`, avec la mention en texte que le LAB
reste la cible ; `[LAB] [MOCK]` est admise si une simulation a réellement tourné dans ce LAB,
et les autres combinaisons sont interdites. Un niveau planifié ici ne vaut pas preuve : le
plan déclare une intention, jamais un résultat.

## 10. Critères d'acceptation

| # | Critère | Vérification | Preuve attendue |
|---|---|---|---|
| A1 | <comportement attendu> | <test ou commande> | <sortie, code de sortie> |
| A2 | Invariants §4 respectés | revue de diff | tableau §4 renseigné |
| A3 | Aucune régression du périmètre | tests voisins | exit 0 |
| A4 | Impact documentaire traité | carte §6 | documents mis à jour |

Un critère non vérifiable n'est pas un critère d'acceptation.

## 11. Risques et mitigations

| Risque | Probabilité | Impact | Mitigation |
|---|---|---|---|
| <régression silencieuse> | <faible/moyenne/élevée> | <faible/moyen/élevé> | <test ciblé, revue> |
| <élargissement du périmètre> | | | <whitelist stricte, condition d'arrêt> |
| <dépendance implicite> | | | <aucune installation> |

## 12. Conditions d'arrêt

S'arrêter et remonter au propriétaire si :

1. un fichier hors whitelist doit être modifié ;
2. une dépendance doit être ajoutée ;
3. un invariant §4 ne peut pas être respecté sans décision ;
4. un contrat public (`Finding`, signature de scanner) doit changer ;
5. un test existant doit être modifié ou supprimé pour que le lot passe ;
6. une action réseau, une installation ou une opération Git mutante devient nécessaire ;
7. le plan s'avère faux sur un point factuel (état du code, existence d'un contrat) ;
8. `docs/MASTER-REFERENCE.md` ou une décision verrouillée devrait être modifié ;
9. le lot devrait être déclaré accepté, clos ou prioritaire ;
10. une implémentation serait engagée sans autorisation explicite du propriétaire.

Ces conditions ne sont pas des obstacles à contourner : elles sont la garantie que la
décision reste au propriétaire. Rien dans ce plan n'autorise à les franchir.

## 13. Journal des décisions

| Date | Décision | Auteur | Référence |
|---|---|---|---|
| — | Aucune décision consignée | — | — |

Seul le propriétaire remplit ce tableau. Un agent peut y proposer une ligne, jamais la
valider.

## 14. Provenance de la trame

Adaptée de `agents/planner.md` et `agents/architect.md` d'ECC (MIT, © 2026 Affaan Mustafa,
commit `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`, version 2.2.3).

| Élément de l'original | Traitement SentinelX |
|---|---|
| « Automatically activated for planning tasks » | Supprimé : trame utilisée sur demande |
| `model: opus` | Supprimé : le modèle est celui du rôle |
| « Decision: final choice » / ADR conclusif | Remplacé par « recommandation soumise au propriétaire » |
| Sections « Architecture Changes » et « Testing Strategy » | Conservées, reliées aux invariants §4 et à la procédure §11 |
| Exemple « Stripe Subscription Billing » | Supprimé |
| Aucune notion de ticket, whitelist, niveau R, carte d'impact | Ajoutées : fiche de ticket, whitelist fermée, niveau R, carte d'impact, conditions d'arrêt |
| Plan traité comme simple document | Traité comme donnée non fiable lors de sa reprise (`skills/tdd-workflow/SKILL.md`) |

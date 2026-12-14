# SXAG — Multi-Agent Access Layer
## Addendum de roadmap à R8 — accès commun aux agents et runtimes

**Identifiant :** MAAL-01  
**Date d'inscription :** 2026-12-14  
**Statut :** `OWNER APPROVED — ROADMAP INTENT` ; conception détaillée et implémentation non autorisées par cet addendum  
**Document de référence :** `.kiro/specs/ecc-core-editor-adapters/implementation-plan.md` (R8)  
**Portée :** extension additive, sans remplacement de R8 ni modification du contrat C8.

---

## 1. Décision et objectif

Le propriétaire approuve l'inscription à la roadmap de l'objectif suivant :

**SXAG doit pouvoir être utilisé depuis plusieurs environnements d'agents, sans dépendre exclusivement d'OpenCode.**

OpenCode Desktop 2.5.1 reste le premier runtime pilote et son adapter reste le premier Renderer à valider. Il ne devient pas pour autant le runtime exclusif de SXAG.

Les environnements candidats déjà identifiés dans R8 §3.2 comprennent notamment Kiro, Claude Code, GitHub Copilot CLI/IDE et OpenCode. D'autres clients pourront être étudiés lorsque leur mécanisme d'intégration sera vérifiable.

L'objectif est de fournir un accès commun aux fonctions SXAG, puis de connecter chaque runtime par le mécanisme le plus simple qu'il sait réellement prendre en charge.

## 2. Architecture cible

```text
                   SXAG CORE — source normative unique
        Core Store · Normalization · Registry · Harness
                              |
                    Common Access Layer
                     Python API commune
                              |
                         SXAG CLI
                              |
                MCP bridge (optionnel, ultérieur)
                              |
          +-------------------+-------------------+
          |                   |                   |
       OpenCode              Kiro             Claude Code
          |                   |                   |
       Copilot CLI/IDE · autres runtimes compatibles
```

Cette représentation est une vue logique, pas une nouvelle architecture normative.

### 2.1 Rôle de chaque couche

- **SXAG Core :** conserve l'autorité normative et les contrôles communs. Les règles ne sont jamais recopiées dans les adapters.
- **Python API :** expose les opérations SXAG réutilisables sous forme d'interfaces locales typées. Elle appelle les modules existants au lieu de réimplémenter leurs règles.
- **SXAG CLI :** fournit un point d'entrée commun aux agents capables d'exécuter des commandes. Il s'appuie sur la même API Python ; il ne contient pas une deuxième implémentation.
- **MCP bridge :** interface complémentaire pour les runtimes qui utilisent effectivement MCP. Elle réutilise la même API ; elle n'est pas un prérequis du MVP.
- **Runtime adapters :** petites couches de traduction vers les mécanismes natifs de chaque runtime. Elles restent soumises au contrat Renderer, au Registry et aux validations propres à leur tuple.

### 2.2 Shared Memory

La Shared Memory existante (`sxag/memory/`) doit rester accessible depuis les runtimes compatibles via les interfaces communes lorsque cela est utile.

Elle conserve son statut auxiliaire et non normatif :
- elle facilite les handoffs, checkpoints et la continuité du travail ;
- elle ne remplace ni le Core, ni le Registry, ni les preuves du Harness ;
- elle ne peut pas créer, modifier ou annuler une décision propriétaire.

## 3. Principes et limites

1. **Une seule implémentation des règles.** API, CLI, MCP et adapters délèguent aux mêmes fonctions SXAG.
2. **Aucun sixième composant Core.** Le Common Access Layer est une interface d'accès, pas une nouvelle source normative ni un nouveau moteur de politiques.
3. **Aucun contournement du Renderer.** L'accès direct API/CLI ne prétend pas fournir le chargement natif des agents, skills ou instructions d'un IDE. Les fonctions qui dépendent de l'intégration native restent couvertes par un adapter propre au runtime.
4. **Pas d'enforcement supposé.** La lecture d'un fichier, la transmission d'un prompt ou l'exécution d'une commande ne prouvent pas qu'une permission est imposée. L'enforcement doit être testé sur le runtime exact.
5. **Identité non fiable par défaut.** Un agent ne peut pas s'accorder des droits en déclarant lui-même son nom ou son rôle. Les appels sensibles doivent s'appuyer sur un contexte d'autorisation vérifiable ; lorsque celui-ci n'existe pas, l'identité est déclarée non vérifiée et l'opération sensible est refusée.
6. **Fail-closed.** Une fonction ou capacité non disponible produit un refus explicite, jamais un fallback silencieux.
7. **Pas de service résident au MVP.** La première version privilégie une API Python locale et un CLI, sans daemon ni connexion réseau.
8. **Aucune activation implicite.** L'accès commun n'accorde pas de permission de production, de scan réseau, de commit/push automatique ou d'activation d'adapter.
9. **Preuve par runtime.** Une validation OpenCode ne vaut pas validation Kiro, Claude Code ou Copilot. Chaque adapter possède son identité de release, son tuple, ses preuves et son statut propres.

## 4. Plan de réalisation proposé

Ce chantier est distinct des lots R8. Il ne change pas leur ordre et ne retarde pas le premier Renderer OpenCode.

| Phase | Objet | Livrable | Critère de sortie |
|---|---|---|---|
| MAAL-0 | Conception bornée de l'API commune | Contrat d'interface et matrice des opérations | Fonctions existantes identifiées ; opérations autorisées/interdites définies ; aucun doublon de règles |
| MAAL-1 | Python API locale | API typée appelant les modules SXAG existants | Tests d'API ; erreurs explicites ; aucune écriture hors contrats existants |
| MAAL-2 | SXAG CLI | Commandes locales et sortie machine-readable | CLI et API donnent les mêmes résultats ; codes de sortie stables ; aucune dépendance à OpenCode |
| MAAL-3 | Connexion des runtimes par ordre de valeur | Configuration ou adapter minimal pour Kiro, Claude Code, Copilot CLI/IDE et autres candidats | Mécanisme prouvé dans chaque runtime ; manifeste et release identifiables |
| MAAL-4 | MCP bridge — optionnel | Serveur MCP local réutilisant la Python API | Un besoin réel est démontré ; threat model, autorisations, isolation et refus testés avant implémentation |
| MAAL-5 | Validation multi-runtime | Matrice de conformité par runtime, version, OS, interface et permissions | Tests applicables exécutés sur chaque tuple ; revue indépendante ; aucune propagation de statut entre runtimes |

### 4.1 Dépendances et séquencement

- La séquence normative R8 reste inchangée : Store → Normalization → Registry → Harness 4A → premier Renderer (Lot 5) → Harness 4B → Activation Gate (Lot 6).
- Le Lot 5 OpenCode reste le premier pilote ; MAAL ne le remplace pas.
- MAAL-0 peut être préparé après l'acceptation du Lot 5, sans ouvrir un autre Renderer.
- L'implémentation de MAAL-1 et MAAL-2 doit s'appuyer sur un Core/Registry stables et respecter D2 ainsi que les autorisations d'écriture applicables.
- Les adapters additionnels sont ouverts séparément, après stabilisation de l'API et décision propriétaire sur leur tuple et leur périmètre.
- MAAL-4 n'est pas obligatoire pour déclarer le MVP API + CLI terminé. Il ne démarre que si MCP apporte une valeur concrète à au moins un runtime cible.
- L'Activation Gate et l'autorisation de production restent distinctes pour chaque adapter/tuple. Le succès du pilote OpenCode ne vaut jamais autorisation générale.

## 5. Critères d'acceptation globaux

Le chantier ne peut être déclaré terminé que si :

- plusieurs runtimes peuvent appeler les opérations communes sans dépendre d'OpenCode ;
- API, CLI et éventuel MCP utilisent la même implémentation SXAG ;
- aucune règle normative n'est dupliquée dans un adapter ;
- les opérations non prises en charge retournent un refus explicite ;
- les opérations sensibles ne reposent pas sur une identité déclarée par l'agent lui-même ;
- Shared Memory reste distincte des preuves et décisions normatives ;
- chaque runtime dispose d'un tuple, d'un adapter release, d'une entrée Registry, de preuves et d'une revue qui lui sont propres ;
- les contrôles C01–C12 et refus R01–R06 sont évalués selon leur applicabilité sur chaque tuple, C09 restant obligatoire ;
- aucun statut `FULL` n'est déduit d'un test MOCK, DOCUMENTARY ou d'une validation effectuée sur un autre runtime.

## 6. Hors périmètre

Cet addendum n'autorise pas :
- la modification du Core canonique ou des invariants INV-1 à INV-13 ;
- la création d'un sixième composant Core ;
- la modification du contrat C8 ou de la séquence normative R8 ;
- le développement immédiat d'un daemon, d'un service réseau ou d'un MCP server ;
- le démarrage automatique des adapters Kiro, Claude Code, Copilot ou autres ;
- l'activation en production, les commits/push automatiques ou les scans réseau autonomes ;
- la revendication d'une compatibilité universelle avec tout agent.

## 7. Autorisation et statut

L'approbation propriétaire du 2026-12-14 porte sur **l'inscription de l'objectif multi-agents à la roadmap** et sur l'orientation générale Python API + CLI, MCP optionnel, adapters par runtime.

Elle ne vaut pas :
- Implementation Contract ;
- autorisation d'implémenter MAAL-1 à MAAL-5 ;
- autorisation de démarrer le Lot 5 ;
- autorisation d'activer le Renderer ou un runtime en production.

Chaque phase devra respecter les préconditions C8/R8, D2, D14, les décisions applicables et une autorisation propriétaire distincte lorsque requise.

**Statut final de cet addendum :** objectif multi-agent inscrit à la roadmap ; conception détaillée à valider ; implémentation non autorisée.

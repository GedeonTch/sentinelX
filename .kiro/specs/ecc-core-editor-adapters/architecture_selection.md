# Architecture Selection: ecc-core-editor-adapters

## Recommended Architecture: Normalization Pipeline with Version & Compatibility Registry (Candidate 2)

### Rationale
Candidate 2 has the lowest cross-cutting requirements (27% vs 55% for the flat store) and cross-cutting invariants (25% vs 50%), the lowest flow density (0.35), the lowest god-object score (35% state in the Core store vs 75%), and zero synchronous cycles. It is the only candidate where the normative-propagation invariant (I7: a rule change must reach every affected adapter, stale adapters detected) is localized in a single component — the Registry — instead of being smeared across all adapters. The trade-off is two additional artifacts (normalization descriptor format, registry) compared to the minimal flat layout.

### Components
| Component | Owned State | Responsibility |
|-----------|-------------|----------------|
| Core Component Store | Canonical component content, canonical identifiers and release identity (15 ECC components, governance, SENTINELX-COMPLIANCE.md single source) | Source of truth, never edited per-environment; sole owner of normative content |
| Normalization Layer | None — stateless, non-persistent deterministic transformation; no canonical metadata ownership (an optional in-memory intermediate representation for the Renderer is derived, not stored) | Transforms the Core release deterministically for a Renderer; makes components independent of proprietary editor formats; fulfils the R3.2 normalization evaluation; never a second Component Store |
| Version & Compatibility Registry | Compatibility relations, states, propagation events and references to releases/evidence — no Core content, no canonical identifiers, no per-component versions/digests copied | Declarative persistence boundary for relations/references; gates adapter activation on version compatibility; does not own Core content |
| Adapter Renderers (one per distinct runtime) | Mappings (agents/skills/rules/templates/tools/permissions), rendered instruction formats, capability statuses | Use Normalization output to produce runtime-specific instructions; load, invoke, expose Core components in a runtime; refuse explicitly on UNSUPPORTED |
| Conformance Harness | Test definitions (12 checks, 6 refusal scenarios), execution results | Distinguish documentary vs demonstrated compatibility; write results to Registry |

*Harmonisation R2 (2026-12-08) : cette table est alignée sur la clarification de propriété de l'addendum R1 ci-dessous ; elle ne rouvre pas la sélection et conserve les cinq composants.*

### Information Flow
| From \ To | Store | Normalization | Registry | Renderers | Harness |
|-----------|-------|---------------|----------|-----------|---------|
| Store | — | → | | | |
| Normalization | ← | — | → | → | |
| Registry | | ← | — | → | ← |
| Renderers | | ← | ← | — | |
| Harness | | ← | → | → | — |

### Requirement Allocation
| Requirement | Component(s) |
|-------------|--------------|
| REQ-1 (doc-only mission) | External (governance gate) |
| REQ-2 (env inventory) | Renderers (runtime identification) + Registry (evidence) |
| REQ-3 (Core definition) | Store + Normalization |
| REQ-4 (adapter contract) | Normalization (descriptor schema) + Renderers (obligations) |
| REQ-5 (adapter architecture) | Renderers + Registry (manifest/version gates) |
| REQ-6 (compatibility matrix) | Registry + Harness (proof-anchored cells) |
| REQ-7 (conformance tests) | Harness |
| REQ-8 (Automations isolation) | Store (no reverse dependency by construction) |
| REQ-9 (versioning) | Registry |
| REQ-10 (deployment order) | Registry + Renderers (roadmap) |
| REQ-11 (deliverables/proofs) | External (document set A–D + briefing) |

### Key Design-Induced Invariants
- I2': adapters reference components by canonical ID via descriptors only — the descriptor layer makes a copied component mechanically detectable (no copy survives version check).
- I7': an adapter whose declared Core version differs from the Registry's current version is refused activation (obsolescence detected at load, not at failure).
- Harness results are written only to the Registry; matrix and manifests read from it, so no capability claim exists outside a single authoritative record.
- Registry is passive data + document procedure (no daemon, no 24/7 availability) — compatible with intermittent-PC constraints (R8.4).

### Alternatives Considered
| Candidate | Strength | Weakness | Why Not Selected |
|-----------|----------|----------|-----------------|
| Flat Adapter-per-Runtime | Minimal parts, mirrors existing deliverables, new runtime = one directory | 75% of state in one store; versioning (R9) smeared across adapters; propagation manual per adapter | Cross-cutting REQ 55%, invariants 50%, evolvability 2.2 |
| Broker/Event-Driven Governance | Real-time propagation and obsolescence alarms | Sync cycle Broker↔Adapter; broker implies daemon-like availability conflicting with intermittent PC; bidirectional sync risks duplicate instruction loading | Sync cycle, flow density 0.50, cross-cutting invariants 63%, evolvability 2.5 |

### Metrics Summary
| Metric | Selected (C2) | Flat (C1) | Broker (C3) |
|--------|----------|-------|-------|
| Cross-cutting reqs % | 27% | 55% | 45% |
| Cross-cutting invariants % | 25% | 50% | 63% |
| Flow density | 0.35 | 0.50 | 0.50 |
| God object score | 35% | 75% | 40% |
| Sync cycles | 0 | 0 | 1 |
| Max fan-in | 3 | 3 | 4 |
| Max fan-out | 3 | 3 | 4 |
| Evolvability cost | 1.8 | 2.2 | 2.5 |

---

## Addendum — statut et portée des métriques (2026-12-08)

La sélection Candidate 2 et les conclusions ci-dessus sont conservées sans réouverture. Le statut de l'architecture demeure **`PROPOSED — OWNER APPROVAL PENDING`** : cette analyse et les livrables qui la reprennent ne constituent pas une approbation du propriétaire ni une autorisation d'implémentation.

Les pourcentages et scores du tableau sont les résultats de l'analyse comparative de Kiro. Dans les éléments accessibles pour cette harmonisation, la méthode de calcul reproductible et une validation empirique indépendante ne sont pas établies ; ces valeurs ne doivent donc pas être présentées comme des mesures empiriques vérifiées.

Clarification de portée, sans changement de conclusion : l'invariant I2' motive la détectabilité d'une copie/divergence par comparaison des identifiants et empreintes dans les artefacts effectivement inspectés. Cette comparaison ne constitue pas à elle seule une prévention physique de copie ni une garantie d'enforcement ; tout mécanisme de vérification et son périmètre restent à spécifier et implémenter après approbation.

**Propriété des données (clarification, pas réouverture).** Dans la table « Components », « Owned State » désigne une responsabilité conceptuelle, pas une seconde persistance : Core Component Store possède contenu, identifiants et releases ; Normalization Layer est une transformation déterministe, sans état ni stockage de métadonnées ; Version & Compatibility Registry contient uniquement relations de compatibilité, états, événements, autorisations et références de preuves, avec des références de release et sans recopie de versions/digests par composant. Une divergence est signalée et bloque le rendu/la compatibilité ; elle n'est jamais résolue par choix implicite.

**Proportionnalité de la Normalization (clarification, pas réouverture).** La Normalization Layer n'est ni un moteur autonome, ni un daemon, ni une base de données, ni une duplication manuelle des Markdown en YAML/JSON persistants. C'est une transformation déterministe et sans état, éventuellement une bibliothèque ou une étape interne du Renderer. Une représentation intermédiaire n'est conservée que si un Renderer prouve qu'il en a besoin ; les identifiants, versions, digests et contenus canoniques restent dans le Core Store. Les cinq composants de Candidate 2 sont conservés ; aucun sixième composant « Adapter Store » n'est introduit.

**I7' (activation gate).** L'invariant reste conservé comme exigence de compatibilité, mais il ne décrit pas une gate existante. Le protocole associé est documentaire et fail-closed : tuple Core/adapter/OS/runtime/capacités, intégrité/provenance, contrat, Harness, compensations, revue indépendante, autorisation propriétaire limitée et enregistrement Registry. Tant que le mécanisme n'est pas implémenté, testé et autorisé, aucun adapter ne peut être déclaré activable. Une compatibilité déclarée ou un statut documentaire ne vaut jamais activation fonctionnelle.

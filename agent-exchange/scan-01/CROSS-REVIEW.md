# SCAN-01 — Cross-review DeepSeek / Antigravity

**État : confrontation effectuée, sans décision produit et sans implémentation.**

## 1. Portée et provenance

- Rapport indépendant Antigravity : `agent-exchange/scan-01/ANTIGRAVITY-REVIEW.md` (original conservé sans modification).
- Réponse contradictoire DeepSeek : `agent-exchange/scan-01/AGENT-EXCHANGE.md`.
- L’analyse initiale de DeepSeek a été fournie dans l’historique de conversation ; aucun fichier initial `DEEPSEEK-ANALYSIS.md` n’était présent. Elle n’a pas été recréée silencieusement.
- Aucun retour d’Antigravity sur la réponse DeepSeek n’a été reçu.
- Aucun scan réseau ni test n’a été exécuté. Conclusions basées sur le code, les tests existants et les docs Nmap officielles consultées.

## 2. Synthèse exécutive

Antigravity confirme le défaut central : l’UDP peut transformer des données XML valides mais incomplètes ou des états `open|filtered` en résultat `completed` avec zéro Finding ; VERIFY peut alors marquer une observation VERIFIED. Les critiques d’Antigravity ont également révélé des problèmes supplémentaires confirmés dans les consommateurs de Findings : collision TCP/UDP dans `misconfig_detection`, confiance OS calculée puis ignorée, fingerprint VERIFY sensible au nom de service, CVE/evidence historiques recopiés même après changement de version, états TCP issus des `<port>` explicitement retournés mais non interprétés depuis `<extraports>`, et chaîne d’évidence synthétique/inexacte.

DeepSeek corrige plusieurs affirmations trop générales de son premier rapport : les Findings des hôtes terminés sont persistés au fil de l’eau ; les fragments `<port>` gardent `service@method`/`conf` ; Nmap retransmet déjà les sondes ; le score global Assessment est documenté TCP-only ; l’injection target n’est pas une injection shell ; la concurrence SQLite n’est pas prouvée comme défaillance fréquente.

La critique du séquencement A → B → C est acceptée : corriger UDP/VERIFY provisoirement avant le contrat de fiabilité risquerait une réécriture. Une trajectoire plus cohérente est : **contrat minimal + correctifs vraiment sans ambiguïté → propagation cohérente de bout en bout → CLI et budgets mesurés**, sous réserve des décisions Owner. Cette trajectoire n’autorise aucun travail de code.

## 3. Registre consolidé D1–D17

| ID | Constat consolidé | Verdict | Niveau proposé / note |
|---|---|---|---|
| D1 | XML UDP syntaxiquement valide mais sémantiquement incomplet peut être enregistré `completed/0` | Confirmé | **Élevé** — faux négatif, source de VERIFY faux |
| D2 | UDP ne conserve que les ports `open`; closed/filtered/open|filtered/unknown sont écartés | Confirmé | Élevé — ambiguïté, aggravée avec VERIFY |
| D3 | UDP passe `--version-intensity` sans `-sV` | Confirmé | Moyen — flag sans effet utile; l’ajout de `-sV` est un choix/coût à mesurer |
| D4 | Timeout perd la sortie du processus courant, mais résultats des hôtes déjà terminés sont persistés | Partiellement confirmé | Moyen — portée intra-processus ; arrêt enfant en Ctrl+C à éprouver selon chemin |
| D5 | États TCP existent dans `TcpScanFindings` mais pipeline les jette ; le map `states` ignore `<extraports>` | Confirmé | Moyen-haut — empêche rapport/VERIFY/OS de réutiliser les preuves |
| D6 | UDP vide/incomplet peut retourner SUCCESS au contrôle VERIFY et faire passer l’ancien Finding à VERIFIED | Confirmé | **Élevé** — faux « disparu » |
| D7 | Pipeline `PARTIAL` peut retourner exit 0, y compris tous scans de ports échoués après découverte OK | Confirmé | Moyen-haut — automation interprète mal l’échec |
| D8 | Découverte vide rend le résumé global SUCCESS/exit 0, même si statut dédié `EMPTY` existe et rapport précise « ne prouve pas l’absence » | Confirmé, impact nuancé | Moyen — message CLI global trompeur, rapport plus prudent |
| D9 | `Evidence.command` synthétique ; `Evidence.raw` est un fragment `<port>` réel, sans contexte de run | Confirmé, première description corrigée | Moyen — traçabilité insuffisante ; commande OS parfois fictive si échec |
| D10 | `Finding.confidence` représente tantôt certitude de port, tantôt identification de service/version | Confirmé | Moyen-haut — impact scoring et restitution à clarifier |
| D11 | Validation TCP inspecte le premier host up mais parser traite tous les hosts ; UDP traite tous sans valider target | Confirmé | Moyen-haut — attribution d’observations non vérifiées |
| D12 | Port IDs XML convertis avec `int()` non protégé et sans validation complète de plage côté pipeline | Confirmé | Moyen — une erreur sémantique peut arrêter le pipeline/hôtes suivants |
| D13 | Fingerprint VERIFY inclut champ service mutable ; versions/CVE/evidence originales peuvent être figées | Confirmé, deux défauts distincts | Moyen-haut — faux nouveau/disparu et informations de vulnérabilité obsolètes |
| D14 | `finished` sans `exit` est accepté par défaut comme success | Confirmé comme lacune de validation | Faible — fréquence réelle non démontrée |
| D15 | Découverte n’exige pas la preuve de run complet ; target non validée | Partiellement confirmé | Moyen — parser/target risk ; injection d’options plausible, non reproduite; aucun shell injection |
| D16 | Évidence omet argv/run metadata; `service@conf` est présent dans raw XML mais non consommé structurément | Confirmé, avec nuance | Moyen — auditabilité et confiance |
| D17 | VERIFY conclut après une observation manuelle | Comportement confirmé, défaut non établi | Décision produit — contrat README actuel est une observation réussie; Monitor n’est pas automatiquement transposable |

## 4. Registre des découvertes additionnelles

| ID | Découverte | Verdict | Gravité proposée / caveat |
|---|---|---|---|
| N1 | `_detect_os()` renvoie `os_confidence`, mais Finding reçoit la confiance de l’hôte up | Confirmé | Moyen-haut — OS probabiliste transmis comme contexte CVE ; host certainty et OS certainty doivent être séparées |
| N2 | `misconfig_detection` construit ses index par numéro seul, sans protocole | Confirmé | **Élevé** — p.ex. TCP/161 peut déclencher constat SNMP UDP ; HTTP/TCP peut être influencé par UDP port 80/443 |
| N3 | Target passé à Nmap sans validation ni option terminator | Partiellement confirmé | Moyen à confirmer — pas d’injection shell ; test faux-exécutable/Nmap nécessaire pour prouver option injection |
| N4 | Assessment completeness ne mesure que TCP, volontairement documenté ; host-map générique accepte des Findings à port sans filtrage, mais template de ports TCP utilise une autre liste filtrée | Partiellement confirmé | Faible-moyen — l’assertion « rapport affiche UDP dans Open TCP ports » n’est pas établie pour le chemin template observé |
| N5 | `TcpScanFindings.states` ignore les `<extraports>` | Confirmé | Moyen — le parser Monitor séparé gère des cas d’attribution, sans être automatiquement réutilisable |
| N6 | `-O` passe avant le TCP séparé et l’OS est ensuite injecté dans enrichissement CVE | Partiellement confirmé | Moyen — couplage avéré ; « double scan des mêmes 1000 ports » probable mais scaninfo/ports exacts à capturer en VM |
| N7 | Pas de timeout SQLite explicite et WAL réactivé à chaque connexion ; opérations même session peuvent remplacer/racer | Partiellement confirmé | Moyen potentiel — sqlite3 a un délai par défaut de 5 s ; concurrence et corruption logique à reproduire avant gravité finale |
| N8 | Décodage dépend de locale pour Nmap XML/service banners | Partiellement confirmé | Faible-moyen potentiel — erreurs de décodage sont fail-closed ; corruption effective selon plate-forme à tester |
| N9 | Evidence OS annonce commande `-O` même si OS scan a échoué | Confirmé | Moyen — provenance inexacte |
| N10 | Validateur TCP vérifie le nombre `numservices`, pas que `scaninfo/@services` égale le port-set demandé | Confirmé comme lacune du validateur | Faible-moyen — fixture contrôlée démontrerait l’acceptation ; source réelle non montrée |

### Hypothèses encore à éprouver

- Nmap réel : états XML, `extraports`, `reason`, `runstats`, `timedout`, code retour pour UDP silencieux, timeout et `-sV`.
- Coût UDP `-sV`, résolution des ports open|filtered, impact des timing templates.
- `-O` scaninfo et ports réellement sollicités ; effet d’un port ouvert+fermé fourni explicitement.
- Nmap accepte-t-il de traiter un target option-looking comme option malgré argv en liste ?
- Ctrl+C/termination enfant sur les chemins TCP/UDP de l’interface complète.
- Deux processus sur la même session SQLite : verrouillage, remplacement de lignes, statuts de scan.
- Décodage de XML/bannières UTF-8 en locales Windows cp1252 et Linux ASCII.
- Identité VERIFY lors de bannière/table change ; actualisation CVE/explanations.

## 5. Points techniques déterminants

### Protocole et Findings

Les Findings TCP et UDP contiennent déjà un module distinct (`tcp_scan`/`udp_scan`), mais `misconfig_detection` perd cette dimension en indexant uniquement par port. Les index et règles doivent porter `(host, protocol, port)` ou des vues séparées TCP/UDP ; les règles SNMP consultent UDP, SSH/HTTP/SMB/RDP TCP. Les contrôles multi-protocoles doivent exiger l’observation complète de chaque protocole concerné.

### CVE et version actualisés

VERIFY doit apparier sur une identité logique stable (session/target, module/protocole, host, port, règle) qui n’inclut pas le nom ou la version mutable. Lorsqu’un port Finding existe encore, le scanner fournit le nouvel état de service/version ; l’enrichissement CVE et l’explication doivent être recalculés puis rescored. Les nouveaux Findings créés par VERIFY doivent suivre le même pipeline que ceux du scan initial. Politique exacte de retrait/downgrade des anciennes CVE à faire approuver.

### Erreurs de parsing isolées

Erreur sémantique pour un host: marquer cet host incomplet/failed et poursuivre les autres résultats qui ont des preuves indépendantes. Un document XML malformé/tronqué ne permet pas d’affirmer la complétude globale ; ne pas « réparer » arbitrairement le XML. Le pipeline actuel lance un Nmap par host pour TCP/UDP, donc une exception de portid invalide devrait être convertie en erreur typée de ce host plutôt que sortir par l’exception générique et empêcher les hosts suivants.

### Evidence fidèle et résultats partiels

L’argv exact doit être capturé au boundary de lancement ; `nmaprun/@args` est une source de corroboration. L’évidence par Finding peut garder le fragment `<port>`, mais elle doit référencer contexte d’exécution (id/hash/artefact, statut, paramètres, code retour) sans dupliquer tout le XML dans chaque Finding. Les Findings dérivés de misconfiguration devraient référencer leurs Findings sources et règle de dérivation, pas inventer une commande qui n’a pas été exécutée. À décider : taille/rétention/artifact store.

### Statuts

Séparer au minimum : complétude/exécution, cause de dégradation/arrêt, états par protocole/port, certitude service et précision de version. Un scan UDP `COMPLETE` peut contenir plusieurs ports `OPEN|FILTERED`; ce n’est pas un scan `FAILED`, mais ce n’est pas preuve d’absence. La couche globale peut être `PARTIAL` si des hosts/phases ne sont pas réalisés. Un status inconnu ou absent d’une ancienne session ne vaut jamais zéro.

### `<extraports>`

Valider counts et coverage contre la liste demandée. Attribuer un état par port uniquement si `<extrareasons ports>` fournit une attribution suffisamment vérifiable ou si un unique groupe couvre exactement le résiduel ; si plusieurs groupes sans attribution laissent les ports indéterminés, conserver état/count ambigus, sans assigner arbitrairement CLOSED. UDP doit aussi conserver les agrégats de state groupes et ne pas réduire un XML complet avec `open|filtered` à « aucun port ouvert ».

## 6. Architecture et lots

| Lot | Proposition | Dépendances | Risque de réécriture |
|---|---|---|---|
| **1 — décisions minimales + corrections locales** | Fixer invariants (absence seulement après COMPLETE+CLOSED), valider XML/host/port, isoler parsing, indexes protocol-aware, target grammar ; corriger la représentation OS-confidence. Flag UDP `--version-intensity` sans `-sV` demande décision (supprimer intensity ou activer version probes) | Owner décide conventions cibles, protocoles et valeurs ; tests de contrat avant code | Faible à moyen si les interfaces de résultat restent adaptables ; risque si corrections ad hoc codent des statuts temporaires |
| **2 — fiabilité end-to-end** | Résultat typé unifié, états et raison par host/phase, états ports/protocole, VERIFY stable et CVE refreshed, Evidence/run provenance, reports/exit statuses | Lot 1 invariants ; décisions schema/evidence/exit/status | Élevé cross-layer, mais un lot cohérent évite de réécrire les correctifs locaux d’un Lot 1 provisoire |
| **3 — CLI / OS / timeouts mesurés** | Opérations séparées ou mode hybride, OS indépendant/relancé, budgets de phase/processus/session et Nmap après VM | Lot 2 résultats persistables/indépendants ; labo et décisions UX/plateforme | Moyen-haut compatibilité ; risque moindre si le résultat du scanner est découplé de la CLI |

**Évaluation du séquencement :** la proposition Antigravity est préférable à l’ordre initial A→B→C si Lot 1 reste un « contrat minimal + fixes réellement indépendants » et n’introduit pas son propre enum provisoire. Lot 2 devrait regrouper UDP, VERIFY, report, exit, données d’état, D13 et Evidence, plutôt que répartir une moitié de contrat dans chaque ticket. Lot 3 n’exige pas forcément une nouvelle commande OS : options explicites additive/hybride peuvent préserver `netlab scan`; le choix reste ouvert. `-O` peut faire son probing Nmap même sans états persistés ; réutiliser un scan précédent pour réduire coût nécessite ces états.

## 7. Accords et désaccords

### Accords

- Les défauts critiques sont UDP incomplet/ambigu → faux « zéro » → VERIFY VERIFIED.
- TCP est mieux validé que UDP ; la sémantique de complétude doit traverser scanner, outcomes, VERIFY et report.
- Les résultats d’hôtes précédemment terminés survivent généralement aux défaillances d’un hôte ultérieur ; le fragment du processus courant timeout est perdu.
- Les états TCP actuels retournés par le parser de pipeline ne sont pas exhaustifs puisque `<extraports>` est ignoré.
- `Evidence.command` ne représente pas fidèlement les exécutions réelles ; le fragment raw `<port>` a des informations utiles qui doivent être réutilisées.
- Nmap a ses propres retries ; ne pas fixer les budgets sans laboratoire.
- CLI a des collisions de flags (`-t`, `-p`, `-s`) qui interdisent de reprendre littéralement les suggestions compactes.

### Désaccords / décisions non résolues

- VERIFY : une seule observation manuelle COMPLETE+CLOSED (recommandation Antigravity) ou plusieurs observations ?
- UDP `-sV` par défaut, opt-in ou non ; intensité et durée ?
- Modèle de statuts exact : complétude, causes, CANCELLED, NOT_RUN, UNKNOWN et agrégation multi-host.
- Certitude de port/service/version et traitement des Findings port ouverts sans service, qui peuvent être exclus du score à cause de `POSSIBLE`.
- Exit code pour PARTIAL (compatibilité vs scripts) ; code pour découverte vide.
- Schema/output: uniquement outcome strings vs données run/port par table/artifact ; rétention Evidence.
- Support IPv6/hostname et parsing sécuritaire des cibles.
- Concurrence de scans sur même session : supportée ou interdite/serialisée ?

## 8. Options d’architecture rappelées

- **A — Correction ciblée** : plus petite surface immédiate, mais si elle change seulement parser UDP sans propagation cohérente, VERIFY, report et exit restent contradictoires. Peut être un sous-ensemble du Lot 1, non une séquence entière avant contrat.
- **B — États de fiabilité end-to-end** : traite la cause structurelle et réduit les contradictions ; plus cher, touche stockage/rapport/VERIFY/Finding consumers.
- **C — opérations CLI indépendantes** : budgets plus lisibles et OS isolable, mais ne corrige pas par elle-même le modèle de résultat ; en dépendance de B pour garder des états cohérents.
- **Trajectoire recommandée pour décision** : contrat/invariants d’abord, petites validations sans ambiguïté ensuite, fiabilité end-to-end en un bloc cohérent, UI/timeouts après mesures. Aucune option n’est choisie au nom du propriétaire.

## 9. Décisions restant au propriétaire

1. Sémantique COMPLETE/PARTIAL/FAILED/CANCELLED/NOT_RUN/UNKNOWN et raisons distinctes.
2. Conditions autorisant une conclusion d’absence/VERIFIED par protocole, observations manuelles et règles VERIFY.
3. États UDP et traitement des `open|filtered`, des replies ICMP et des third-party replies.
4. Service/version séparés de la certitude de port ; OS confidence séparée de l’observation de présence.
5. UDP `-sV` et modes/intensité après labo.
6. Identité stable et recalcul CVE/explanation lors d’un changement de version.
7. Format et stockage Evidence, argv, XML, provenance et rétention.
8. `scan_outcomes` sans migration si possible ou évolution schema pour détail par phase/port.
9. Politique de sortie CLI pour PARTIAL/FAILED/empty et compatibilité.
10. Interface de scan : garder pipeline, options dédiées, sous-commandes ou hybride ; découplage OS et ordre CVE.
11. Timeouts, retries, host timeout, deadline globale après mesure.
12. Target formats, IPv6 et sécurité argv.
13. Concurrence SQLite même session.
14. Découpage et ordre SCAN-01.

## 10. État Git et confirmation

Au début de cette confrontation, HEAD était `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`, branche `a4-arena`; les modifications préexistantes de `docs/IMPLEMENTATION-TRACKING.md` et `docs/MASTER-REFERENCE.md` étaient présentes et préservées. L’index était vide. Aucun code, document canonique, migration, commit, push, merge, rebase, amend ou branche n’a été touché. Seuls les nouveaux fichiers d’échange `AGENT-EXCHANGE.md` et `CROSS-REVIEW.md` sont créés par cette mission. Aucune implémentation n’est autorisée ni commencée.

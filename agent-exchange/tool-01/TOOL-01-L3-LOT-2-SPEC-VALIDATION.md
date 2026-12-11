# SENTINELX — TOOL-01 L3 — Validation préalable de la spécification du lot 2

**Objet :** `TOOL-01-L3-LOT-2-IMPLEMENTATION-SPEC.md`  
**Verdict :** **ne pas commencer l’implémentation à partir de la spécification actuelle**. Des corrections ciblées sont indispensables pour éviter une certification positive sans preuve suffisante et la perte d’informations de cible déjà présentes dans le XML.

## 1. Verdict exécutif et état constaté

**Claude Sonnet 5.5 ne peut pas encore implémenter ce lot sans risque connu.** Les principaux défauts sont localisés dans la spécification : elle autorise implicitement un code retour inconnu et un `finished/@exit` absent, traite un état d’hôte inconnu comme `UP`, laisse passer certains résultats `scope_contains() == UNKNOWN`, et omet le contrôle `numservices == cardinalité du scope demandé`. Plusieurs de ces chemins peuvent rendre `coverage_certified=True` sans preuve positive suffisante.

Le code livré au lot 1 est présent dans `core/scan_context.py` et `tests/test_scan_context.py`. Les types `TargetCoverage`, `CertificationDefect`, scopes, enums, invariants I1–I8 et `origin_matches_context()` correspondent aux dépendances annoncées par la spécification. `core/process_control.py` confirme que `run_process_raw()` retourne normalement le code du processus, mais met `returncode=None` sur timeout ou erreur de lancement, avec les indicateurs correspondants; `ScanInterrupted` est propagée.

**Vérification exécutée :** `venv/bin/python -m pytest tests/test_scan_context.py --tb=short -q` — **125 passed**. Il s’agit des tests du lot 1 seulement, pas d’une validation du lot 2 ni de la suite TOOL-01.

**État Git lu avant rédaction :** branche `a4-arena`, HEAD `095f023`; dépôt non propre, avec modifications préexistantes et fichiers `core/scan_context.py`, `tests/test_scan_context.py` et `agent-exchange/` non suivis. Aucun de ces changements n’a été modifié dans cette mission.

## 2. Tableau P1–P9

| Point | Statut | Classement | Conclusion concise |
|---|---|---|---|
| **P1 — `returncode is None`** | Confirmé, avec nuance | **BLOCKER** | Le flux réel signale normalement timeout/launch error séparément, mais le contrat exige `returncode == 0`. Le pseudo-code laisse un `None` sans autre indicateur poursuivre jusqu’à une certification possible. Il faut le traiter comme inconnu, jamais comme succès. |
| **P2 — `finished/@exit` absent** | Confirmé | **BLOCKER** | La spécification marque ce run comme terminé normalement. R2.2 §C.7.2 et les décisions §5 exigent explicitement `exit="success"` présent. |
| **P3 — état hôte absent/inconnu** | Confirmé | **BLOCKER** | Seul `state == "down"` est traité comme non-UP; l’absence de `<status>`, d’attribut `state` ou une valeur inconnue tombe dans la branche UP. |
| **P4 — `scope_contains()` UNKNOWN** | Confirmé | **BLOCKER** | Seul `False` rejette un port. `None` permet de continuer. Un scope absent/inconnu ou un port invalide peut donc ne pas bloquer une certification. |
| **P5 — `per_target` aux retours anticipés** | Confirmé | **BLOCKER** | Les retours sur annulation, lancement, timeout et code non nul renvoient `{}`, en contradiction directe avec l’obligation de produire une entrée pour chaque cible demandée et de préserver les faits partiels connus. |
| **P6 — invariants `RunCertificate`** | Partiellement confirmé | **BLOCKER** pour le mapping vide; limite à clarifier pour la liste exacte | Les contrôles de type, la copie défensive et l’immutabilité sont bien spécifiés. Mais `coverage_certified=True` accepte `per_target={}`. La classe ne peut pas vérifier les cibles demandées manquantes, car elles ne figurent pas dans ses champs; la fonction de certification, elle, doit garantir l’ensemble exact. |
| **P7 — corroboration `nmaprun/@args`** | Confirmé | **FOLLOW-UP** | La recherche par sous-chaîne de `-sS`/`-sT` peut confondre un argument ou un nom de cible contenant ces caractères avec un flag Nmap. Cela risque surtout un faux rejet, pas une certification positive injustifiée. |
| **P8 — `scaninfo/@type`** | Partiellement confirmé | **BLOCKER** | Une valeur explicitement attendue est bien acceptée et une valeur inattendue bloque. En revanche, `type` absent est accepté comme s’il n’y avait pas de contradiction, alors que le contrat exige une technique confirmée. Une valeur inconnue est aussi étiquetée « mismatch » au lieu d’être distinguée d’une contradiction connue. |
| **P9 — cohérence références/tests/signatures** | Partiellement confirmé | **BLOCKER** pour les trous de couverture; **NON-BLOCKING** pour les détails de forme | La matrice couvre plusieurs cas utiles, mais omet des tests correspondant aux défauts P1–P8 et l’algorithme n’emploie pas `_cert_scope_port_count`. Il manque notamment la comparaison de `numservices` avec le scope, le traitement des `<port>` non-TCP, et des tests sur la présence/validité de `scaninfo/@services`. F18–F21 portent sur OS/discovery et sont légitimement hors de ce lot TCP. |

## 3. BLOCKER — problèmes démontrés et corrections indispensables

### B1 — Un code retour inconnu peut devenir un succès

**Références :** spécification §2.4, lignes 251–263 (`RC_NONZERO` exclut `None`); §3.3 étape 1, lignes 353–376; contrat R2.2 §C.7.2, lignes 638–650; décisions §5, ligne 53. Dans `core/process_control.py`, `RawNmapResult.returncode` est `Optional[int]` (l. 54–60); `run_process_raw()` retourne `None` pour timeout (l. 147–154) ou lancement impossible (l. 155–160), normalement accompagnés de leur indicateur.

Le pseudo-code ne rejette que `returncode is not None and returncode != 0`. Un résultat construit par un autre chemin, ou incohérent avec les indicateurs, peut donc atteindre le parsing et `process_finished=True`. Or le contrat exige `returncode == 0`, pas seulement « pas de code non nul ».

**Risque :** certifier la couverture alors que la terminaison du processus n’est pas prouvée. Le fait que le producteur actuel associe normalement `None` à timeout/erreur ne justifie pas de traiter `None` comme rc=0.

**Correction minimale :** exiger explicitement `raw.returncode == 0`. Pour `None` sans cause plus précise, conserver l’incertitude (`process_finished=False`, couverture non certifiée, défaut global distinct tel que `RC_UNKNOWN`); ne pas la transformer en `RC_NONZERO`/`FAILED` sans preuve d’échec.

**Test requis :** XML nominal + `returncode=None`, `timed_out=False`, `launch_error=None`, `cancelled=False` → aucune certification; vérifier que la cause reste inconnue/incomplète et que les informations XML interprétables restent accessibles.

**Nature :** correction de la spécification et de l’implémentation, compatible avec les contrats approuvés; aucune autorisation propriétaire nécessaire.

### B2 — `finished` sans `exit` est pris pour un achèvement normal

**Références :** spécification §3.3 étape 4, lignes 401–415; R2.2 §C.7.2, lignes 638–650; décisions §5, ligne 53.

La branche accepte explicitement l’absence de `exit` (`get("exit") is not None` est requis pour échouer), puis met `process_finished=True`. Les deux sources normatives exigent un unique `runstats/finished` avec `exit="success"` **présent**.

**Risque :** attribut absent converti en preuve de succès; le résultat peut atteindre la certification de couverture.

**Correction minimale :** exiger `finished.get("exit") == "success"`. Un attribut absent doit produire un défaut et `process_finished=False`, sans le confondre avec `exit="error"` si le code veut préserver cette distinction.

**Test requis :** `finished` unique sans `exit` → `process_finished=False`, `coverage_certified=False`, défaut explicite; conserver en tests les cas `exit="success"`, `exit="error"`, zéro et plusieurs `finished`.

**Nature :** correction de la spécification et de l’implémentation, compatible; pas d’autorisation propriétaire nécessaire.

### B3 — Un statut d’hôte inconnu devient UP

**Références :** spécification §3.4, lignes 576–613; enums `TargetPresence.UP/DOWN/UNKNOWN` dans `core/scan_context.py` l. 87–92; contrat R2.2 §C.7.2, lignes 650 et 659.

Le helper extrait `state` ou `""`, traite seulement `down` comme DOWN, puis commente « Hôte UP » pour toutes les autres valeurs. Un hôte sans `<status>`, sans attribut `state`, ou avec `state="unknown"`/valeur inattendue est donc susceptible d’être certifié UP.

**Risque :** absence de preuve positive de présence convertie en cible UP certifiée.

**Correction minimale :** ne classer UP que sur `state="up"` explicite; DOWN que sur `state="down"` explicite; sinon `TargetPresence.UNKNOWN`, non certifiée, avec un motif local explicite. Préserver un éventuel état de cible connu malgré un défaut global.

**Tests requis :** `<status>` absent; `<status/>`; `state` absent; `state="unknown"`; valeur inconnue; et contrôle positif `state="up"`. Aucun cas incertain ne doit produire UP/certified.

**Nature :** correction de la spécification et de l’implémentation compatible. Le motif local d’état inconnu doit être nommé dans la spécification, mais n’altère pas une décision produit.

### B4 — Un résultat UNKNOWN de scope est assimilé à une appartenance acceptable

**Références :** spécification §3.5, lignes 634–657 (rejet uniquement si `in_scope is False`); §3.2, lignes 327–333 (`_cert_scope_port_count`); contrat R2.2 §C.7.2, lignes 651–657. Le contrat existant `scope_contains()` dans `core/scan_context.py` l. 278–287 retourne `None` si le scope ou le port n’est pas utilisable.

La spécification laisse passer `None`. Elle permet aussi un scope demandé TCP absent (`InvocationEvidence` ne l’interdit pas) et ne vérifie pas que `numservices` égale la cardinalité du scope. Enfin, l’absence de `scaninfo/@services` ne produit pas de défaut (lignes 471–479), alors que le contrat exige l’égalité exacte au scope transmis.

**Risque :** certificat de couverture alors que l’appartenance des ports, le périmètre complet ou le nombre de services ne sont pas établis.

**Correction minimale :** pour certifier, exiger un scope TCP valide; exiger `scope_contains(...) is True` pour chaque port; rejeter `False` comme hors scope et `None` comme inconnu/non certifiable. Vérifier `numservices == _cert_scope_port_count(requested_scope)`. Exiger que `scaninfo/@services` soit présent, valide et égal au scope demandé pour chaque entrée TCP, selon le contrat approuvé.

**Tests requis :** scope absent; scope contenant une valeur invalide; `portid` hors plage; `services` absent/invalide/différent; `numservices` différent de la cardinalité malgré `services` égal; plusieurs `scaninfo` avec services discordants. Toutes ces situations doivent bloquer la certification sans prétendre qu’un port est fermé ou hors scope lorsque l’appartenance est inconnue.

**Nature :** corrections de spécification et d’implémentation compatibles; pas d’autorisation propriétaire nécessaire.

### B5 — Les retours anticipés abandonnent `per_target` et les faits partiels

**Références :** spécification §3.3, lignes 353–376 (`{}` pour CANCELLED, LAUNCH_ERROR, TIMEOUT et RC_NONZERO); §2.1 et §3.6 règle 6, lignes 139–146 et 691–698; contrat R2.2 §C.7.2–C.7.3, lignes 659–665.

Le document exige une entrée pour chaque cible, mais les chemins d’erreur retournent une map vide. En outre, les retours avant parsing empêchent de préserver une présence UP/DOWN/ABSENT déjà lisible dans un XML partiel. R2.2 permet de conserver des faits locaux entièrement interprétables même quand le run global échoue; cela ne signifie pas certifier la couverture.

**Risque :** perte de preuve connue et structure de résultat non conforme au contrat; l’implémenteur peut croire que `{}` signifie qu’aucune cible n’a été demandée ou observée.

**Correction minimale :** toujours retourner une entrée par cible demandée. Si aucun XML exploitable, utiliser `TargetPresence.UNKNOWN` avec défaut, sans inventer d’observation. Si le XML est interprétable, conserver la présence connue mais laisser `certified=False` en présence du défaut global. Ne pas convertir un défaut global en DOWN/ABSENT.

**Tests requis :** pour rc non nul et timeout avec XML complet/partiel interprétable, présence UP connue mais non certifiée; XML invalide et erreur de lancement, toutes les cibles présentes avec présence UNKNOWN; deux cibles, preuve connue pour l’une et inconnue pour l’autre. Vérifier que le défaut global reste dans `degradation` et que les faits connus ne disparaissent pas.

**Nature :** correction de spécification et d’implémentation compatible. Le motif nécessaire pour une cible UNKNOWN non évaluée doit être défini dans la spécification.

### B6 — La classe accepte un certificat positif sans aucune cible

**Références :** spécification §2.2, lignes 152–212, et §2.3 RC-1..RC-5, lignes 232–240; test T39, lignes 824–829; `TargetCoverage` du lot 1, `core/scan_context.py` l. 474–505.

`RunCertificate.__post_init__` vérifie les valeurs présentes mais n’interdit pas `coverage_certified=True` avec `per_target={}`. Cela contredit la définition de couverture globale et le contrat qui exige une liste demandée non vide et toutes les cibles certifiées.

La fonction `certify_tcp_run` prévoit de contrôler les cibles de l’invocation, mais cette protection ne corrige pas l’invariant de l’objet lui-même, alors que la spécification et T39 testent une construction directe.

**Correction minimale :** ajouter le rejet de `coverage_certified=True` avec map vide; vérifier dans `certify_tcp_run` que `set(per_target) == set(invocation.requested_targets)` avant de produire un certificat positif. Les valeurs de toutes les entrées doivent être certifiées et sans défaut; `degradation` doit être vide. Ajouter les tests directs.

**Limite à expliciter :** sans conserver/recevoir les cibles attendues dans le constructeur, `RunCertificate.__post_init__` ne peut pas détecter à lui seul une cible demandée omise. Pour éviter une modification non autorisée de la forme approuvée, la correction minimale est de rendre l’exhaustivité des clés une précondition vérifiée par `certify_tcp_run` et de documenter que cette fonction est l’unique source autorisée d’un certificat opérationnel. Si l’on exige que l’objet autonome détecte lui-même une clé omise, il faut une décision propriétaire sur l’ajout d’un argument/champ de cibles attendues.

**Nature :** map vide et exhaustivité dans la fabrique : correction compatible. Ajout de cible attendue au type : autorisation propriétaire nécessaire si la forme de R2.2 est considérée verrouillée.

### B7 — La valeur `scaninfo/@type` absente ne bloque pas la certification

**Références :** spécification §3.3 étape 6, lignes 460–469 et §8 A2, lignes 883–887; contrat R2.2 §C.7.2, lignes 648 et 655–659; décisions §5, ligne 53.

Le pseudo-code ne signale que `ping` ou une valeur non vide différente. Une valeur absente passe donc sans défaut et peut participer à `coverage_certified=True`. Le contrat demande une technique cohérente/confirmée; absence de contradiction n’est pas confirmation. Une valeur inconnue est en outre classée comme mismatch, sans distinguer contradiction connue et preuve inconnue.

**Risque :** run certifié malgré l’absence de preuve XML de la technique effective; information d’incertitude perdue pour l’adaptateur.

**Correction minimale :** distinguer explicitement : type attendu → confirmé; autre type connu → contradiction; type absent ou non reconnu → inconnu/non confirmé. Les deux derniers empêchent la certification, avec des motifs sémantiquement adaptés. Préciser que l’adaptateur doit représenter la technique effective comme UNKNOWN lorsque la contradiction le requiert, plutôt que de réutiliser automatiquement la technique demandée.

**Tests requis :** `connect` confirmé, `syn` confirmé, contradiction CONNECT↔SYN, `ping`, attribut absent, valeur inconnue. Seul le type attendu explicitement présent autorise une certification; vérifier le motif exact et la technique effective transmise.

**Nature :** correction de la spécification et de l’implémentation compatible avec R2.2; pas d’autorisation propriétaire nécessaire tant qu’aucun champ public/nouveau contrat n’est ajouté.

### B8 — Contrôles de table de ports incomplets

**Références :** spécification §3.5, lignes 634–688; contrat R2.2 §C.7.2, lignes 651–657.

Le helper ignore les `<port>` dont `protocol != "tcp"` (l. 638–640) au lieu de signaler un élément incompatible dans un run TCP. Il ne valide pas non plus que chaque `portid` a une appartenance certaine et dans la plage, le résultat UNKNOWN étant laissé passer via B4. Le nombre de services demandé n’est jamais comparé à `numservices`, malgré le helper `_cert_scope_port_count` annoncé. Cela permet notamment de certifier une table qui ne couvre qu’une partie du scope si les autres compteurs/XML sont construits de façon cohérente.

**Risque :** certificat TCP malgré une entrée d’un autre protocole ou une cardinalité qui ne correspond pas au périmètre effectif demandé.

**Correction minimale :** valider chaque `<port>` rencontré contre le protocole TCP attendu; toute entrée incompatible empêche le certificat de cette cible/run. Employer le helper de cardinalité ou une équivalence exacte et vérifier `numservices == |requested_scope|`.

**Tests requis :** `<port protocol="udp">` dans un certificat TCP; portid hors plage; scope de deux ports avec `numservices=1` mais table de cardinalité interne exacte; valeurs `services` absente ou en désaccord.

**Nature :** correction de spécification et d’implémentation compatible; pas d’autorisation propriétaire nécessaire.

## 4. FOLLOW-UP et NON-BLOCKING

### FOLLOW-UP — faux positifs de la recherche dans `nmaprun/@args`

**Référence :** spécification §3.3 étape 7, lignes 481–492; test T38, ligne 827.

`"-sS" in args_str` peut déclarer une contradiction si la sous-chaîne apparaît dans un nom de cible ou une valeur d’argument, sans être un flag. Utiliser une comparaison de jetons complète et prudente (par exemple tokenisation adaptée au format de `args`, puis égalité exacte), ou documenter les formes de flag effectivement reconnues; ne pas ajouter un parseur général inutile.

**Test ciblé :** cible `host-sS.example` ou argument contenant `-sS` comme sous-chaîne, sans token de flag `-sS`; aucun `ARGS_CONTRADICTION`. Garder les tests de vrais flags contradictoires.

**Nature :** correction d’implémentation compatible, éventuellement clarifiée dans la spécification; aucune autorisation propriétaire.

### NON-BLOCKING — validations de forme et fixture DTD

- `InvocationEvidence.requested_targets` est converti par `tuple(...)`; une chaîne seule deviendrait un tuple de caractères au lieu d’être refusée. Rejeter `str`/`bytes` comme conteneur, conformément au contrat tuple de cibles. Ajouter aussi un test de mutation de la source et de refus de modification de `RunCertificate.per_target`.
- Les tests prescrits ne distinguent pas encore explicitement la validation DTD officielle de la validation sémantique. R2.2 §C.7.3 exige que le statut DTD soit rapporté séparément et interdit de revendiquer un DTD-PASS par inférence. À la réception, consigner l’outil/DTD/version/hash et les résultats, ou signaler le volet NON PROUVÉ; une dérogation si la DTD est indisponible relève du propriétaire.
- Les cas F18–F21 (OS/discovery) ne doivent pas être ajoutés au certificateur TCP du lot 2 : leur séparation est conforme au périmètre. Le test nominal T01 couvre pratiquement F01/F04; expliciter dans la matrice la correspondance est préférable pour la traçabilité, sans constituer seul un blocage.

## 5. Matrice de tests à ajouter ou corriger

| Tests | Démonstration nécessaire | Correspondance |
|---|---|---|
| **N01** | XML nominal mais `returncode=None`, indicateurs d’erreur faux : pas de `process_finished`, pas de couverture certifiée, cause non transformée en succès/échec certain | P1 |
| **N02** | `finished` sans `exit`; `exit=success`; `exit=error`; absence/duplication de `finished` | P2, T15–T17 |
| **N03** | absence de `<status>`, `state` absent, `unknown`, valeur inattendue, `up`, `down` | P3, T07–T08 |
| **N04** | scope absent/invalide, `scope_contains=None`, `portid` invalide/hors plage; `False` reste distinct de `UNKNOWN` | P4 |
| **N05** | absence/incohérence de `scaninfo/@services`; `numservices` différent de la cardinalité du scope; scaninfo multiples contradictoires | P4/P9 |
| **N06** | retour anticipé avec chaque cible toujours présente dans `per_target`; XML partiel interprétable conserve UP/DOWN connu non certifié; XML illisible donne UNKNOWN, jamais ABSENT | P5 |
| **N07** | construction directe de `RunCertificate` : map vide avec `coverage_certified=True` refusée; défaut global/local et cible non certifiée incompatibles; factory renvoie exactement les clés demandées | P6 |
| **N08** | type `connect`/`syn` attendu, contradiction connue, `ping`, absent, inconnu; technique effective inconnue si non confirmée/contredite | P8 |
| **N09** | `<port protocol="udp">` dans run TCP, port hors plage, scope multiports et cardinalité mismatch | P4/P9 |
| **N10** | args contenant `-sS` dans un nom/une valeur sans flag exact; vrai flag exact contradictoire | P7, T38 |
| **N11** | copie défensive et mapping `per_target` réellement non modifiable; `requested_targets` chaîne refusée | P6/P9 |

Conserver les cas déjà prévus T01–T40 qui restent pertinents. Ne pas considérer que leur présence dans la spécification équivaut à leur exécution : les fichiers de tests actuels ne contiennent que les tests du lot 1.

## 6. Ambiguïtés nécessitant éventuellement le propriétaire

1. **Exhaustivité des clés de `RunCertificate` :** le contrat de type listé à R2.2 ne stocke pas les cibles attendues. L’exhaustivité peut être imposée sans changement de type à la frontière `certify_tcp_run`; si l’invariant doit être garanti par toute construction directe de l’objet, le propriétaire doit autoriser un argument/champ supplémentaire de cibles attendues. Recommandation minimale : garder la forme approuvée, déclarer `certify_tcp_run` seule fabrique opérationnelle, vérifier map non vide et égalité exacte des clés dans cette fabrique.
2. **Validation DTD à la réception :** selon R2.2 §C.7.3, si la DTD officielle locale ne peut pas être vérifiée, une réception avec ce volet non prouvé exige l’accord explicite du propriétaire. Cela ne bloque pas le début du codage une fois les corrections BLOCKER de la spécification faites, mais bloque toute affirmation de DTD-PASS sans preuve.

Aucune contradiction entre les sources normatives consultées n’impose de rouvrir une décision D-01 à D-12, D-07, C26, C27 ou C28. Les défauts ci-dessus sont des écarts de la spécification par rapport à R2.2 §C.7.2–C.7.3, pas une demande de redessiner L3.

## 7. Recommandation finale à l’implémenteur

**Attendre une révision ciblée de la spécification, puis commencer directement le lot 2.** La révision doit au minimum intégrer B1–B8 et les tests N01–N09. Une fois ces corrections inscrites, Claude Sonnet 5.5 peut implémenter le lot sans nouvel audit général, en restant dans `core/scan_context.py` et `tests/test_scan_context.py`, sans toucher aux adaptateurs du lot 3 ni à l’architecture approuvée.

Les observations et présences connues doivent rester disponibles lorsque la certification globale échoue; aucune absence d’attribut ou de preuve ne doit devenir un succès, et aucune incertitude ne doit être artificiellement transformée en échec certain.

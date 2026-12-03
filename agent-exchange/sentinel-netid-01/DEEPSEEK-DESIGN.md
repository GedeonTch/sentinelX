# SENTINELX — SENTINEL-NETID-01 : Conception technique

> **Statut : conception READ-ONLY terminée — proposition non approuvée ; aucune implémentation.**
> **Date :** 2026-11-27
> **Branche / HEAD :** `a4-arena` / `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`
> **Ticket :** `SENTINEL-NETID-01`, inscrit dans `docs/MASTER-REFERENCE.md` §6.3 et `docs/IMPLEMENTATION-TRACKING.md` lignes 617–666. Statut consigné : accepté pour inscription documentaire, non commencé, implémentation non autorisée.
> **Périmètre :** conception de l'identité et de la persistance de Sentinel Monitor. Le scanner d'audit et ses `session_id` sont exclus.
> **Sources lues dans l'ordre demandé :** README project-reference, MASTER-REFERENCE, IMPLEMENTATION-TRACKING, audit parent Arena, addendum Arena, ticket ; puis vérification directe du code et des tests.

## Conventions

| Marqueur | Sens |
|---|---|
| **[F]** | Fait confirmé directement par le dépôt / les tests, avec référence. |
| **[H]** | Hypothèse à valider dans un environnement réel. |
| **[?]** | Inconnu sans expérimentation ou décision. |
| **[P]** | Proposition de conception, non approuvée. |

`KNOWN`, `UNKNOWN` et `CHANGED` sont ici des états conceptuels, pas des noms approuvés de classe, colonne ou champ. Toute solution ci-dessous reste une proposition soumise au propriétaire.

### Vérification des sources et du dépôt

- `docs/project-reference/README.md` : 107 lignes; hiérarchie d'autorité et ordre de lecture contrôlés.
- `docs/MASTER-REFERENCE.md` : en-tête « Révision : 2026-11-10 »; état courant explicitement actualisé au 2026-11-26; `SENTINEL-NETID-01` présent dans §6.3 ligne 194 avec statut non commencé / implémentation non autorisée.
- `docs/IMPLEMENTATION-TRACKING.md` : état général courant déclare HEAD `163a73c`; ticket présent lignes 617–666 avec décisions et critères conformes à la mission.
- Audit parent `TOOL-01-PRIVILEGE-LAUNCH-AUDIT.md` : daté 2026-11-26, annonce READ-ONLY; 670 lignes selon en-tête de l'addendum.
- Addendum `TOOL-01-NETWORK-ID-STABILITY-ADDENDUM.md` : daté 2026-11-26, investigation READ-ONLY; rapporte HEAD `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`.
- Ticket : contenu réel des règles dans `docs/IMPLEMENTATION-TRACKING.md:617–666`, relu ci-dessus; règles propriétaire D1–D5 confirmées par la mission présente.
- État Git vérifié : branche `a4-arena`, HEAD `163a73ceb9d20bc295b1f7f4a27169c0081ea7a3`, index vide; modifications préexistantes `docs/IMPLEMENTATION-TRACKING.md`, `docs/MASTER-REFERENCE.md`, non suivis préexistants sous `agent-exchange/`, stash `stash@{0}` intact. Aucun de ces éléments n'a été nettoyé ni remplacé.
- SHA-256 des rapports Arena observés pendant cette mission : parent `0b2247034e55d1920765000b1d3885fb9cc19e853e7240317e6ad9ffc0cb71d8`; addendum `9212cb784ef04bbb4b73dfddf6966e1e596c26c70e818a0f4001512e48b272e5`.

---

## 1. Résumé exécutif

**[F] Le constat Arena est reproduit par lecture du code :** `detect_network_identity()` renvoie `gateway_mac=""` si la résolution ARP ne fournit pas une MAC fiable (`sentinel/baseline.py:165–188, 348–375`). `compute_network_id()` inclut littéralement ce champ dans SHA-256 (`baseline.py:58–79`). Le triplet connu et celui sans MAC produisent donc des IDs différents. Les tests actuels l'attestent (`tests/test_sentinel_baseline.py:194–202, 362–365`).

**[F] Le défaut opérationnel ne se limite pas à un second fichier.** `start()` calcule d'abord l'ID, prend un verrou indexé sur celui-ci, initialise sa DB et crée une session; l'identité incomplète poursuit son chemin avec avertissement seulement (`sentinel/sentinel_manager.py:138–166`). Le contrôle de conflit parcourt uniquement la DB déterminée par l'ID courant (`core/database.py:1833–1854`), donc ne voit pas une baseline d'une autre DB. Baseline, événements, état, contrôle et verrou sont tous cloisonnés par `network_id`.

**[P] Recommandation principale : approche hybride A+C, sans changer la formule d'ID.** (1) Pour MAC fiable et déjà connue, conserver l'ID historique calculé depuis le triplet exact. (2) Pour MAC inconnue, ne jamais hacher le vide et créer une baseline automatiquement. Résoudre en lecture seule les DB Sentinel existantes; ne réutiliser une identité connue que sur un ensemble de preuves suffisamment fort et univoque. Si preuve insuffisante ou candidats multiples, rester UNKNOWN et ne créer ni DB, ni baseline, ni session/owner Sentinel. (3) Si une observation fiable confirme une MAC connue nouvelle, traiter CHANGED et permettre une nouvelle identité/DB, sans toucher l'ancienne.

**Limite essentielle :** les bases existantes ne conservent généralement que CIDR, gateway IP et gateway MAC (baseline et `sentinel_state`); elles ne stockent pas d'interface / source de route ni de provenance ARP. Le couple CIDR+gateway IP, même unique parmi les fichiers trouvés, n'est pas une preuve universelle de réseau physique identique (labos/VPN/VM peuvent réutiliser les mêmes valeurs). Par conséquent, une réutilisation systématique sur simple CIDR+IP ne satisfait pas D2/H. Si aucune preuve supplémentaire fiable n'est disponible, le comportement correct est UNKNOWN + report/différé, pas un rattachement conjectural. Un mécanisme de preuve/persistance supplémentaire nécessiterait un contrat à décider ; aucun champ ni migration n'est arrêté ici.

---

## 2. Audit du comportement actuel

### 2.1 Calcul et collecte de l'identité

| Élément | Implémentation vérifiée | Effet / limite |
|---|---|---|
| `NetworkIdentity` | `sentinel/baseline.py:116–137` : dataclass gelé `(target_network, gateway_ip, gateway_mac)` ; MAC vide est valeur réelle, pas wildcard. | Comparaisons exactes. |
| `detect_network_identity()` | `baseline.py:165–188` appelle `_get_gateway_ip()`, puis `_get_arp_mac()` si IP non vide ; sinon champs vides. | Retourne un triplet mais aucun état/confiance/motif de résolution. |
| `_get_gateway_ip()` | `baseline.py:191–301` : `ip route show <CIDR>`; route `via` directe; pour route connectée, fallback default route restreint par interface, IP dans CIDR et source locale; si aucune route cible, route par défaut. Exceptions absorbées en `""`. | Route absente/erreur/ambiguïté confluent en même valeur vide. Une sortie route peut être consommée sans contrôle explicite de `returncode`. |
| `_arp_tool_macs()` | `baseline.py:308–327` : `arp -n <IP>`; `None` si OSError/subprocess error ou code non nul; extrait MAC valides exactes. | Erreur d'outil déclenche fallback `ip neigh`; code non nul n'est pas distingué entre absence, permission et erreur. |
| `_ip_neigh_macs()` | `baseline.py:330–345` : `ip -4 neigh show to <IP>` via parseur partagé; filtre `FAILED`, `INCOMPLETE`. | Erreur/outillage renvoie `None`; les autres résultats sont agrégés. |
| `_get_arp_mac()` | `baseline.py:348–375` : utilise `ip neigh` seulement si `arp` est absent/inutilisable. MAC contradictoires → `""`; entrée absente/non fiable → `""`; aucun outil → `""`. | Pas de sonde réseau active; les raisons distinctes sont uniquement des messages d'affichage, perdues dans le retour string. Si `arp` sort correctement sans entrée, `ip neigh` n'est pas consulté. |
| `compute_network_id()` | `baseline.py:58–79` : `SHA256(f"CIDR|gateway_ip|gateway_mac".lower())[:12]`. | 12 hex (48 bits), format déterministe existant; pas de canonicalisation CIDR. Inclure `""` garantit un ID distinct de MAC connue. |

### 2.2 Démarrage, bases et baselines

- **[F] `sentinel/sentinel_manager.py:138–166`** : `start()` détecte l'identité et calcule l'ID avant verrou / DB; avertit seulement si gateway IP vide (`145–149`), puis prend `network_lock(network_id)`, réserve `run_session_id`, appelle `init_sentinel_db(network_id)`, enregistre owner/session et poursuit.
- **[F] `sentinel_manager.py:221–263`** : `_start_owned()` vérifie le conflit seulement après initialisation de la DB. Si `sentinel_has_conflicting_baseline()` répond oui, demande confirmation avant apprentissage; sinon baseline absente entraîne la confirmation ordinaire puis `learn_baseline()`. Une DB neuve avec l'ID issu de MAC vide apparaît sans conflit, puisqu'aucune recherche globale n'a lieu.
- **[F] `baseline.py:382–437`**, `core/database.py:1403–1423, 1477–1489` : baseline vérifiée/chargée dans une seule DB, avec égalité exacte sur les trois champs. MAC vide n'est pas wildcard.
- **[F] `baseline.py:565–716`, `core/database.py:1528–1608`** : apprentissage écrit baseline et événement d'initialisation atomiquement dans la DB sous l'ID reçu. Le mécanisme de baseline partielle (`deferred_ips`) porte sur l'observation TCP des hôtes, pas sur l'incertitude d'identité réseau.
- **[F] `core/database.py:1222–1249, 1312–1359`** : `get_sentinel_db_path()` construit `~/.netlab/sentinel/<id>.db` et crée le répertoire; `init_sentinel_db()` crée tables si absentes. `network_id` est aussi clé primaire dans `sentinel_state`; `events`, assets et baseline sont dans la même base.
- **[F] `sentinel_has_conflicting_baseline()` (`database.py:1833–1854`)** : commentaire dit explicitement qu'il cherche dans la DB courante, mais la fonction crée/ouvre cette DB et renvoie `False` sur exception. Pas de lookup inter-DB; elle ne peut donc ni prévenir l'ID fragmenté ni établir un conflit global.
- **[F] Aucun cache applicatif de l'identité réseau n'a été trouvé.** Les seules sources sont la table de routage et le cache voisinage OS à chaque démarrage. Les IDs existants sont énumérés par fichiers `.db` (`database.py:1814–1830`).

### 2.3 Événements, état et autres consommateurs

| Consommateur | Références | Conséquence d'un ID fragmenté |
|---|---|---|
| Verrou, owner, stop | `sentinel/lifecycle.py:164–198, 212–231, 234–265`; début dans `sentinel_manager.py:151–166` | Deux IDs donnent deux chemins de verrou/contrôle; plusieurs instances pour même réseau physique sont possibles. Stop par session balaie les DB et rejette seulement les matches de plusieurs IDs. |
| Baseline et transitions | `sentinel_manager.py:264–298, 322–403, 716–840`; `baseline.py` | Baseline vide ou neuve, état transition reconstruit seulement depuis événements de cette DB. |
| Status | `sentinel_manager.py:863–984`; `database.py:1814–1830` | Plusieurs fichiers entraînent « Multiple Sentinel networks » sans `--network`; status cible chaque DB séparément. |
| Events / état / quota | `core/database.py:1663+, 1726–1800`; `sentinel/alerting.py` | Compteurs, historique et état ne traversent pas les DB. L'ancienne base reste intacte mais non visible par défaut. |
| Consultation Findings Sentinel | `database.py:2241–2264` | Résolution session→réseau retourne le premier match en ordre de liste; documentée comme dépendante de l'ordre si une session apparaît dans plusieurs DB. |
| Rapport Sentinel | `cli.py` commande report et fonctions snapshot, `core/database.py:2071–2106` | Exporte le snapshot d'une seule DB explicitement sélectionnée. |
| Monitor MAC des hôtes | `sentinel/monitor.py:185–220, 352–357` | ARP actif/lecture pour MAC des hôtes; ce n'est pas une résolution du MAC de la passerelle et ne valide pas l'identité réseau. |

**Contrat à préserver :** `session_id` (session run/Findings) ≠ `network_id` (DB Sentinel persistante), `docs/MASTER-REFERENCE.md:52–59`. Ne pas modifier l'identité du scanner.

---

## 3. Cartographie synthétique

```text
--target (CIDR brut)
    └─ detect_network_identity()                 [baseline.py:165]
       ├─ _get_gateway_ip()                      [baseline.py:191]
       └─ _get_arp_mac() → cache arp / ip neigh  [baseline.py:348]
    └─ compute_network_id(triplet)                [baseline.py:58]
       └─ start() → network_lock(id)              [manager.py:138–166; lifecycle.py:164–198]
          ├─ init_sentinel_db(id)                  [database.py:1312]
          ├─ conflict check (current DB only)       [manager.py:221; database.py:1833]
          ├─ baseline_exists/get_baseline(id, tuple)[baseline.py:382–437]
          ├─ learn + events/state                   [baseline.py:565–716; database.py]
          └─ loop/status/stop/report by id          [manager.py; lifecycle.py]
```

L'identifiant est une **clé d'adressage**, un verrou de concurrence, une clé de state et la frontière d'historique; ce n'est pas qu'un libellé corrigeable à l'affichage. Toute résolution doit précéder la création de DB, réservation de session, owner et verrou « choisi »; sinon un UNKNOWN peut déjà produire des écritures ou un contrôle sous une mauvaise clé.

---

## 4. Analyse des scénarios

| Scénario | État et décision proposée [P] | Persistance / garde-fou |
|---|---|---|
| **A. Première observation, MAC connue** | KNOWN si route et MAC sont valides et non contradictoires. Calcul de l'ID historique depuis le triplet actuel. | Créer / apprendre selon le flux existant après consentement; baseline et event atomiques comme aujourd'hui. |
| **B. Même réseau, MAC temporairement absente** | UNKNOWN initialement; rechercher en lecture seule des identités connues candidates. Réutiliser uniquement si preuve distincte et univoque suffisante; simple « candidat unique CIDR+IP » n'est pas garantie universelle. Sinon différer, sans créer baseline/DB. | Ne jamais calculer/ouvrir l'ID du triplet vide pour démarrer une nouvelle identité. Ne pas prendre « dernier ID ». Ne pas écrire l'ancienne MAC comme si elle venait d'être observée : différencier observation courante et identité résolue. |
| **C. Première observation sans MAC** | UNKNOWN; différer l'apprentissage réseau jusqu'à obtenir preuve (par exemple résoudre la MAC avec consentement explicite puis recommencer). Ne pas créer silencieusement identité partielle. | Pas de fichier `<hash-du-vide>.db`, pas de baseline, pas d'owner/lock/session Sentinel. Message utilisateur clair : identité insuffisamment établie; aucune baseline n'a été créée; vérifier route/ARP et relancer. Un éventuel essai ARP actif est une action réseau et requiert conception/consentement séparés. |
| **D. Plusieurs identités candidates** | UNKNOWN, même si une candidate est plus récente ou « favorite ». Présenter éventuellement des IDs masqués/éléments discriminants, sans choisir. | Aucune modification/écriture dans aucune DB candidate; pas de nouvelle DB/baseline; conserver l'historique. |
| **E. MAC retrouvée** | KNOWN dès qu'une MAC actuelle valide est obtenue et correspond exactement au triplet historique (en respectant le CIDR tel quel). | Même `network_id` legacy; réutiliser baseline et événements existants; aucun alias ni migration. Si la résolution reste contradictoire, ne pas considérer la MAC « retrouvée ». |
| **F. MAC différente** | Une différence unique de cache ARP n'est pas une preuve CHANGED. État UNKNOWN / candidat de changement jusqu'à confirmation fiable. Piste de preuve : observation fraîche et validée (idéalement interrogation ciblée avec réponse), répétition cohérente, même contexte de route/interface, absence de contradiction. Une IP de gateway nouvellement sélectionnée par route doit aussi être validée. Le propriétaire doit fixer le seuil et autoriser action active éventuelle. | Après CHANGED établi, calculer un nouvel ID avec l'algorithme conservé; nouveau fichier seulement après consentement/apprentissage. Ancienne DB/baseline/events inchangés. Pas de réécriture ni migration. |
| **G. Cache vide / erreurs ARP** | Absence d'entrée, outil manquant, permission, échec commande, états FAILED/INCOMPLETE et entrées contradictoires sont tous « pas de preuve de MAC », jamais CHANGED. Aujourd'hui plusieurs causes s'effondrent en `""`; une représentation de résultat riche/confiance serait à concevoir. | Conserver le diagnostic de cause pour l'UX/log, mais ne pas l'utiliser comme identité. Si une seule source renvoie des MAC contradictoires, UNKNOWN; ne pas retenir arbitrairement la source qui paraît préférable. |
| **H. Plusieurs réseaux connus** | Comparer des tuples complets et le contexte local, jamais une seule MAC, CIDR ou IP. CIDR privés identiques et gateway IP communes sont fréquents; route, interface, source, VPN/namespace peuvent différer ou évoluer. Si les métadonnées connues ne permettent pas d'exclure collision, UNKNOWN. | Énumérer toutes les DB sans en créer; candidat doit provenir de données cohérentes baseline/state. Détecter plusieurs correspondances et arrêter avant sélection. Hash tronqué 48 bits implique aussi risque théorique de collision, faible mais non nul. |

### Distinction des issues ARP (état actuel vs besoin de conception)

- **Absence d'entrée / cache vide :** `_get_arp_mac()` produit un avertissement et `""`; le système ne sait pas si cache froid ou voisin absent.
- **Outil absent :** subprocess lève `OSError`; le helper tente l'autre outil; si les deux échouent, retour `""`. L'exception ne devient pas un statut conservé.
- **Permission insuffisante :** pas de branche dédiée dans les helpers : un `PermissionError` est capturé comme `OSError` et traité comme outil inutilisable / fallback. On ne distingue pas ce cas d'autres échecs.
- **Commande renvoie code non nul :** `None` pour `_arp_tool_macs` / `_ip_neigh_macs`; l'autre chemin est essayé, sans différencier absence autorisée, permission, commande invalide.
- **Réponse contradictoire :** plus d'une MAC unique pour l'IP retourne `""` avec avertissement. Ce cas est explicitement testé (`tests/test_sentinel_baseline_reliability.py:472–490`).
- **État `FAILED`/`INCOMPLETE` ou entrée non fiable :** filtrage dans `_ip_neigh_macs`; aucune conclusion de changement.
- **Changement réellement confirmé :** non représenté par le contrat de `_get_arp_mac()`. Le contrôle existant « MAC différente » (`monitor.py:207–221`) concerne l'adresse MAC d'un hôte baseline, pas le MAC de gateway au démarrage. Aucun détecteur/état CHANGED de gateway n'existe.

### Limitation du modèle pour `gateway_ip=""`

La même précaution s'applique à l'absence d'IP de passerelle : route absente, erreur et ambiguïté peuvent donner `gateway_ip=""` (`baseline.py:191–247, 257–301`). Une conception qui ne traite que MAC connue/vide laisserait un autre chemin de fragmentation; l'identité complète est UNKNOWN si les attributs discriminants requis manquent. Les causes d'échec de route sont aujourd'hui aussi agrégées par `except Exception: return ""`.

---

## 5. Comparatif des solutions architecturales

| Critère | Option A — Réutilisation prudente | Option B — séparer identité réseau / observation gateway | Option C — identité provisoire / UNKNOWN |
|---|---|---|---|
| **Principe** | Garder ID/hash et bases; recherche en lecture seule de candidate existante compatible; rattacher si correspondance robuste et unique. | Définir un identifiant stable hors MAC, enregistrer MAC comme observation variable et changement séparément. | N'écrire aucune identité/baseline tant que preuve réseau insuffisante; retenter/attendre. Peut être combinée à A quand preuve de continuité disponible. |
| **Fiabilité** | Bonne seulement si les attributs candidats discriminent réellement le réseau; CIDR+gateway IP seuls sont souvent insuffisants. | Potentiellement bonne si l'identité stable inclut un discriminant réel; éviter la MAC éphémère. Sinon risque de fusion. | Très sûre contre association fausse et fragmentation par MAC manquante; peut réduire disponibilité/usabilité. |
| **Ambiguïtés** | Nulle si critères forts testés; élevée si « candidate unique dans les DB présentes » est traitée comme preuve absolue. | Ambiguïté déportée vers définition de l'identifiant stable. | Explicite et non destructive : reste UNKNOWN. |
| **Collisions** | Ne crée pas de collision de hash nouvelle; mais peut faussement rattacher deux réseaux si signature de recherche trop large. | Dépend de tuple stable choisi; retirer MAC et n'avoir CIDR+gateway IP peut fusionner des réseaux isolés identiques. | Aucune association automatique tant qu'incertitude subsiste; l'ID historique reste intact. |
| **Compatibilité DB existantes** | Forte si on calcule l'ancien hash sur les champs connus et ouvre uniquement DB existante en read-only. | Faible à moyenne : le hash change, IDs/fichiers/verrous/Findings indirectement associés ne s'alignent plus. |
| **Historique** | Préserve les DB historiques; si ambigu, aucune écriture. | Risque de diviser/fusionner; réparer exigerait alias/migration, exclus sans décision. | Préserve intégralement l'ancien historique; aucune base transitoire à créer. |
| **Migration** | Aucune si l'ID legacy est réutilisé et aucune consolidation physique n'est faite. | Généralement migration ou alias/lookup d'identité, non décidé et probablement nécessaire. | Aucune. |
| **Complexité** | Moyenne/haute : énumération de DB en lecture seule, parsing historique, conditions concurrentes, tests inter-DB. | Haute : nouveau contrat, clé stable, observation, transition, compatibilité des consommateurs et reporting. | Faible à moyenne : refuser/différer tôt; reste le message/relance et la collecte ultérieure. |
| **Comportement utilisateur** | Continuité transparente si correspondance certaine; autrement choix/différé explicite. | Potentiellement transparent après changement de contrat, mais explication de l'observation distincte de l'identité. | Message « réseau pas suffisamment identifié; aucune baseline créée; relancez après disponibilité », moins fluide. |
| **Risque de violer D2** | Moyen si recherche s'appuie uniquement sur CIDR+gateway IP; faible si preuve fraîche fiable. | Moyen/haut sans bon discriminant stable. | Faible; mieux respecte D2/D3 par défaut. |

**Conclusion comparative [P] :** Option B ne doit pas être choisie pour la facilité d'un hash sans MAC. Elle change la sémantique et le format opérationnel de l'identité, sans preuve que CIDR+IP soit unique. Option A donne la meilleure continuité legacy, mais seulement avec une preuve candidate admissible que les données actuelles peuvent ne pas contenir. Option C est le fallback sûr obligatoire quand A n'arrive pas à prouver.

---

## 6. Architecture cible recommandée (proposition)

### 6.1 Résolution en amont avant toute écriture

**[P]** Ajouter conceptuellement une étape pure de résolution avant `network_lock`, `get_sentinel_db_path`, `init_sentinel_db`, réservation de session, création de session, Owner ou apprentissage. Elle prendrait au minimum : résultat de route, observation ARP typée, et inventaire read-only de DB existantes. Résultat conceptuel :

- **KNOWN(existing ID, exact identity, evidence)** : identité connue/prouvée; conserve l'ID historique correspondant.
- **KNOWN(new exact identity, evidence)** : première identité fiable; ID calculé selon formule existante.
- **UNKNOWN(reason, candidates)** : insuffisance/ambiguïté; résultat non utilisable comme `network_id`, aucune persistence Sentinel.
- **CHANGED(previous identity, current identity, evidence)** : preuve suffisante d'un changement; ID existant calculé depuis nouveau triplet valide, nouvelle base possible après flux utilisateur.

Cette proposition n'impose aucun nom de classe/enum/champ. Éviter une valeur `network_id` synthétique ou un hash du vide pour UNKNOWN : l'absence de clé doit être représentée par absence de résolution (type/result), pas par un identifiant de stockage temporaire.

### 6.2 Signatures de preuve

**[P] Ordre d'évidence à évaluer, sans considérer de signal isolé comme preuve automatique :**

1. Triplet exact actuel avec route sans ambiguïté et MAC fiable observée : KNOWN si l'historique existe, initial KNOWN sinon.
2. MAC indisponible, mais candidat historique corroboré par attributs locaux fiables et contemporains (ex. CIDR normalisé? interface/source route, route selected, autres contexte d'identité approuvé) ET unique : réutilisation A possible. Ces attributs ne sont actuellement pas persistés dans les DB, ne sont donc pas disponibles pour les anciennes DB par défaut.
3. Candidate unique seulement par `(target_network, gateway_ip)` ou CIDR seul : **insuffisant par défaut** sous D2, car réseaux isolés/VPN peuvent partager plages et IP. Le propriétaire peut autoriser un modèle de confiance plus faible, mais il doit être explicite et tester collision/contexte.
4. Plusieurs candidates, routes multiples, MAC contradictoires, données DB incohérentes ou erreurs de lecture : UNKNOWN, pas CHANGED.
5. Nouvelle MAC : ne suffit pas si issue d'une entrée ARP unique mais potentiellement stale/spoofée. Une politique CHANGED doit exiger une observation considérée fiable (fraîcheur, provenance, répétition, interface/contexte, éventuelle vérification active et consentement); les seuils concrets restent décision propriétaire.

Une identité inconnue ne doit pas être « sauvée » par choix du dernier réseau actif, de la seule DB récemment modifiée, de l'ordre `list_sentinel_network_ids()`, ou d'un fallback silencieux.

### 6.3 UX / flux

- **[P] UNKNOWN initial ou ambigu :** interrompre `sentinel start` proprement avant DB/session/owner/lock, message indiquant la catégorie (route inconnue / ARP absent / outil ou permission / contradictoire / plusieurs candidats), que l'identité et la baseline n'ont pas été créées, et une action sûre (« vérifier/connecter puis relancer »). Ne pas faire passer ce cas comme session Sentinel créée/échouée dans une nouvelle DB.
- **[P] UNKNOWN mais candidat(s) :** présenter une indication non autoritative (CIDR/IP, identifiants masqués optionnels) et dire qu'aucun n'a été choisi. Si produit veut une sélection manuelle, il faut concevoir explicitement la validation de l'utilisateur et lier la sélection au réseau courant; D2 n'est pas satisfaite par une simple liste seule.
- **[P] Première MAC fiable :** conserver la confirmation existante avant scan actif. Si utilisateur refuse, aucune baseline; le comportement courant init DB/session avant confirmation pourrait déjà créer artefacts vides; traitement de ces artefacts et politique exacte d'écriture à clarifier pour satisfaire absence automatique.
- **[P] CHANGED :** afficher les anciennes et nouvelles observations/proof, expliquer que nouvelle baseline distincte va être créée et que l'ancienne reste intacte; respecter le consentement de scan baseline existant. Pas de réapprentissage destructif de l'ancienne identité.
- Une commande d'attente, un retry ARP actif ou un nouvel indicateur CLI ne sont pas décidés; aucune action réseau nouvelle ne doit être ajoutée implicitement.

### 6.4 Pourquoi préserver le hash

La formule actuelle est le moyen d'ouvrir les DB existantes pour une identité exacte. La conserver sur les identités KNOWN/CHANGED évite de changer le format de `network_id` et de renommer/migrer les DB. Pour MAC absente, ne pas invoquer l'ancien `compute_network_id` sur le triplet incomplet dans un chemin de démarrage créateur. Une recherche legacy s'effectue sur les IDs déjà connus et les métadonnées internes, read-only. Risque de collision SHA tronqué 48 bits est faible mais implique, en principe, validation que DB candidate contient réellement le tuple attendu; ce contrôle doit se faire avant d'utiliser ID.

---

## 7. Contrats concernés

| Contrat existant | Implication probable de conception |
|---|---|
| `NetworkIdentity` / `detect_network_identity(target)->NetworkIdentity` (`baseline.py:116–188`) | String retour seul perd la cause/fiabilité ARP et route. Une résolution riche (résultat typé ou identité + outcome) serait utile; design exact, API publique et nom non décidés. Attention callers tests/fakes. |
| `compute_network_id(identity)->str` (`baseline.py:58–79`) | Garder formule pour identité exacte; définir précondition identité stable et ne pas l'appeler pour UNKNOWN. Pas besoin de changer le format démontré à ce stade. |
| `baseline_exists/get_baseline` + DB exact tuple (`baseline.py:382–437; database.py:1403–1489`) | Conserver leur exactitude et leur cloisonnement. Pour réutilisation, résoudre un tuple historique complet AVANT d'appeler ces API, plutôt que rendre MAC vide wildcard. |
| `sentinel_has_conflicting_baseline(id,...)` (`database.py:1833–1854`) | Contrat actuel n'est pas global et ouvre/peut créer DB, silencieux sur erreur. Un diagnostic inter-DB pour le résolveur devrait être séparé, read-only, n'ouvrant que fichiers existants; erreurs de lecture doivent rendre UNKNOWN, jamais « pas de conflit ». |
| `get_sentinel_db_path` / `init_sentinel_db` (`database.py:1222–1359`) | Ne pas appeler avant résolution KNOWN/CHANGED. Leur usage peut créer répertoire/DB et init DDL. Ajouter un helper de lecture de manifestes/DB potentiels requiert contrat read-only distinct. |
| `sentinel_update_state` (`database.py:1726–1784`) | Enregistre triplet dans `sentinel_state`, y compris chaînes vides; `COALESCE` n'écrase pas par `None` mais chaîne vide l'écrit. Inconnue ne doit pas être enregistrée comme observation connue. |
| `network_lock` et `Owner` (`lifecycle.py:164–243`) | Clés par ID. Résolution avant lock; une revalidation sous coordination peut être nécessaire pour course multi-processus. Lock global de résolution inter-réseau non existant; une conception de concurrence est requise avant implémentation. |
| Baseline, events, session run (`baseline.py:565–716`, DB) | DB est append/persistance isolée par ID. Ajouter une observation de gateway dans events peut aider les réseaux futurs mais n'est pas retroactif et ne donne pas de colonne de lookup historique des DB legacy sans scan sûr. |
| `status`, `stop`, report, `sentinel_find_network_for_session` | Garder explicite la sélection d'ID. Pas d'alias automatisé pour merger deux DB; `find_network_for_session` actuel « first match » doit être considérée comme risque/limitation, à traiter seulement si conception de continuité le requiert et avec périmètre validé. |
| `session_id` scanner / rapports | Exclu : aucun changement. Sentinel run-session peut garder sa fonction actuelle de session owner. |

Aucun contrat de champ SQLite, schéma ou migration n'est proposé comme déjà décidé.

---

## 8. Politique de persistance proposée

1. **Lecture avant écriture.** Résolution et inventaire candidate sont read-only; aucun `get_sentinel_db_path()` ou `init_sentinel_db()` avec un ID spéculatif.
2. **KNOWN existant.** Reprendre l'ID legacy dérivé de l'identité exacte et ouvrir sa DB; baseline/events/history ne sont ni copiés ni reconstruits. Écrire l'état courant seulement après confirmation de la nature de l'observation et dans les limites des fonctions existantes.
3. **KNOWN première observation.** Utiliser le hash exact actuel; demander confirmation avant scan actif. L'implémentation devra déterminer si créer une DB/session vide avant le consentement respecte le ticket; préférable de déplacer la résolution/consentement avant DDL/owner/session, mais ce changement de flux doit être conçu.
4. **UNKNOWN.** Aucune DB Sentinel nouvelle, baseline, event, `sentinel_state`, lock persistant, session de run/owner. Les diagnostics transitoires ne sont pas mis dans une DB d'identité inconnue. Ne pas créer un fichier provisoire qui s'ajouterait au `list_sentinel_network_ids()`.
5. **CHANGED établi.** Le nouvel ID exact peut adresser une DB nouvelle après information et consentement. Ne modifier aucune ligne/fichier de l'ancien ID; ne supprimer, renommer, fusionner, aliaser ou migrer aucune donnée.
6. **Détection d'anciennes DB candidates.** Utiliser seulement `*.db` déjà présents; ouverture `mode=ro`, `query_only`, sans WAL/DDL et sans création de fichiers. Le helper `_sentinel_read_snapshot()` est une piste existante (`database.py:2071–2106`), mais d'autres helpers d'inspection doivent éviter `get_sentinel_db_path()` puisqu'il crée le dossier. Ouvrir les chemins listés avec contrôle sécurité; considérer les DB corrompues/inaccessibles comme candidats inconnus et ne pas les ignorer silencieusement.
7. **Aucune migration SQLite.** Aucun schéma ajouté, aucune donnée existante modifiée par le résolveur; observation persistante future est question séparée. Éviter aussi de « réparer » automatiquement les bases historiques MAC vide : elles peuvent être réellement acquises sur réseau dont la MAC était inconnue et ne doivent pas être promues sans preuve.

---

## 9. Matrice de tests de régression à concevoir

Tous les tests futurs doivent utiliser un `HOME` isolé temporaire et des DB sentinelles fixtures dédiées; pas de données utilisateur/réseau réel. Ici aucun test n'a été exécuté.

| # / sujet | Préconditions & entrées | Comportement attendu | Assertions persistence / consommateurs |
|---|---|---|---|
| 1. MAC connue | Pas d'ID préexistant; route non ambiguë et MAC valide | KNOWN initial; ID exact legacy calculé | Une DB seulement après autorisation/apprentissage; baseline + initialization event atomiques; state tuple complet. |
| 2. MAC absente après identité connue | Baseline existante avec tuple complet; même contexte discriminant validé; ARP no-entry | Réutiliser ancien ID uniquement si confiance/unicité prouvée; sinon test doit attendre UNKNOWN | Cas connu : aucun nouvel ID/DB; même baseline/events; aucune nouvelle baseline. Cas preuve absente : pas d'écriture. |
| 3. Première observation sans MAC | Aucune candidate; `gateway_mac=""` | UNKNOWN + message d'action sûre; ne pas faire hash ID démarrage | Aucun `*.db`, aucune table, baseline/event/state/control/session/owner/lock durable. |
| 4. Cache ARP vide | Route connue, `arp` code 0/no entry, ou `ip neigh` vide | UNKNOWN ou A résolue seulement via preuve externe fiable; vide ≠ CHANGED | Aucun second ID; état DB inchangé si UNKNOWN. |
| 5. Outil ARP absent | `arp` OSError et `ip` fallback missing | outcome UNKNOWN avec cause diagnostic « outil absent » | Pas de DB/ baseline; pas d'exception transformée en MAC alternative ou CHANGED. |
| 6. Permission erreur | Outils renvoient PermissionError / EPERM | UNKNOWN avec cause permission, pas changement | Pas de DB/baseline; le diagnostic est conservé en mémoire/UX seulement sauf décision de log. |
| 7. ARP contradictoire | Plusieurs MAC mêmes IP, interfaces distinctes | UNKNOWN; aucune sélection lexicographique (`sorted`) comme choix d'identité | Pas de nouvel ID; DB candidates intactes; aucun state update. |
| 8. Plusieurs candidats | Deux DB existantes matchent faible clé (CIDR/IP) | UNKNOWN et ensemble de candidats, pas priorité au dernier/ordre filesystem | Hashes/fichiers/rows des deux DB inchangés; no third DB, no baseline. |
| 9. MAC retrouvée | DB legacy exacte existe; nouvelle observation donne même MAC valide | KNOWN, retourne ID original | Une DB; baseline/events relus tels quels; pas de migration/duplicata. |
| 10. Changement réel gateway | Ancienne identité puis nouvelle observation fiable selon seuil approuvé | CHANGED; nouveau ID autorisé avec consentement baseline | Ancienne DB bitwise/logiquement inchangée; DB nouvelle contient nouveau tuple; pas transfert de events/baseline. Inclure seule IP changée et seule MAC changée si politiques distinctes. |
| 11. Ancienne base conservée | Capturer DB ancienne avant/après changement confirmé | Nouvelle identité ne touche pas l'ancienne | Même bytes/hash/row count du fichier et sidecars après fermeture propre; ancienne baseline/events toujours lisibles sous ancien ID. |
| 12. Pas de seconde DB injustifiée | Séquence connue → ARP vide → MAC retrouvée | Au plus ancienne DB (tant que UNKNOWN; puis même ID) | `list_sentinel_network_ids()` ne gagne pas un ID transitoire; status ne devient pas ambigu à cause de cette séquence. |
| 13. Réseaux similaires | DBs: mêmes CIDR, même gateway IP, MACs distinctes; ou cidrs privés équivalents mais textuellement distincts; interfaces/routes différentes | Pas de mélange; ambiguïté demeure UNKNOWN si preuve ne les départage | Aucun candidate baseline/events lu ou associé incorrectement; exact ID/hash préservé. |
| 14. Tous consommateurs Monitor | Simuler IDs et résoudre KNOWN/UNKNOWN/CHANGED via `start`, lock, Owner/stop, status, monitor loop, report, session→network | Même resolved ID est transmis partout; UNKNOWN arrête avant créations; CHANGED ouvre seulement nouvel ID | Lock/owner/state/events/baseline concordent; `status --network` et stop ciblent bon réseau; aucune association `session_id` du scanner. |
| 15. Erreur DB candidate | Un fichier `.db` illisible / schéma ancien/incomplet au milieu de DB candidates | UNKNOWN, pas « candidat absent » | Ne pas ignorer silencieusement et créer baseline neuve; fichier existant inchangé. |
| 16. Course deux starts | Deux processus résolvent en parallèle MAC absente / candidats | Ne pas laisser une course sélectionner ou créer deux IDs; sérialisation/protocole à définir | Un seul résultat ou les deux UNKNOWN; aucun deuxième lock/DB pour même identité incertaine. |
| 17. Gateway IP vide/route fail | Route `ip route` échoue, cible directement connectée sans gateway, route ambiguous | UNKNOWN sauf mode d'identité sans passerelle explicitement approuvé | Pas de DB issue de `CIDR||`; route absence ≠ changement; ancienne DB intacte. |
| 18. Hash collision defensive | IDs hash truncation collident simulés/mocked ou DB dont metadata tuple diffère | Résolution doit vérifier tuple attendu; pas consommer base étrangère | No baseline overwrite / no event append dans DB incompatible. |

### Tests existants à adapter

- `tests/test_sentinel_baseline.py:362–365`, `test_empty_mac_produces_different_id_from_known_mac` : le test de primitive `compute_network_id()` peut continuer à documenter la mathématique legacy (MAC vide hachée différemment) si la fonction reste pure. Il ne doit plus être présenté comme comportement attendu du **résolveur de démarrage**. Ajouter un test de service de résolution garantissant qu'UNKNOWN ne calcule/utilise pas cet ID ni ne crée DB.
- `tests/test_sentinel_baseline.py:194–202`, exact-match baseline `""` ≠ known MAC : garder l'invariant SQL bas niveau pour éviter que vide devienne wildcard. Le nouveau code doit résoudre le tuple exact avant `get_baseline`; changer ces tests pour wildcard serait une régression/conflit D2.
- `tests/test_sentinel_baseline.py:240–243` (get_baseline inconnu MAC), `test_empty_gateway_values_are_a_valid_identity` (`tests/test_sentinel_baseline_reliability.py:776–785`): préciser si ces tests testent API persistence directe legacy ou flux utilisateur. Ils peuvent rester tests bas niveau de compatibilité, mais le flux `start` doit refuser une identité UNKNOWN nouvelle.
- `tests/test_sentinel_baseline.py:98–104` `test_unavailable_route_keeps_gateway_unknown`; conserver le contrat d'observation basse couche mais ajouter assertions que resolver/start ne démarre pas en écrivant une identité partielle.
- `tests/test_sentinel_baseline_reliability.py:472–490`: conserver le cas ARP contradictoire→UNKNOWN; enrichir l'issue typée pour distinguer cause et empêcher DB de démarrage.
- `tests/test_sentinel_lifecycle.py`: compléter les tests start/ID, notamment assertions pré-session/absence de DB (patterns de tests 243 et 818+) et test de deux starts successifs cache vide/peuplé; vérifier locks et status.
- `tests/test_sentinel_manager.py` : tests `_start_owned` et baselines exactes sont utiles pour flux connu; ajouter résolution pré-DB et empêcher question de nouvelle baseline quand identité UNKNOWN/ambiguë.
- `tests/test_database_paths.py`, tests persistence/finding-list : ajouter lecture candidate réellement read-only, aucune création WAL/SHM (SQLite WAL ro peut créer sidecars dans d'autres patterns, voir tracking), DB corrompue = résolution UNKNOWN, pas de changement de contenu.

---

## 10. Risques et limitations

1. **Sous-détermination fondamentale avec les données historiques.** Les DB legacy n'ont pas forcément d'identifiant physique distinctif au-delà CIDR/IP/MAC, ni provenance/horodatage de l'observation gateway. Un candidat unique connu dans le répertoire ne démontre pas que réseau courant est ce réseau; l'utilisateur peut disposer de labos multiples, VPN ou namespaces. Le choix conservateur peut donc légitimement bloquer un démarrage hors ligne/ARP froid.
2. **La représentation string agrège les causes.** Actuellement `""` recouvre entrée absente, outils indisponibles, erreur, contradictoire et gateway IP absente; un résultat typé pourrait être utile mais change API/callers.
3. **ARP n'est pas une preuve cryptographique.** Cache stale, proxy ARP, spoofing, gratuitous ARP, multi-interface/VRRP et races peuvent exposer des MAC différentes; un seuil de confirmation ne garantit pas une vérité physique absolue.
4. **Cache/routing concurrence.** Route ou voisins peuvent changer entre résolution, scan initial, lock et start du loop. Pas de snapshot atomique de routage/cache actuellement.
5. **Cross-platform.** Le code cité exécute `ip` et `arp`; disponibilité/format Windows n'est pas établie par cet audit. Le dossier de conception ne propose pas un contrat multi-plateforme nouveau sans validation.
6. **Side effects read-only SQLite.** Un `mode=ro` sur DB WAL peut créer `-wal`/`-shm` selon conditions/version; l'inventaire doit définir preuve d'absence d'écriture et chemin d'ouverture. Ne pas supposer tous accès read-only sont byte-for-byte neutres.
7. **Créer une DB avant confirmation.** `network_lock()` appelle `get_sentinel_db_path()` (qui mkdir) avant lock et `start()` initialise DB/session avant `_start_owned()`/confirmation d'apprentissage. Ce flux actuel peut laisser une DB vide lorsqu'on annule; D3 exige particulièrement qu'UNKNOWN ne crée pas baseline, et la recommandation plus stricte « aucune DB » pour UNKNOWN doit être validée/implémentée avec tests. Il faut distinguer ce contrat proposé du comportement existant.
8. **`sentinel_has_conflicting_baseline()`** retourne `False` sur exception et inspecte uniquement la DB courante; ne peut pas servir de verdict positif pour l'absence de candidats.
9. **Le premier choix d'identité stable.** Si propriétaire souhaite un identifiant véritablement indépendant de la gateway (option B), il faut définir discriminants stables et collision policy, puis parcours legacy; aucune solution peut inférer l'identité physique universelle à partir du seul CIDR privé.
10. **ID 48-bit.** `[:12]` signifie collision cryptographique théorique; le stockage par hash tronqué devrait vérifier tuple metadata dans chaque DB candidate avant emploi, et traiter mismatch comme UNKNOWN/collision.
11. **Mélange d'event history.** Fusionner DBs ou copier events introduirait ordering, quota, asset identity, control/run owner et notification correlation problèmes; ce rapport recommande explicitement aucun merge.
12. **Effet sur session→network.** `sentinel_find_network_for_session()` renvoie premier match; une duplicate session cross-DB peut rester ambiguë même si le ticket empêche nouvelles fragmentations. Une correction de ce résolveur peut être adjacent mais doit rester définie séparément et ne pas transformer l'identité scanner.

---

## 11. Interactions TOOL-01 (sans dépendance)

- TOOL-01 audite couverture/privilèges Nmap et provenance du scan; son absence de ScanContext est un sujet distinct. D1 de ce ticket concerne l'identité du réseau et la continuité de la DB Sentinel, non la complétude ou technique de scan.
- Un scan peut indirectement peupler un cache ARP (constat Arena); ceci n'établit pas une dépendance d'architecture ni un `ScanContext` obligatoire pour l'identité réseau.
- Ne pas intégrer mode/privilèges/technique de scan au hash du `network_id` : cela ferait varier l'identité selon observation/couverture et aggraverait fragmentation.
- Ne pas supposer que futur `ScanContext` est accepté ou disponible, ni utiliser sa provenance comme attribut discriminant avant décision propriétaire distincte.
- Une action active de résolution ARP pour établir l'identité est elle-même une interaction réseau, non équivalente à consultation du cache; son consentement/périmètre doit être conçu, pas implicitement introduit par TOOL-01.
- Aucune dépendance technique TOOL-01 n'est proposée; coordination informative uniquement si les deux tickets sont ensuite autorisés.

---

## 12. Décisions restant au propriétaire

1. **Seuil d'évidence pour A/réutilisation :** le couple exact CIDR + gateway IP est-il toujours insuffisant, ou accepté dans un contexte unique? Quels attributs locaux (interface/source, route, réseau attaché) sont admissibles et comment prouver leur stabilité entre redémarrages?
2. **Politique première observation sans MAC :** refuser/différer jusqu'à MAC fiable, ou autoriser une identité initiale partielle? Si partielle autorisée, comment assurer qu'elle n'est pas une baseline automatique injustifiée et comment réconcilier plus tard sans migration/merge?
3. **Confirmation d'un changement MAC :** quelles observations sont « réellement établies » (cache seulement, répétition, fraîcheur, ARP actif, gateway IP change, source/interface)? Une vérification active réseau peut-elle être ajoutée et avec quel consentement?
4. **Gateway IP inconnue :** adopter même UNKNOWN strict ou définir une identité particulière pour réseau sans passerelle (host-only/isolé)?
5. **Interaction confirmation CLI :** UNKNOWN doit-il toujours arrêter `start`, ou proposer seulement des actions sans écrire? Comment signaler les candidats sans choisir?
6. **Force relearn :** doit-il être refusé/neutralisé tant que résolution est UNKNOWN? Proposition: oui; relearn ne doit jamais bypasser D1–D3 ni écraser candidate.
7. **Persistance future facultative :** si on a besoin de provenance de route/ARP ou observations successives pour départager, peut-on considérer plus tard un champ/document d'observation (potentiellement nouveau contrat/schema)? Aucune colonne SQLite ni migration approuvée aujourd'hui.
8. **Ambiguïté legacy déjà présente :** comment traiter DB existantes issues de MAC vide distinctes, doublons anciens ou DB corrompues? Proposition: aucune consolidation automatique; exposer UNKNOWN / choix décisionnel séparé.
9. **Cohérence `sentinel_find_network_for_session`:** conserver comportement existant hors ticket, ou ajouter une réservation de changement séparée si le doublon session→réseau doit être corrigé?
10. **Portée cross-platform** des sources route/neighbour et diagnostic d'erreurs.
11. **Test/UX observabilité :** quelles raisons/candidates sont sûres et compréhensibles à afficher sans exposer plus d'inventaire local que nécessaire?

---

## 13. Conclusion proposée

**[P]** La correction la plus fiable compatible avec l'existant est une résolution d'identité explicitement tri-état, en amont de toute écriture, qui conserve le hash et les DB legacy pour les identités effectivement établies; tente la réutilisation prudente (Option A) uniquement sur preuves suffisantes/uniques; et utilise UNKNOWN/attente (Option C) comme fallback obligatoire. Une gateway MAC absente ou contradictoire ne doit jamais être promue automatiquement au statut CHANGED, ni hachée pour ouvrir/créer une nouvelle baseline. Une MAC nouvelle ne crée un nouvel ID qu'après seuil de changement à décider, avec l'ancienne base inchangée. Option B n'est pas recommandée sans preuve d'un identifiant stable qui évite de fusionner deux réseaux privés semblables.

Cette conclusion **n'est pas une autorisation** et ne résout pas le manque de discriminants historiques : dans certains cas, la bonne réponse sera UNKNOWN et la disponibilité Sentinel diminuera. Toute implémentation doit attendre l'examen/acceptation écrite de ce design par le propriétaire et une autorisation explicite distincte.

---

## 14. SHA-256

À calculer après finalisation du présent rapport; la somme sera inscrite dans le compte rendu de mission et ne sera pas intégrée dans le contenu auto-référentiel du fichier.

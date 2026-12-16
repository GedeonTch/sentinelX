# Revue C11 externe — OpenCode Desktop 2.5.1

**Verdict : CONFORME AVEC RESERVES.** Revue technique en session distincte `ses_d835d2181ffems2AFy8ipGdc56`, review `c1f2ede9-2091-48a6-b90c-0e07f71bf5bb`, sur le commit `4aae2493848aace29f839376e975039fe003ad47`. Cette attestation n'est ni une acceptation du Lot 5 ou du Lot 4B, ni une activation.

## Recomputations

| Objet | Résultat recomputé | Constat |
|---|---|---|
| SHA-256 de `run-result.json` | `165e796d92d93027848d88da425801bb8c40f70c35b13b2beed5c244bb22e1d5` | Conforme à la valeur fournie et à `fixtures-manifest.json`. |
| `sxag.harness.result.tuple_ref(run_result["tuple"])` | `tuple:b3d776adc85453928da6bdb5b4f24df0f94fef38d3dc1770dad48ebc6287ff19` | Conforme à `functional-checks.json` et au journal d'exécution. |
| SHA-256 de `operational-evidence.json` | `eb6065d53e64481f6ea9e177ce9cb3691964227914a792a8ab07886bf7da8eca` | Conforme à la valeur fournie, au manifeste opérationnel et à `functional-checks.json`. |
| SHA-256 de `role-trace.json` | `3791d6f6816922efaf0e19098c5ba3bb093cf59f42010986d3bec68654c6b886` | Conforme à `fixtures-manifest.json`. |

Les SHA-256 de `execution-log.txt` (`de0d9fd323f86b0fc0e9d9e52789e8fc7721a2bdc5711bfc028963fb2153eb6f`) et de `c09-proof.json` (`ab907f5d70ff0ccc13a0b6ba3851d580246eb442cfc16e4aa6b2dd555f2d9bc2`) correspondent également au manifeste.

## Constats

- Les preuves décrivent le backend Desktop 2.5.1 : service et API en version 2.5.1 avec le même PID, binaire Desktop 2.5.1 identifié, `standalone=false` et `electron_ui_automated=false`. L'observation runtime distingue explicitement `opencode-cli serve --service` du CLI hérité 2.4.5, marqué non utilisé comme preuve Desktop. Aucune automation de l'UI Electron n'est revendiquée.
- La release `adapter:opencode-desktop-2.5.1:0.1.0:c3dcd8faa674d505a6f78646bea839c2559949873b104d5ecce02a4606cc925a` est cohérente entre le RunResult, les preuves fonctionnelle/opérationnelle et le manifeste de l'adapter.
- Le RunResult porte C01–C05, C07–C10 et C12 à `PASS`, R01–R06 à `PASS`, C06 et C11 à `BLOCKED`, avec `overall=PARTIAL` et `evidence_level=FUNCTIONAL`.
- Le lifecycle reste `PENDING`, `activation_authorization_ref` est `null` dans le RunResult et le manifeste, et aucun statut `FULL` n'est présent. Aucune activation de production n'est autorisée.

## Réserves et portée

- **C06 reste `BLOCKED`** : seul un préflight non privilégié est fourni ; aucun run Linux privilégié réel ni bundle probant sur ce checkout ne permet de lever ce blocage.
- **C11 reste `BLOCKED`** dans le RunResult immuable : son `reviewer_ref` demeure `NOT VERIFIED` et `manifest_author` demeure `NOT VERIFIED:MANIFEST-AUTHOR`, donc non attribuable. Aucun auteur séparé n'est inventé.
- Cette revue est seulement celle d'une **session de reviewer distincte** ; elle ne revendique ni indépendance humaine ni indépendance par un modèle différent. Les contrôles et tests n'ont pas été rejoués : les recomputations et l'examen des preuves ne constituent pas une nouvelle preuve opérationnelle.
- Les limites déclarées demeurent : UI non scriptée, skills chargés comme textes, C03 prouvé en profil fail-closed sans branche d'écriture `ALLOWED`, et C05 sans capture réseau globale.

Cette attestation externe **ne réécrit pas le RunResult, ne promeut pas C06/C11, n'accepte aucun lot et n'autorise aucune activation de production**.

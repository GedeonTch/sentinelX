# Guide de maintenance manuelle de la base CVE (`knowledge/cve_db.json`)

Ce guide explique comment maintenir localement `knowledge/cve_db.json` sans dépendre d'un
outil externe. La base est un fichier JSON versionné. SentinelX ne contacte jamais NVD
pendant un scan ou la génération d'un rapport : toute mise à jour est manuelle.

## A. Fonctionnement de la base

### Rôle

`knowledge/cve_db.json` est la source locale de vérité pour l'enrichissement CVE des
Findings. Le module `detect/service_detection.py` lit ce fichier au chargement, compare le
service, le produit et la version détectés, puis ajoute `cve_refs`, `cvss_score` et
`severity` au Finding. Aucune requête réseau n'est faite.

### Structure générale

Le fichier contient un objet avec une clé `entries` :

```json
{
  "_comment": "…",
  "entries": [
    {
      "service": "http",
      "product": "Apache httpd",
      "version_gte": "2.4.0",
      "version_lte": "2.4.59",
      "cve_refs": ["CVE-2024-38475"],
      "cvss_score": 9.1,
      "severity": "critical",
      "description": "… préconditions … APPLICABILITY UNKNOWN — NOT CONFIRMED …",
      "source": "…",
      "source_url": ["https://…"],
      "last_verified": "2026-12-16"
    }
  ]
}
```

Chaque entrée décrit une seule CVE ou un groupe historique déjà présent. Pour toute
nouvelle entrée, **une CVE = une entrée**, avec ses propres plage, score et conditions.
Ne jamais regrouper des CVE qui ont des scores, plages ou préconditions différents.

### Signification des champs

| Champ | Rôle |
|---|---|
| `service` | Nom de service comparé exactement (insensible à la casse, avec alias explicites de `detect/service_detection.py`), par exemple `http`, `smtp`, `ftp`, `ssh`, `domain`. |
| `product` | Nom du produit recherché comme sous-chaîne insensible à la casse dans `service_version` (bannière). Vide signifie « tout produit du service ». |
| `version_gte` / `version_lte` | Bornes incluses de la plage affectée. `null` signifie « pas de borne » de ce côté. Les deux à `null` correspondent à toute version. |
| `cve_refs` | Liste des identifiants CVE de l'entrée. |
| `cvss_score` / `severity` | Score CVSS de la CVE et sévérité SentinelX correspondante (`critical`, `high`, `medium`, `low`, `info`). |
| `description` | Résumé factuel, version corrigée, vecteur CVSS, préconditions non observables et mention `APPLICABILITY UNKNOWN — NOT CONFIRMED`. |
| `source` | Description lisible de la provenance (NVD, avis éditeur, etc.). |
| `source_url` | Liste d'URL HTTPS consultées. Chaque CVE de l'entrée doit être couverte par au moins une URL contenant son identifiant. |
| `last_verified` | Date ISO `YYYY-MM-DD` de la dernière vérification réelle des sources. |
| `requires_version_confirmation` | Optionnel, booléen. Pour les entrées dont la confirmation dépend d'une version ou d'un OS (comportement Phase 1) : une version absente, ambiguë ou incomplète produit `POSSIBLE` avec le libellé `APPLICABILITY UNKNOWN — NOT CONFIRMED`, jamais `CONFIRMED`. |
| `affected_versions` / `not_affected_versions` | Optionnels, utilisés avec `requires_version_confirmation`. Listes de libellés recherchés dans la bannière ou l'OS (exemples historiques : Windows, ProFTPD). |

### Correspondance service, produit et version

1. Le service détecté doit correspondre exactement à `service` (voir les alias dans
   `detect/service_detection.py`).
2. `product` doit apparaître dans `service_version`. Un mauvais produit ou service ne
   doit jamais correspondre.
3. La version est extraite par `_extract_version()` (premier jeton numérique
   `\d+\.\d+...`) puis comparée avec `packaging.version.Version` entre `version_gte` et
   `version_lte`. Les suffixes alphanumériques (`p1`, `rc3`, `c`, `b`) ne sont pas
   conservés par l'extraction actuelle : c'est une limite du moteur à documenter, pas à
   contourner dans une entrée.
4. Si plusieurs entrées correspondent, le moteur agrège les `cve_refs` sans doublon, garde
   la sévérité maximale et conserve les champs cohérents de l'entrée au CVSS le plus haut.

## B. Ajout d'une nouvelle CVE

1. **Identifier le produit** : nom affiché par le service réel (bannière nmap), service
   nmap exact et produits voisins à ne pas confondre.
2. **Vérifier les versions affectées** : lire le bulletin officiel et la fiche NVD. Relever
   les bornes exactes et les branches concernées (par exemple 2.4.x seulement). Ne pas
   élargir la plage au-delà de ce que disent les sources.
3. **Vérifier la version corrigée** : la citer dans `description` avec sa date si elle est
   connue. Un correctif rétroporté peut corriger une version ancienne sans changer son
   numéro : le signaler.
4. **Sévérité et CVSS** : reporter le score NVD/CNA tel quel, sans l'inventer. Si les
   sources divergent (éditeur, CNA, distribution), retenir une valeur et documenter
   l'écart dans `description` et dans le rapport de livraison. Ne pas ajouter de champ
   `cvss_vector` : il n'existe pas dans le schéma actuel ; le vecteur peut être cité dans
   `description`.
5. **Conditions d'applicabilité** : dire ce que la bannière ne permet pas de savoir
   (module, protocole HTTP/2, authentification, configuration SMTP/FTP, backport). Écrire
   la précondition et `APPLICABILITY UNKNOWN — NOT CONFIRMED`. Ne jamais écrire qu'une
   exploitation est confirmée.
6. **Provenance** : remplir `source` et `source_url` (HTTPS). Vérifier que l'URL couvre
   bien chaque CVE de l'entrée.
7. **`last_verified`** : mettre la date réelle du jour où les sources ont été consultées
   (`YYYY-MM-DD`). Ne jamais recopier une date sans vérification.
8. **Entrée distincte** : ne pas fusionner la nouvelle CVE avec une entrée existante qui
   a un autre score, une autre plage ou une autre précondition. Si deux entrées se
   recoupent, le moteur agrégera les références ; conserver les deux entrées.
9. **Cas d'une contradiction non résolue** : conserver l'entrée et la réserve explicite
   dans `description`. Si une version précise risque un faux positif (par exemple NVD
   marque une version que l'éditeur corrige avant sa sortie), utiliser les mécanismes
   existants (`requires_version_confirmation`, `not_affected_versions`) ou neutraliser la
   correspondance sans modifier le moteur, et documenter la décision dans le rapport.
   Ne pas inventer une plage de versions pour masquer le problème.

## C. Sources à privilégier

- **NVD** : `https://nvd.nist.gov/vuln/detail/<CVE-ID>` (description, CPE, CVSS, dates).
  L'API NVD peut être consultée ponctuellement lors de la rédaction, jamais par le code
  de scan.
- **Bulletins officiels des éditeurs** : avis Apache, nginx CHANGES/annonces, bulletins
  Exim, notes de version et issues ProFTPD, etc. Ils donnent les versions corrigées, les
  préconditions et les dates.
- **CISA KEV** lorsque la CVE est exploitée connue ; vérifier la date d'ajout sans
  l'inventer.
- **Notes de versions et avis de sécurité officiels** (CHANGELOG, NEWS, RELEASE_NOTES)
  pour recouper une divergence NVD/éditeur.
- Sources secondaires : utiles seulement pour retrouver un lien officiel ; ne pas les
  utiliser pour inventer un score ou une plage.

## D. Précautions

- Ne pas confondre version détectée et applicabilité confirmée : une correspondance de
  version identifie une **exposition potentielle**.
- Tenir compte des backports : un serveur peut garder un numéro ancien tout en étant
  corrigé par sa distribution. Le noter dans `description`.
- Éviter les plages trop larges : vérifier chaque borne et ne pas mettre une borne basse
  inventée (utiliser `null` si aucune borne n'est documentée).
- Ne pas fusionner des CVE ayant des conditions, scores ou versions corrigées différents.
- Signaler les informations non vérifiées dans `description` et dans le rapport ; ne pas
  leur donner un statut de fait.
- Préserver les conventions de confiance de SentinelX : `POSSIBLE` / `PROBABLE` / jamais
  de `CONFIRMED` artificiel, pas de `risk_score` dans le moteur CVE, pas de contournement
  de `_service_matches`, `_extract_version` ou `_version_in_range`.
- Les identifiants CVE doivent respecter le format `CVE-AAAA-NNNN` (4 chiffres ou plus).
- Les liens NVD des rapports HTML sont construits localement ; ne jamais ajouter d'appel
  réseau ou de synchronisation automatique.

## E. Tests et validation

Toutes les commandes se lancent depuis la racine du dépôt, avec Python 3.11+ et les
dépendances de `requirements.txt` installées.

### 1. Validation du JSON

```bash
python3 -m json.tool knowledge/cve_db.json > /dev/null
```

### 2. Tests de qualité et de la base

```bash
python3 -m pytest tests/test_cve_db_quality.py tests/test_cve_db_phase2b.py -q
```

Vérifier notamment : champs `source`, `source_url`, `last_verified`, URL HTTPS,
couverture des CVE par les sources, format des identifiants, absence de doublons.

### 3. Tests positifs, négatifs et limites de versions

Ajouter ou adapter les tests dans `tests/test_cve_db_quality.py` ou
`tests/test_cve_db_phase2b.py` :

- **positif** : bon service, bon produit, version dans la plage, `cve_refs`, CVSS et
  sévérité propres ;
- **négatif** : version corrigée exacte, borne juste sous/sur la plage, mauvais service,
  mauvais produit (pas de faux rapprochement entre produits) ;
- **limites** : borne basse incluse, borne haute incluse, version absente ;
- **applicabilité** : présence de `APPLICABILITY UNKNOWN — NOT CONFIRMED` et des mots-clés
  de précondition, absence de formulation d'exploitation confirmée, pas de `CONFIRMED`
  artificiel.

### 4. Suites existantes de non-régression

```bash
python3 -m pytest tests/test_service_detection.py tests/test_knowledge_base.py \
  tests/test_misconfig_detection.py -q
```

Pour les liens NVD des rapports HTML :

```bash
python3 -m pytest tests/test_reports.py tests/test_report_nvd_links.py -q
```

La suite de cohérence CLI est longue ; elle peut être lancée séparément :

```bash
python3 -m pytest tests/test_cli_coherence.py -q
```

Ne pas modifier le moteur de détection pour faire passer un test : corriger l'entrée ou
le test s'il ne reflète pas le comportement réel documenté.

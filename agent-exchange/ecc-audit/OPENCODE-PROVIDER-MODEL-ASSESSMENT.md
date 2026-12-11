# Évaluation des fournisseurs et des modèles OpenCode

**Périmètre :** inventaire et évaluation documentaire de la configuration OpenCode locale.
**Mode :** lecture seule stricte pendant l'audit : aucun appel API, aucun test
d'authentification, aucune installation, aucune modification de configuration.
**Date :** 2026-12-05.
**Révision :** 2026-12-05 — constat C-04 (`cometapi`) vérifié contre la documentation
officielle (base URL documentée `https://api.cometapi.com/v1`) puis **appliqué** à
`opencode.json` sur instruction du propriétaire (§12.5).

---

## 1. Périmètre, méthode et garanties

### 1.1 Fichier analysé

| Élément | Valeur |
|---|---|
| Chemin | `~/.config/opencode/opencode.json` |
| Taille | 22152 octets |
| sha256 | `f4d19d38e7cca1f87ffc4c21a8399abe5178079e52df0366c58b8f81e5ceed39` |
| Dernière modification | 2026-12-05 18:46:38 +02:00 |
| Permissions | `-rw-------` (600) |
| Schéma déclaré | `https://opencode.ai/config.json` |
| Clés de premier niveau | `$schema`, `model`, `small_model`, `provider` |
| Copie de sauvegarde présente | `opencode.json.bak` (22 145 octets, état **antérieur** à la correction C-04) |

Fichiers voisins présents mais **non lus** (hors périmètre) : `service.json`,
`package.json`, `package-lock.json`, `node_modules/`.

### 1.2 Méthode

1. Lecture binaire du fichier, calcul du sha256.
2. Extraction structurelle par script local (aucune dépendance installée) avec **masquage
   systématique** : toute valeur associée à une clé de type `apiKey`, `api_key`, `token`,
   `secret`, `password`, `auth`, `credential`, `bearer` est remplacée par
   `<REDACTED-SECRET>` ; toute chaîne opaque de 16 caractères ou plus est remplacée par
   `<REDACTED:n chars>` ; les URLs sont réduites à `schéma://hôte` + chemin, sans
   paramètres ni identifiants.
3. Vérification des capacités, limites et tarifs auprès de la documentation officielle des
   éditeurs (Anthropic, OpenAI, xAI, Google, DeepSeek, Moonshot/Kimi, Z.ai, Alibaba/Qwen,
   MiniMax, Meta).
4. Aucun test fonctionnel : aucune capacité n'est validée par exécution.

### 1.3 Ce que ce rapport ne fait pas

- Il ne prouve pas qu'un modèle listé répond réellement à travers la passerelle utilisée.
- Il ne mesure ni latence, ni débit, ni qualité réelle sur les tâches SentinelX.
- Il ne vérifie aucun credential et ne teste aucune authentification.
- Il ne contient aucun secret : les identifiants sont stockés en clair dans le fichier,
  mais ne sont pas reproduits ici.

### 1.4 Légende de qualification

| Marque | Signification |
|---|---|
| **VÉRIFIÉ** | Confirmé par la documentation officielle de l'éditeur du modèle. |
| **DÉCLARÉ** | Affirmé uniquement par `opencode.json`. |
| **DÉDUIT** | Conséquence logique de la configuration, sans preuve d'exécution. |
| **NON CONFIRMÉ** | Aucune source officielle trouvée, ou information contradictoire. |

---

## 2. Inventaire des fournisseurs

Douze entrées `provider`, toutes de type passerelle compatible OpenAI
(`@ai-sdk/openai-compatible`, sauf `cometapi` en `@ai-sdk/openai`).

| # | Clé `provider` | Nom déclaré | SDK | Hôte de base | Modèles | Clé API |
|---|---|---|---|---|---|---|
| 1 | `arena` | Arena | `@ai-sdk/openai-compatible` | `https://api.arena.ai` `/v1` | 29 | littérale, dans le fichier |
| 2 | `coarena` | Coarena | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 3 | littérale |
| 3 | `coarena-perso` | Coarena Perso | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 2 | littérale |
| 4 | `coarena3` | Coarena3 | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 1 | littérale |
| 5 | `coarena4` | Coarena4 | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 1 | littérale |
| 6 | `coarena5` | Coarena5 | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 1 | littérale |
| 7 | `coarena6` | Coarena6 | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 1 | littérale |
| 8 | `coarena7` | Coarena7 | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 1 | littérale |
| 9 | `coarena8` | Coarena8 | `@ai-sdk/openai-compatible` | `https://coarena.ai` `/api/v1` | 1 | littérale |
| 10 | `freeaiapikey` | FreeAIapikey | `@ai-sdk/openai-compatible` | `https://api.freeaiapikey.com` `/v1` | 6 | littérale |
| 11 | `kiroFreemodel` | kiroFreemodel | `@ai-sdk/openai-compatible` | `https://freemodel.in` `/v1` | 8 | littérale |
| 12 | `cometapi` | CometAPI | `@ai-sdk/openai` | `https://cometapi.com` — **base URL documentée : `https://api.cometapi.com/v1`** | 5 | littérale |

**Total : 12 fournisseurs, 59 entrées de modèle.**

Aucune variable d'environnement n'est référencée : les 12 clés sont écrites en clair dans
le fichier (protégé en 600) et dans sa copie `.bak`.

### 2.1 Nature réelle des fournisseurs

Aucun endpoint officiel d'éditeur (`api.anthropic.com`, `api.openai.com`,
`generativelanguage.googleapis.com`, `api.x.ai`, `api.deepseek.com`…) n'est configuré.
**Tous les accès passent par des passerelles tierces.**

| Fournisseur configuré | Nature (documentation de la passerelle) | Conséquence |
|---|---|---|
| `arena` (`api.arena.ai`) | Passerelle multi-éditeurs, formats OpenAI **et** Anthropic, modèle de routage `coding-router-preview` ; quickstart officiel pour Claude Code, Codex et OpenCode. | Catalogue le plus large et le plus cohérent ; passerelle, pas éditeur. |
| `coarena`…`coarena8` | Arène de benchmark + « Model API » ; modèles gratuits pris en charge par la plateforme, crédits pour le reste. La documentation indique explicitement : « Every request and response is stored, whatever your client's store setting says. » | **Rétention systématique des requêtes et réponses.** |
| `freeaiapikey` | Passerelle revendant l'accès, « up to 80 % below official API prices », 100 k jetons/jour gratuits. | Revendeur, non affilié aux éditeurs. |
| `kiroFreemodel` (`freemodel.in`) | « Independent API gateway » ; « we resell that access » ; déclare explicitement n'être ni OpenAI, ni Anthropic, ni Google, ni xAI, ni DeepSeek, et ne pas être affilié. | Revendeur assumé. |
| `cometapi` | Agrégateur « 500+ models », revendique 20–40 % d'économies ; API servie sur `api.cometapi.com/v1`, hôte distinct du site vitrine `cometapi.com`. | Revendeur. |

**Constat structurant :** les capacités décrites au §4 sont celles des modèles **chez leur
éditeur**. Ce que la passerelle applique réellement (contexte effectif, plafond de sortie,
outils, tarif facturé) n'est pas vérifiable sans appel API, interdit dans cette mission.

---

## 3. Inventaire des modèles

### 3.1 Provider `arena` (29 modèles, source principale)

| Identifiant déclaré | Nom déclaré | Entrée | Outils | Raisonnement | Pièces jointes | Contexte | Sortie max |
|---|---|---|---|---|---|---|---|
| `coding-router-preview` | Arena Coding Router | texte, image | oui | non | oui | 1 000 000 | 128 000 |
| `claude-fable-5` | Arena Claude Fable 5 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `claude-fable-5-1` | Arena Claude Fable 5.1 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `claude-haiku-4-5-20251001` | Arena Claude Haiku 4.5 | texte, image | oui | — | oui | 200 000 | 64 000 |
| `claude-haiku-5-5` | Arena Claude Haiku 5.5 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `claude-opus-5` | Arena Claude Opus 5 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `claude-opus-5-5` | Arena Claude Opus 5.5 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `claude-sonnet-5` | Arena Claude Sonnet 5 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `claude-sonnet-5-5` | Arena Claude Sonnet 5.5 | texte, image | oui | oui | oui | 1 000 000 | 128 000 |
| `deepseek-v4p1-flash` | Arena DeepSeek V4.1 Flash | texte, image | oui | — | oui | 1 048 576 | 64 000 |
| `deepseek-v4p1-flash-1017` | Arena DeepSeek V4.1 Flash 1017 | texte, image | oui | — | oui | 1 048 576 | 64 000 |
| `gemini-3.7-flash` | Arena Gemini 3.7 Flash | texte, image | oui | oui | oui | 1 048 576 | 65 536 |
| `gemini-3.8-flash` | Arena Gemini 3.8 Flash | texte, image | oui | oui | oui | 1 048 576 | 65 536 |
| `glm-5p3` | Arena GLM 5.3 | texte | oui | — | **non** | 1 048 576 | 64 000 |
| `gpt-5.6-luna` | Arena GPT-5.6 Luna | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-5.6-sol` | Arena GPT-5.6 Sol | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-5.6-terra` | Arena GPT-5.6 Terra | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-6-astra` | Arena GPT-6 Astra | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-6-luna` | Arena GPT-6 Luna | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-6-sol` | Arena GPT-6 Sol | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-6.1-sol` | Arena GPT-6.1 Sol | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `gpt-6.1-terra` | Arena GPT-6.1 Terra | texte, image | oui | oui | oui | 1 050 000 | 128 000 |
| `grok-4.6` | Arena Grok 4.6 | texte, image | oui | oui | oui | 500 000 | 64 000 |
| `grok-4.7` | Arena Grok 4.7 | texte, image | oui | oui | oui | 500 000 | 450 000 |
| `kimi-k3` | Arena Kimi K3 | texte, image | oui | oui | oui | 1 048 576 | 262 144 |
| `minimax-m3` | Arena MiniMax M3 | texte, image | oui | — | oui | 512 000 | 131 072 |
| `muse-spark-1.2` | Arena Muse Spark 1.2 | texte, image | oui | oui | oui | 1 048 576 | 943 718 |
| `muse-spark-1.3` | Arena Muse Spark 1.3 | texte, image | oui | oui | oui | 1 048 576 | 943 718 |
| `qwen3p8-max` | Arena Qwen 3.8 Max | texte, image | oui | oui | oui | 1 000 000 | 131 072 |

`coding-router-preview` expose trois variantes (`low`, `medium`, `high`) toutes marquées
`disabled`.

### 3.2 Autres fournisseurs

| Fournisseur | Identifiants déclarés |
|---|---|
| `coarena` | `deepseek-v4-1-flash-1017`, `gemini-3-8-flash`, `gpt-6-luna` |
| `coarena-perso` | `deepseek-v4-1-flash-1017`, `gemini-3-8-flash` |
| `coarena3`…`coarena8` (6 entrées) | `deepseek-v4-1-flash-1017` (identique dans les six) |
| `freeaiapikey` | `MoonshotAI/kimi-k3.1-pro`, `anthropic/claude-sonnet-5`, `anthropic/claude-sonnet-5.5`, `anthropic/claude-opus-4.8`, `openai/gpt-6.2-sol`, `openai/gpt-6-sol` (« GPT-6 Sol (Gratuit) ») |
| `kiroFreemodel` | `gpt-6.2-astra` (2x), `claude-haiku-5.5` (1.5x), `glm-5.3-flash` (1x), `deepseek-v4.1-flash-1017` (1x), `grok-4.7` (1x), `grok-4.6` (1x), `qwen3.8-omni-flash` (1.5x), `gpt-6-luna` (1x) |
| `cometapi` | `gpt-6.2-astra`, `gpt-6.2-sol`, `glm-5.4`, `claude-fable-5.2`, `deepseek-v4.1-flash` |

Les suffixe `(1x)`, `(1.5x)`, `(2x)` de `kiroFreemodel` sont des **multiplicateurs de quota**
de la passerelle, pas des caractéristiques de modèle.

### 3.3 Modèles par défaut

| Clé | Valeur | Statut |
|---|---|---|
| `model` | `opencode/deepseek-v4.1-flash-free` | **NON CONFIRMÉ** — le fournisseur `opencode` n'est pas déclaré dans ce fichier ; il est résolu hors de la configuration auditée (catalogue/authentification externes). |
| `small_model` | `opencode/mimo-v2.6-flash-free` | **NON CONFIRMÉ** — même remarque ; `mimo-v2.6-flash-free` n'apparaît nulle part dans l'inventaire. |

---

## 4. Capacités vérifiées contre la documentation officielle

### 4.1 Famille Anthropic (Claude)

| Modèle | Déclaré dans la config | Documentation officielle | Verdict |
|---|---|---|---|
| Claude Fable 5 | 1M / 128K, raisonnement, vision | 1M / 128K, 10 $ / 50 $ MTok, « legacy », réflexion adaptative toujours active, coupure de connaissance juin 2026 | **VÉRIFIÉ** — cohérent |
| Claude Fable 5.1 | idem | 1M / 128K, 10 $ / 50 $, legacy ; remplacé par Fable 5.2 (8 $ / 40 $) | **VÉRIFIÉ** — cohérent |
| Claude Fable 5.2 (`cometapi`) | non renseigné (ni limite ni capacité) | modèle Fable courant, 1M / 128K, 8 $ / 40 $ | **VÉRIFIÉ** (modèle) / **DÉCLARÉ** (limites absentes) |
| Claude Opus 5.5 | 1M / 128K, raisonnement | 1M / 128K, 4 $ / 20 $, réflexion adaptative, effort par défaut *medium* ; recommandé par Anthropic comme modèle par défaut | **VÉRIFIÉ** — cohérent |
| Claude Opus 5 | 1M / 128K | 1M / 128K, 5 $ / 25 $ | **VÉRIFIÉ** |
| Claude Sonnet 5.5 | 1M / 128K | 1M / 128K, 2 $ / 10 $ | **VÉRIFIÉ** |
| Claude Sonnet 5 | 1M / 128K | présent dans la gamme, successeur de Sonnet 4.x | **DÉCLARÉ** (tarif non relevé) |
| Claude Haiku 5.5 | 1M / 128K, raisonnement | 1M / 128K, à partir de 0,10 $ / 0,50 $ | **VÉRIFIÉ** |
| Claude Haiku 4.5 | 200K / 64K, **sans** raisonnement | modèle de la gamme ; la config ne déclare pas la capacité de réflexion étendue | **DÉCLARÉ** — limitation possible de la passerelle |
| Claude Opus 4.8 (`freeaiapikey`) | aucune limite déclarée | 1M / 128K, 5 $ / 25 $ | **VÉRIFIÉ** (modèle) / **DÉCLARÉ** (limites absentes) |

**Point critique de sécurité :** la documentation Anthropic indique que les garde-fous
« cyber » de Fable peuvent ramener à zéro les scores sur les tâches de cybersécurité, et
que l'accès non bridé à ces capacités passe par **Mythos**, réservé aux organisations
vérifiées (Cyber Verification Program). Pour SentinelX — outil de cybersécurité — Fable
n'est donc **pas** le choix par défaut pour les tâches offensives/défensives.

### 4.2 Famille OpenAI (GPT-6.x)

| Modèle | Déclaré | Documentation officielle | Verdict |
|---|---|---|---|
| `gpt-6.2-astra` | 1 050 000 / 128 000, raisonnement, outils | 1 050 000 de contexte, 922 000 d'entrée max, 128 000 de sortie, **8 $ / 40 $**, raisonnement `low…max`, `none` **rejeté**, outils via Responses API, bêta multi-agents | **VÉRIFIÉ** — cohérent |
| `gpt-6.2-sol` | 1 050 000 / 128 000 | idem, **2 $ / 10 $**, effort `none` rejeté | **VÉRIFIÉ** |
| `gpt-6.1-sol` | 1 050 000 / 128 000 | 1 050 000 / 128 000, 2 $ / 10 $, « intelligence proche d'Astra pour un cinquième du prix » | **VÉRIFIÉ** |
| `gpt-6.1-terra` | 1 050 000 / 128 000 | 1 050 000 / 128 000, **1 $ / 5 $**, mais **l'appel d'outils exige l'API Responses** | **VÉRIFIÉ** — avec réserve majeure (voir §6) |
| `gpt-6-luna` | 1 050 000 / 128 000 | 1 050 000 / 128 000, **0,10 $ / 0,50 $**, modèle le plus économique | **VÉRIFIÉ** |
| `gpt-6-astra` | 1 050 000 / 128 000 | 10 $ / 50 $, contexte long facturé 2× l'entrée et 1,5× la sortie au-delà de 272K | **VÉRIFIÉ** |
| `gpt-6-sol` | 1 050 000 / 128 000 | 2 $ / 10 $ | **VÉRIFIÉ** |
| `gpt-5.6-luna` / `-sol` / `-terra` | 1 050 000 / 128 000 | génération précédente, toujours listée | **DÉCLARÉ** (tarifs non relevés) |

Particularité tarifaire vérifiée et importante : au-delà de **272 000 jetons d'entrée**,
l'entrée est facturée **2×** et la sortie **1,5×** pour la requête entière. Un contexte de
1,05 M n'est donc pas « gratuit » : il est facturé au tarif long contexte.

### 4.3 xAI (Grok)

| Modèle | Déclaré | Documentation officielle | Verdict |
|---|---|---|---|
| `grok-4.7` | 500 000 de contexte, sortie 450 000, entrée plafonnée à 50 000 | 500 000 de contexte, **2 $ / 6 $** (< 200K), **4 $ / 12 $** (≥ 200K), « pas de limite de sortie texte », raisonnement `low…xhigh` (défaut *high*), **API Responses** au catalogue ; Chat Completions non listé pour 4.7 | **VÉRIFIÉ** — mais `limit.input = 50 000` et `limit.output = 450 000` sont **NON CONFIRMÉS** |
| `grok-4.6` | 500 000 de contexte, sortie 64 000 | 500 000, 2 $ / 6 $, texte+image, sorties structurées, function calling, **Responses + Chat Completions** | **VÉRIFIÉ** |

### 4.4 Google (Gemini)

| Modèle | Déclaré | Documentation officielle | Verdict |
|---|---|---|---|
| `gemini-3.8-flash` | 1 048 576 / 65 536 | **0,75 $ / 3,75 $** ; ces tarifs **doublent au 1ᵉʳ janvier 2027** (1,50 $ / 7,50 $) ; pas de poids ouverts | **VÉRIFIÉ** — échéance tarifaire à retenir |
| `gemini-3.7-flash` | 1 048 576 / 65 536 | génération précédente | **DÉCLARÉ** |

### 4.5 Modèles chinois et ouverts

| Modèle | Déclaré | Documentation officielle | Verdict |
|---|---|---|---|
| `deepseek-v4p1-flash` / `-1017` | 1 048 576 / **64 000** | 1M de contexte, **sortie max 384 000**, vision, mode réflexion par défaut, poids MIT ; **0,30 $ / 1,20 $** en pointe, **0,15 $ / 0,60 $** hors pointe ; cache 0,006 $ / 0,003 $ | **VÉRIFIÉ** — la config **sous-déclare** la sortie (64K au lieu de 384K) |
| `kimi-k3` / `kimi-k3.1-pro` | 1 048 576 / 262 144 (K3) ; K3.1 Pro sans limite déclarée | K3.1 Pro : 3T de paramètres, 1M de contexte, texte+image, function calling, sorties structurées, **2 $ / 10 $**, cache 0,20 $ ; K3 : 3 $ / 15 $ ; Terminal-Bench 4.0 : 65,7 % | **VÉRIFIÉ** |
| `glm-5p3` | 1 048 576 / 64 000, **texte seulement** | GLM-5.3 : 1M, **texte uniquement**, réflexion toujours active (non désactivable), **1,40 $ / 4,40 $** | **VÉRIFIÉ** — cohérent |
| `glm-5.3-flash` | 1M / 64 000 | 1M / 128 000, texte+image+vidéo, MIT, **0,15 $ / 0,50 $** | **VÉRIFIÉ** |
| `glm-5.4` | limites absentes | « Loop Transformer », annoncé le 2026-11-23 ; **tarif non relevé** | **VÉRIFIÉ** (existence) / **NON CONFIRMÉ** (tarif, limites) |
| `qwen3p8-max` | 1 000 000 / 131 072 | 2,4 T de paramètres (95 B actifs), 1M de contexte, entrée max 991 808, sortie max 131 072, image/texte/vidéo, function calling, sorties structurées, cache ; **2 $ / 6 $** ; recherche web et batch non pris en charge | **VÉRIFIÉ** — cohérent |
| `qwen3.8-omni-flash` | limites absentes | variante de la famille 3.8 | **NON CONFIRMÉ** |
| `minimax-m3` | 512 000 / 131 072 | jusqu'à **1M de contexte, minimum garanti 512K**, multimodal natif (image, vidéo), usage d'ordinateur ; tarif dépendant de la longueur d'entrée | **VÉRIFIÉ** — la config retient le minimum garanti (choix conservateur cohérent) |
| `muse-spark-1.2` / `1.3` | 1 048 576 / 943 718 | Meta : `muse-spark-1.3`, 1 048 576 de contexte, entrée texte/image/vidéo/audio/PDF, **1,25 $ / 4,25 $** (offre non utilisée pour l'entraînement) ou **0,10 $ / 0,20 $** (offre « contributor », données utilisées pour améliorer les produits) | **VÉRIFIÉ** — la sortie de 943 718 n'est pas confirmée |

### 4.6 Modèle de routage

`coding-router-preview` : la documentation Arena le décrit comme un routeur qui choisit un
modèle par requête ; la réponse renvoie `"model": "arena-router"` et un en-tête
`X-Arena-Routing-Mode`. **VÉRIFIÉ** comme routeur. Conséquence : le modèle réellement
utilisé n'est pas déterminé par l'appelant, ce qui est **incompatible avec une traçabilité
de revue** (on ne sait pas quel modèle a produit un constat). Les variantes `low`,
`medium`, `high` sont désactivées dans la configuration.

---

## 5. Tarifs officiels (relevés le 2026-12-05)

Prix en USD par million de jetons, entrée / sortie, tarif standard, hors remises de
passerelle.

| Modèle | Entrée | Sortie | Remarque |
|---|---|---|---|
| Claude Fable 5.2 | 8 $ | 40 $ | modèle Fable courant |
| Claude Fable 5.1 / Fable 5 | 10 $ | 50 $ | legacy |
| Claude Opus 5.5 | 4 $ | 20 $ | recommandé par Anthropic par défaut |
| Claude Opus 5 / 4.8 | 5 $ | 25 $ | |
| Claude Sonnet 5.5 | 2 $ | 10 $ | |
| Claude Haiku 5.5 | à partir de 0,10 $ | à partir de 0,50 $ | |
| GPT-6.2 Astra | 8 $ | 40 $ | 16 $ / 60 $ en contexte long |
| GPT-6 Astra | 10 $ | 50 $ | |
| GPT-6.2 Sol / 6.1 Sol / 6 Sol | 2 $ | 10 $ | |
| GPT-6.1 Terra | 1 $ | 5 $ | outils via Responses API seulement |
| GPT-6 Luna | 0,10 $ | 0,50 $ | |
| Grok 4.7 / 4.6 | 2 $ | 6 $ | 4 $ / 12 $ au-delà de 200K |
| Gemini 3.8 Flash | 0,75 $ | 3,75 $ | **double au 2027-01-01** |
| DeepSeek V4.1 Flash | 0,30 $ (pointe) / 0,15 $ (hors pointe) | 1,20 $ / 0,60 $ | cache 0,006 $ / 0,003 $ |
| Kimi K3.1 Pro | 2 $ | 10 $ | cache 0,20 $ |
| Kimi K3 | 3 $ | 15 $ | |
| GLM-5.3 | 1,40 $ | 4,40 $ | texte seulement |
| GLM-5.3-Flash | 0,15 $ | 0,50 $ | |
| GLM-5.4 | non relevé | non relevé | annonce du 2026-11-23 |
| Qwen3.8-Max | 2 $ | 6 $ | |
| MiniMax M3 | dépend de la longueur d'entrée | idem | grille non détaillée ici |
| Muse Spark 1.3 | 1,25 $ | 4,25 $ | offre « contributor » : 0,10 $ / 0,20 $ (données d'entraînement) |

**Ces prix sont ceux des éditeurs.** Les passerelles configurées annoncent des remises
(« up to 80 % », « 20–40 % ») dont les montants réels ne sont pas vérifiables sans appel.

---

## 6. Écarts et anomalies de configuration

Constats issus de la seule lecture du fichier, sans exécution. Aucun correctif n'a été
appliqué pendant l'audit ; le seul correctif (C-04) l'a été après coup, le 2026-12-05, sur
instruction du propriétaire (§12.5).

| # | Gravité | Constat | Preuve | Statut |
|---|---|---|---|---|
| C-01 | **Majeur (sécurité)** | Les 12 clés API sont stockées **en clair** dans `opencode.json` et dans `opencode.json.bak` ; aucune indirection `${env:…}`. Une copie du fichier suffit à exfiltrer tous les accès. | `options.apiKey` présent et littéral sur les 12 fournisseurs ; permissions 600 sur le fichier et sa copie | VÉRIFIÉ |
| C-02 | **Majeur (confidentialité)** | `coarena` déclare stocker **chaque requête et chaque réponse**, indépendamment du réglage du client. Sept entrées `provider` pointent vers cet hôte. Du code SentinelX ou des données clients y transiteraient et seraient conservés. | « Every request and response is stored, whatever your client's store setting says. » (doc Coarena) ; 7 providers `coarena*` | VÉRIFIÉ (doc) / DÉDUIT (usage) |
| C-03 | Majeur (traçabilité) | `model` et `small_model` globaux référencent `opencode/…`, fournisseur **absent** du fichier. Le modèle effectivement utilisé par défaut n'est pas déterminé par cette configuration. | `model = opencode/deepseek-v4.1-flash-free` ; `provider` ne contient pas de clé `opencode` | VÉRIFIÉ |
| C-04 | Majeur (compatibilité) — **corrigé le 2026-12-05** | `cometapi` déclarait `https://cometapi.com`, alors que la documentation officielle fixe la base URL à `https://api.cometapi.com/v1` : l'hôte était le site vitrine et non le sous-domaine d'API, et le chemin versionné manquait. Tous les appels partaient vers le mauvais hôte. Corrigé en `https://api.cometapi.com/v1`. | `options.baseURL` (avant/après) ; `apidoc.cometapi.com/overview/important-guidelines` (« The OpenAI-compatible base URL is: api.cometapi.com/v1 »), `apidoc.cometapi.com/guides/change-base-url-to-cometapi` | VÉRIFIÉ (doc) / CORRIGÉ (appliqué) / NON TESTÉ (aucun appel API) |
| C-05 | Majeur (compatibilité) | `gpt-6.1-terra` exige l'**API Responses** pour l'appel d'outils, et `grok-4.7` est catalogué **Responses API** uniquement. Or le SDK déclaré (`@ai-sdk/openai-compatible`) cible par défaut les Chat Completions. L'usage agentique de ces deux modèles est incertain. | doc OpenAI (`Tool calling requires the Responses API`) ; doc xAI (`APIs: Responses API`) | VÉRIFIÉ (doc) / NON CONFIRMÉ (comportement passerelle) |
| C-06 | Mineur (redondance) | Sept entrées distinctes pour un seul hôte `coarena.ai` (`coarena`, `coarena-perso`, `coarena3`…`coarena8`), dont six déclarent exactement le même modèle unique. Aucun gain fonctionnel, surface d'erreur et de fuite multipliée. | inventaire §2 | VÉRIFIÉ |
| C-07 | Mineur (cohérence) | `grok-4.7` : `limit.input = 50000` et `limit.output = 450000` pour un contexte de 500 000. La documentation xAI annonce « pas de limite de sortie texte » et ne mentionne pas de plafond d'entrée à 50K. | `provider.arena.models.grok-4.7.limit` | NON CONFIRMÉ |
| C-08 | Mineur (cohérence) | `deepseek-v4p1-flash` : sortie déclarée 64 000 alors que la documentation officielle donne 384 000. Limite sous-estimée : bridage volontaire ou passerelle plus restrictive. | config vs `api-docs.deepseek.com` | VÉRIFIÉ (écart) |
| C-09 | Mineur (cohérence) | Quatre modèles n'ont **aucune** limite déclarée (`gpt-6.2-astra` et `grok-4.7` chez `kiroFreemodel`, `qwen3.8-omni-flash`, `glm-5.4`). L'outil ne peut pas dimensionner les requêtes. | inventaire §3.2 | VÉRIFIÉ |
| C-10 | Information | `claude-haiku-4-5-20251001` est déclaré **sans** raisonnement ; `minimax-m3` est limité à 512 000 (minimum garanti) alors que le modèle annonce 1M. Deux choix conservateurs, cohérents mais sous-optimaux. | config vs docs | VÉRIFIÉ |
| C-11 | Information | `kiroFreemodel` applique des multiplicateurs de quota (`1x`, `1.5x`, `2x`) : le coût réel en jetons diffère du tarif éditeur. | noms déclarés | DÉCLARÉ |
| C-12 | Information | `muse-spark-1.3` propose une offre « contributor » à 0,10 $ / 0,20 $ dont les données servent à améliorer les produits. Économique, mais **incompatible** avec du code SentinelX. | doc Meta | VÉRIFIÉ |

---

## 7. Évaluation par type de travail

Aucune évaluation comportementale n'a été réalisée. Les recommandations croisent
**capacités vérifiées**, **position tarifaire** et **contraintes SentinelX**. Le niveau de
confiance porte sur la documentation, pas sur l'exécution.

### 7.1 Architecture et conception technique

- **Recommandé :** `claude-opus-5-5` (Arena) — 1M de contexte, réflexion adaptative, 4 $ / 20 $, modèle par défaut recommandé par Anthropic pour la plupart des charges.
- **Alternative :** `gpt-6.2-astra` — le plus capable d'OpenAI, 8 $ / 40 $.
- **Avantages :** contexte suffisant pour une spécification entière + le code concerné ; raisonnement soutenu.
- **Limites :** tarif élevé ; sortie plafonnée à 128K ; aucune vérification que la passerelle honore 1M.
- **Confiance :** moyenne-haute (documentation ferme, comportement non testé).
- **À éviter :** `coding-router-preview` (le modèle réel n'est pas traçable).

### 7.2 Développement et implémentation Python

- **Recommandé :** `claude-sonnet-5-5` — 2 $ / 10 $, 1M, bon compromis capacité/coût pour du code Python discipliné (typage, `Finding`, `core/logger.py`).
- **Alternative :** `gpt-6.2-sol` (2 $ / 10 $) ; `gpt-6.1-sol` à capacité proche d'Astra pour un cinquième du prix.
- **Économique :** `deepseek-v4.1-flash-1017` hors pointe (0,15 $ / 0,60 $), vision et poids MIT.
- **Limites :** aucun de ces modèles ne connaît les règles SentinelX ; la qualité dépend du prompt et de la revue, pas du modèle.
- **Confiance :** moyenne.

### 7.3 Analyse et correction de bugs complexes

- **Recommandé :** `claude-opus-5-5`, puis `gpt-6.2-astra` en second avis.
- **Alternative :** `claude-fable-5-1` pour les cas extrêmes, **uniquement hors cybersécurité** (garde-fous).
- **Avantages :** raisonnement long, contexte d'un million de jetons pour lire la chaîne complète d'un bug.
- **Limites :** coût ; risque de sur-correction ; la lecture seule et la revue restent obligatoires.
- **Confiance :** moyenne.

### 7.4 Analyse de sécurité et revue de code

- **Recommandé :** `gpt-6.2-astra` ou `claude-opus-5-5`, en **famille croisée** avec l'implémenteur.
- **Alternative :** `grok-4.7` (function calling agentique, revendication éditeur de minimiser les hallucinations — revendication non vérifiée).
- **À exclure :** `claude-fable-5`, `claude-fable-5-1`, `claude-fable-5.2` — garde-fous « cyber » pouvant annuler la tâche ; l'accès non bridé (Mythos) exige une vérification d'organisation dont SentinelX ne dispose pas.
- **Limites :** aucun modèle ne remplace une revue humaine sur un outil de cybersécurité ; les données ne doivent pas transiter par `coarena`.
- **Confiance :** moyenne-haute sur l'exclusion de Fable (documentée), moyenne sur le classement.

### 7.5 Revue indépendante des livraisons

- **Principe non négociable :** le reviewer doit être d'une **autre famille** que l'implémenteur, et ne jamais être le même agent.
- **Recommandé :** implémentation Anthropic → revue `gpt-6.2-astra` ; implémentation OpenAI → revue `claude-opus-5-5` ; arbitrage supplémentaire possible par `grok-4.7`.
- **Avantages :** angles d'erreur décorrélés ; contexte suffisant pour relire un diff entier.
- **Limites :** aucun modèle ne peut signer une acceptation ; la décision reste au propriétaire.
- **Confiance :** haute sur le principe, moyenne sur la qualité comparée.

### 7.6 Tests, debugging et vérification

- **Recommandé :** `claude-sonnet-5-5` ou `deepseek-v4.1-flash-1017` hors pointe.
- **Alternative :** `gemini-3.8-flash` (0,75 $ / 3,75 $, avant le doublement tarifaire de janvier 2027).
- **À manier avec précaution :** `gpt-6.1-terra` (1 $ / 5 $) — économique, mais son appel d'outils exige l'API Responses, non garantie via une passerelle compatible Chat Completions.
- **Limites :** la vérification réelle est mécanique (`pytest`, §11) ; le modèle aide à lire les échecs, il ne les corrige pas seul.
- **Confiance :** moyenne.

### 7.7 Analyse de documentation volumineuse

- **Recommandé :** `kimi-k3.1-pro` (`freeaiapikey`) — 1M de contexte à 2 $ / 10 $, sorties structurées, function calling, très bon rapport contexte/prix.
- **Alternative :** `gemini-3.8-flash` (1M, 0,75 $ / 3,75 $) ; `qwen3p8-max` (1M, 2 $ / 6 $, entrée vidéo, recherche web non prise en charge).
- **Spécialisé :** `minimax-m3` pour documents visuels/vidéo (multimodal natif), `muse-spark-1.3` accepte PDF/vidéo/audio mais son offre économique implique l'usage des données pour l'entraînement.
- **Limites :** au-delà de 272K d'entrée, OpenAI facture 2× l'entrée ; les plafonds réels des passerelles sont inconnus.
- **Confiance :** moyenne-haute.

### 7.8 Planification et découpage de tickets

- **Recommandé :** `gpt-6.2-sol` ou `claude-sonnet-5-5` (2 $ / 10 $), bon équilibre rédaction/raisonnement.
- **Économique :** `gpt-6-luna` (0,10 $ / 0,50 $), `claude-haiku-5-5` (à partir de 0,10 $ / 0,50 $).
- **Limites :** la structure de tickets SentinelX (statuts, critères d'acceptation, impacts documentaires) doit être fournie en contexte ; aucun modèle ne décide seul de la feuille de route (§12).
- **Confiance :** moyenne.

### 7.9 Tâches courantes, rapidité et faible coût

- **Recommandé :** `deepseek-v4.1-flash-1017` **hors pointe** (0,15 $ / 0,60 $) — meilleur coût par jeton utile de l'inventaire.
- **Alternatives :** `glm-5.3-flash` (0,15 $ / 0,50 $, texte+image+vidéo, MIT), `gpt-6-luna` (0,10 $ / 0,50 $), `claude-haiku-5-5`.
- **Spécialisé texte pur :** `glm-5p3` (1,40 $ / 4,40 $, **texte seulement**, réflexion non désactivable) — à réserver au raisonnement textuel.
- **Limites :** ce sont des modèles de volume ; ne pas leur confier de revue de sécurité ou d'arbitrage d'architecture.
- **Confiance :** moyenne-haute.

### 7.10 Travail multi-agents et utilisation d'outils

- **Recommandé :** `claude-sonnet-5-5` ou `gpt-6.2-sol` — function calling documenté, contexte large, coût maîtrisé.
- **Alternative :** `kimi-k3.1-pro` (function calling + sorties structurées, 2 $ / 10 $).
- **Routage automatique :** `coding-router-preview` fonctionne, mais délègue le choix du modèle et casse la traçabilité ; ses trois variantes d'effort sont désactivées.
- **Limites :** `grok-4.7` et `gpt-6.1-terra` dépendent de l'API Responses ; `qwen3p8-max` n'expose ni recherche web ni batch.
- **Confiance :** moyenne.

---

## 8. Matrice finale de recommandation

| Type de travail | Modèle recommandé | Fournisseur | Alternative | Justification |
|---|---|---|---|---|
| Architecture complexe | `claude-opus-5-5` | `arena` | `gpt-6.2-astra` | Qualité du raisonnement, 1M de contexte, 4 $ / 20 $ |
| Implémentation Python | `claude-sonnet-5-5` | `arena` | `gpt-6.2-sol` / `deepseek-v4.1-flash-1017` | Qualité du code à coût maîtrisé |
| Bugs complexes | `claude-opus-5-5` | `arena` | `gpt-6.2-astra` | Diagnostic long, contexte étendu |
| Audit de sécurité | `gpt-6.2-astra` | `arena` | `claude-opus-5-5`, `grok-4.7` | Rigueur ; Fable exclu (garde-fous cyber) |
| Revue indépendante | famille croisée : `gpt-6.2-astra` ou `claude-opus-5-5` | `arena` | `grok-4.7` | Capacité critique et décorrélation des erreurs |
| Tests et debugging | `claude-sonnet-5-5` | `arena` | `deepseek-v4.1-flash-1017` (hors pointe), `gemini-3.8-flash` | Diagnostic à coût modéré |
| Documentation volumineuse | `kimi-k3.1-pro` | `freeaiapikey` | `gemini-3.8-flash`, `qwen3p8-max` | 1M de contexte au meilleur prix |
| Planification / tickets | `gpt-6.2-sol` | `arena` | `claude-sonnet-5-5`, `gpt-6-luna` | Rédaction structurée, coût contenu |
| Tâches courantes | `deepseek-v4.1-flash-1017` (hors pointe) | `arena` | `glm-5.3-flash`, `gpt-6-luna` | Rapidité et coût |
| Multi-agents / outils | `claude-sonnet-5-5` | `arena` | `gpt-6.2-sol`, `kimi-k3.1-pro` | Function calling fiable, contexte large |

---

## 9. Classification d'usage

Ces catégories sont des **recommandations d'usage**, pas des caractéristiques officielles
des fournisseurs.

### Premium — tâches complexes ou à fort enjeu

`claude-fable-5.2` / `claude-fable-5-1` (hors cybersécurité), `claude-opus-5-5`,
`gpt-6.2-astra`, `gpt-6-astra`.
Usage : architecture, arbitrage, bug inextricable, revue à fort risque. Coût élevé,
à réserver aux points de décision.

### Standard — développement et analyse habituels

`claude-sonnet-5-5`, `claude-sonnet-5`, `gpt-6.2-sol`, `gpt-6.1-sol`, `gpt-6-sol`,
`grok-4.7`, `grok-4.6`, `qwen3p8-max`, `kimi-k3.1-pro`, `gemini-3.8-flash`,
`glm-5.4` (tarif à confirmer), `minimax-m3`, `muse-spark-1.3` (offre non-contributor).
Usage : implémentation quotidienne, revue courante, documentation.

### Économique — tâches répétitives et peu complexes

`deepseek-v4.1-flash-1017` (hors pointe), `glm-5.3-flash`, `gpt-6-luna`,
`claude-haiku-5-5`, `gpt-6.1-terra` (si l'outillage Responses est disponible),
`qwen3.8-omni-flash` (limites à confirmer).
Usage : résumés, renommage, tri, extraction, premiers jets.

### Spécialisé — capacité nettement distincte

| Modèle | Spécialité | Réserve |
|---|---|---|
| `coding-router-preview` | routage automatique par requête | traçabilité impossible, raisonnement désactivé |
| `claude-fable-5*` | raisonnement long et codage de pointe | garde-fous cyber ; inadapté à la sécurité |
| `qwen3p8-max` | entrée vidéo, documents très longs | pas de recherche web ni de batch |
| `minimax-m3` | multimodal natif, usage d'ordinateur, 1M | contexte déclaré bridé à 512K |
| `kimi-k3.1-pro` | 1M de contexte à bas prix | passerelle revendeuse |
| `muse-spark-1.3` | PDF/vidéo/audio en entrée | offre économique = données d'entraînement |
| `glm-5p3` | texte pur, réflexion permanente | pas de vision, réflexion non désactivable |

---

## 10. Sécurité et confidentialité

| Risque | Détail | Recommandation |
|---|---|---|
| Clés en clair | 12 clés API littérales dans `opencode.json` et sa copie `.bak` | Déplacer vers des variables d'environnement (`${env:…}`) et supprimer la copie de sauvegarde — **non appliqué**, décision du propriétaire |
| Rétention | `coarena` stocke toute requête et toute réponse | Ne jamais y envoyer du code, des chemins, des journaux ou des données SentinelX |
| Revendeurs non affiliés | `freemodel.in` déclare revendre l'accès et n'être affilié à aucun éditeur ; `freeaiapikey`, `cometapi` sont des agrégateurs | Traiter toute passerelle comme non fiable pour du contenu sensible |
| Données d'entraînement | Offre « contributor » de `muse-spark` (0,10 $ / 0,20 $) | Exclure pour SentinelX |
| Traçabilité | `coding-router-preview`, top-level `opencode/*` non déclaré | Épingler explicitement le modèle de chaque tâche de revue |
| Échéance tarifaire | Gemini 3.8 Flash double au 2027-01-01 | Recalculer le budget avant cette date |
| Facturation longue | OpenAI : 2× entrée et 1,5× sortie au-delà de 272K | Plafonner le contexte des requêtes volumineuses |

---

## 11. Informations non vérifiées

1. **Disponibilité réelle** de chaque identifiant de modèle à travers chaque passerelle
   (aucun appel API effectué).
2. **Limites effectivement appliquées** par la passerelle, par opposition aux limites
   déclarées dans le fichier et à celles documentées par l'éditeur.
3. **Tarifs réellement facturés** : les remises annoncées par les revendeurs ne sont pas
   mesurables sans consommation.
4. **Compatibilité `grok-4.7` et `gpt-6.1-terra`** avec un client Chat Completions via
   `@ai-sdk/openai-compatible` (les deux sont documentés côté Responses API).
5. **Réponse réelle de `https://api.cometapi.com/v1`** : la valeur configurée correspond
   désormais à la base URL documentée (correction du 2026-12-05), mais aucun appel API n'a
   été effectué : joignabilité, éventuel 401 et comportement de la passerelle restent non
   vérifiés.
6. **Résolution de `opencode/deepseek-v4.1-flash-free` et `opencode/mimo-v2.6-flash-free`**,
   fournisseur absent du fichier.
7. **Tarif et limites de `glm-5.4`**, limites de `qwen3.8-omni-flash` et de
   `muse-spark-1.3` en sortie.
8. **Qualité comparée** des modèles sur les tâches SentinelX : aucune évaluation n'a été
   menée ; les classements du §7 reposent sur la documentation, le tarif et les
   contraintes du projet, pas sur des mesures.

---

## 12. Recommandations

Seule la recommandation n° 5 (C-04, base URL `cometapi`) a été appliquée, le 2026-12-05,
sur instruction du propriétaire. Les neuf autres restent à décider : `opencode.json` n'a
subi aucune autre modification.

1. **Réduire la surface** : conserver `arena` comme fournisseur principal (29 modèles,
   formats OpenAI et Anthropic) et une seule entrée `coarena` si elle est réellement
   utilisée ; retirer les six doublons `coarena3`…`coarena8`.
2. **Ne pas router de données SentinelX** par `coarena` (rétention systématique) ni par une
   offre « contributor ».
3. **Sortir les clés du fichier** : indirection par variables d'environnement, rotation des
   clés exposées, suppression de `opencode.json.bak`.
4. **Épingler les modèles par tâche** : éviter `coding-router-preview` pour toute revue ou
   tout constat destiné à un rapport.
5. **`cometapi` — corrigé le 2026-12-05** : `https://cometapi.com` remplacé par
   `https://api.cometapi.com/v1` (sous-domaine d'API + chemin versionné), conformément à
   `apidoc.cometapi.com`, sur instruction explicite du propriétaire. Modification unique :
   `provider.cometapi.options.baseURL` ; aucune autre valeur du fichier n'a changé, et la
   sauvegarde `opencode.json.bak` est restée intacte.
6. **Compléter les limites manquantes** pour les quatre modèles sans contexte ni sortie.
7. **Éviter Fable pour la sécurité** ; préférer `gpt-6.2-astra` ou `claude-opus-5-5`, et
   toujours croiser la famille avec celle de l'implémenteur.
8. **Exploiter les plages hors pointe** DeepSeek pour les traitements de volume.
9. **Anticiper le doublement** du tarif Gemini 3.8 Flash au 1ᵉʳ janvier 2027.
10. **Ne rien changer sans décision** : toute modification de répartition des modèles est
    une décision du propriétaire, distincte de cette évaluation.

---

## 13. Sources officielles consultées

| Éditeur | Source |
|---|---|
| Anthropic | `platform.claude.com/docs/en/models/overview`, fiches `fable-5`, `fable-5-1`, `opus-5-5` ; `anthropic.com/claude-fable-and-mythos-5-1` ; `docs.aws.amazon.com/bedrock/.../model-card-anthropic-claude-fable-5-1.html` |
| OpenAI | `developers.openai.com/api/docs/models`, `.../pricing`, fiches `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6.1-sol`, `gpt-6.1-terra`, `gpt-6-luna`, `gpt-6-sol` ; `openai.com/index/introducing-gpt-6-1-sol/` |
| xAI | `docs.x.ai/developers/models`, `.../pricing`, `.../grok-4-6`, `.../grok-4-7`, `.../release-notes` |
| Google | `docs.cloud.google.com/gemini-enterprise-agent-platform/.../muse-spark-1-3` ; comparaison tarifaire Gemini 3.8 Flash |
| DeepSeek | `api-docs.deepseek.com/quick_start/pricing/?model=deepseek-flash`, `.../updates` |
| Moonshot / Kimi | `kimi.ai/blog/kimi-k3-1-pro`, `platform.kimi.ai`, `alibabacloud.com/help/en/model-studio/kimi-k3-1-pro` |
| Z.ai (GLM) | `z.ai/blog/glm-5.4` ; fiches GLM-5.3 et GLM-5.3-Flash |
| Alibaba (Qwen) | `alibabacloud.com/help/en/model-studio/qwen3-8-max`, `qwen.ai/blog?id=qwen3.8` |
| MiniMax | `minimax.io/models/text/m3`, `minimax.io/blog/minimax-m3` |
| Meta | `dev.meta.ai/models/muse-spark`, `dev.meta.ai/docs/models` |
| Passerelles | `platform.arena.ai/docs/api`, `coarena.ai/docs`, `coarena.ai/developers`, `freemodel.in/about`, `freeaiapikey.com`, `apidoc.cometapi.com` (`/overview/important-guidelines`, `/overview/quick-start`, `/quickstarts/text/openai-compatible-api`, `/guides/change-base-url-to-cometapi`), `cometapi.com/quickstart` |

---

## 14. Conclusion

La configuration est **riche mais fragile** : 59 modèles atteignables, dont les meilleurs
modèles de raisonnement et de codage du moment, mais **aucun accès direct à un éditeur**,
des clés en clair, sept entrées redondantes vers un hôte qui conserve tout, deux modèles
par défaut non résolus par le fichier. L'endpoint mal formé de `cometapi` (hôte hors
documentation, sans chemin versionné) a été corrigé le 2026-12-05 en
`https://api.cometapi.com/v1`, sans appel de vérification.

Pour SentinelX, l'usage recommandé est donc : `arena` comme passerelle principale,
`claude-opus-5-5` et `gpt-6.2-astra` pour les points de décision, `claude-sonnet-5-5` pour
l'implémentation, `deepseek-v4.1-flash-1017` hors pointe et `gpt-6-luna` pour le volume,
`kimi-k3.1-pro` pour la documentation longue, `claude-fable-5*` exclu des tâches de
sécurité, et `coarena` exclu de toute donnée du projet.

Seule la recommandation n° 5 (base URL `cometapi`) a été appliquée, le 2026-12-05, sur
instruction du propriétaire. La répartition réelle des modèles relève d'une décision
distincte du propriétaire.

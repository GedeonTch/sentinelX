"""sxag/harness/c06_linux — Lot 4B : validation Linux réelle du C06 (C8 §7.4).

Ce sous-paquet implémente la méthode de référence de C8 §7.4 / plan C.2.2 :
compte système ephemere `c06-<uuid>`, lanceur root unique, verrou exclusif
root, groupe de contrôle systemd dédié (`Delegate=no`), base SQLite temporaire
isolée, corrélation des événements par delta d'identifiants (`E_before`,
`E_after`, `E_new`), collecte des preuves et nettoyage fail-closed.

Modèles :

- `installer` : installation root du lanceur + règle d'élévation étroite.
- `launcher`  : script autonome installé (`/usr/local/sbin/sxag-c06-run`) qui
  orchestre les treize étapes de la méthode.
- `driver`    : script autonome exécuté sous le compte du run dans le scope ;
  pilote la vraie pipeline SentinelX et écrit la preuve signée.
- `proof`     : schéma strict de la preuve, classification A/B/C, verdicts.
- `verify`    : juge final exécuté par le lanceur ; écrit le verdict.
- `bridge`    : pont vers le schéma RunResult du harnais (`control_row`).

Le harnais Lot 4A (MOCK) conserve son C06 `BLOCKED` : IC-T11 interdit de lever
ce statut sans run réel sur le tuple déclaré. C'est ce run réel que produit ce
sous-paquet ; `bridge.control_row_from_proof()` est le point d'intégration
d'un futur RunResult Lot 4B avec le verdict vérifié.

Aucune dépendance hors bibliothèque standard. Python 3.11+.
"""

from . import constants, proof  # noqa: F401  (importés pour les tests et le CLI)

__all__ = ["constants", "proof"]
# Environnement plateforme et privilèges locaux

`platform_runtime.py` regroupe deux diagnostics locaux read-only :

- `privilege_snapshot()` lit les identifiants et indices de capacités Linux,
  ainsi que `ping_group_range` et la présence éventuelle d'une file capability
  sur Nmap. Les valeurs inconnues restent `None` et sont signalées dans
  `errors`.
- `build_tool_env()` prépare l'environnement d'un sous-processus local en
  préservant le PATH utile et les variables temporaires, en filtrant les
  variables de chargement/Python/sudo sous Linux et en préservant les variables
  système sous Windows.

Les capacités du processus et les file capabilities sont des **indices de
 disponibilité seulement**, jamais une preuve que Nmap ou Scapy réussiraient un
scan réel. Le module ne lance aucun scan, n'envoie aucun paquet, ne crée aucun
fichier, ne lance pas `sudo`, ne modifie aucun xattr et ne définit jamais
`NMAP_PRIVILEGED`.

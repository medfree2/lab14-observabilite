# Rapport du Lab 14 — Observabilité et traitement des incidents

## Objectif

Vérifier la disponibilité et expliquer les erreurs des trois API en croisant métriques, journaux et traces. Le [README](README.md) décrit le démarrage, les services et les cinq captures. La [validation exécutée](docs/VALIDATION.md) relie chaque scénario à sa preuve.

## Architecture de collecte

```mermaid
flowchart TD
 A["API Spring, Express et Laravel"] --> P["Prometheus : métriques et alertes"]
 A --> L["Alloy puis Loki : journaux JSON"]
 A --> T["Tempo : traces OTLP"]
 P --> G["Grafana : tableaux de bord"]
 L --> G
 T --> G
 P --> N["Alertmanager puis récepteur local"]
```

Les métriques quantifient un symptôme, les journaux décrivent les événements et une trace suit une requête entre services. Les identifiants de trace restent dans le contenu des logs et non dans des labels Loki à forte cardinalité.

## Résultats effectivement vérifiés

La [validation source](docs/VALIDATION.md) a exécuté les tests Spring 4, Express 6 et PHPUnit 4 puis la pile Docker.

| Vérification | Résultat |
| --- | --- |
| Prometheus | Trois cibles disponibles |
| Charge Express | 6 000 requêtes en 59,99 s, 100,01 req/s, aucune erreur |
| Trace | Appel Express vers Spring retrouvé dans Tempo |
| Journaux | Logs des trois API et erreur Spring retrouvés dans Loki |
| Incident Spring | Erreur 500 volontaire et alerte 5xx |
| Arrêt Laravel | Alerte d’indisponibilité |
| Notification | Les deux alertes reçues par le récepteur local |
| Rétablissement | Trois cibles disponibles après redémarrage |

La suite supplémentaire [contrat HTTP](verification/contrat_http.py) ajoute 54 contrôles avant les incidents. Le port Express est 3001 ; le port 3000 appartient à Grafana. Les résultats futurs de cette suite sont distincts des preuves historiques ci-dessus.

## Procédure d’analyse d’un incident

1. Ouvrir les cibles Prometheus : si `up` vaut 0, vérifier le service, son réseau et son endpoint de collecte.
2. Pour une cible disponible mais lente, comparer débit, histogrammes de latence et consommation mémoire.
3. Pour des erreurs 5xx, rechercher les événements du service et de la période dans Loki.
4. Corréler l’identifiant de trace avec Tempo pour voir les services traversés ; un span local seul ne prouve pas une trace distribuée.
5. Rétablir le service puis attendre les nouvelles collectes pour vérifier le retour des trois cibles.

L’alerte disponibilité attend 15 s. L’alerte 5xx utilise une fenêtre de 5 min puis une attente de 30 s. Ces paramètres ne représentent pas le même délai. L’alerte mémoire attend 2 min au-delà de 85 % de la limite Node ; elle est configurée mais n’a pas été déclenchée artificiellement.

## Sécurité et limites

Les services de démonstration sont liés à l’interface locale. Alloy lit uniquement des volumes de logs et n’accède pas au socket Docker. Les événements n’incluent ni corps sensibles ni en-têtes d’autorisation. Les preuves publiées retirent les métadonnées privées d’infrastructure sans modifier les durées ou les relations de trace.

Le webhook vise le seul récepteur du Compose ; aucun message externe n’est envoyé. Les incidents sont activés uniquement dans le laboratoire et demandent la clé API. Le stockage local et la rétention de 24 heures conviennent à cette démonstration, pas à un historique de production.

## Conclusion

La pile permet de détecter un défaut, de retrouver ses événements, de corréler les appels et de vérifier le rétablissement. L’absence d’erreurs pendant la charge ne suffit pas à elle seule à établir un objectif de disponibilité. En production, il faudrait définir des SLO, adapter la rétention et le stockage, gérer les accès et mesurer plusieurs cycles de charge.

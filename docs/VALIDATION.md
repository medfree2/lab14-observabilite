# Validation réelle de l’observabilité

L’[exécution 47203680147](https://github.com/medfree2/lab14-observabilite/actions/runs/47203680147) a réussi le 3 décembre 2026 pour le commit `007766a85361ec1435d9cf0742621fd50a856196`.

Les tests Spring (4), Express (6) et PHPUnit (4) passent avant le démarrage Docker. Promtool valide la configuration et les trois règles d’alerte.

| Scénario | Résultat observé | Preuve |
| --- | --- | --- |
| Collecte Prometheus | Trois cibles disponibles | [Cibles](validation/01-cibles-disponibles.json) |
| Trace distribuée | Express appelle Spring ; trace retrouvée dans Tempo | [Trace](validation/02-trace-distribuee.json) |
| Charge réelle | 6 000 requêtes, 59,99 secondes, 100,01 req/s, 0 erreur | [Charge](validation/03-charge-100rps.json) |
| Incident Spring | Réponses 500 volontaires ; alerte 5xx déclenchée | [Alerte](validation/05-alerte-5xx.json) |
| Centralisation Loki | Erreur Spring retrouvée et logs des trois applications collectés | [Logs](validation/06-logs-erreur-loki.json) |
| Arrêt Laravel | Alerte d’indisponibilité déclenchée | [Alerte](validation/07-alerte-indisponibilite.json) |
| Notifications | Deux alertes reçues par le récepteur local | [Notifications](validation/08-notifications-locales.json) |
| Rétablissement | Trois cibles disponibles après redémarrage | [État final](validation/09-retablissement.json) |

Les cinq captures sont intégrées au README. La première vue Grafana conserve les premières collectes : les valeurs Spring se stabilisent dans la vue après charge. La réponse Tempo conserve les données de trace ; les attributs d’infrastructure du serveur de test ont été retirés avant publication. La capture contenant ces attributs n’est pas publiée.

Les erreurs 500 volontaires sont distinctes des erreurs de charge. L’alerte mémoire est configurée mais n’a pas été artificiellement déclenchée. Les notifications restent dans le laboratoire. Le Compose convient à une démonstration locale et ne constitue pas un hébergement permanent.

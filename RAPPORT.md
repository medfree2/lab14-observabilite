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


## Approfondissement du Lab 14 : PromQL, LogQL et décisions d’exploitation

Ce document complète les étapes 8, 15 et 19. Les requêtes ci-dessous utilisent les noms et labels du code du dépôt. Ce sont des procédures reproductibles ; les résultats historiques réellement exécutés sont liés dans la section « Preuves ». Aucun résultat numérique nouveau n’est inventé.

## Étape 8 — PromQL : des compteurs aux indicateurs

Ouvrir Prometheus sur http://localhost:9090, onglet Graph, puis utiliser une fenêtre couvrant la génération de charge. Un compteur ne mesure pas directement des requêtes par seconde : il faut calculer sa variation.

### 1. Disponibilité et absence de collecte

```promql
up{job=~"spring|express|laravel"}
```

Résultat attendu après démarrage : trois séries à 1. Une valeur 0 indique un échec de collecte. Une série absente peut indiquer une cible supprimée de la configuration ; ce n’est pas identique à une cible connue mais en panne.

```promql
absent(up{job="laravel"})
```

Cette deuxième requête produit une série à 1 si la cible Laravel n’existe plus dans les données de collecte. Une réponse vide signifie que la série existe. Pour une indisponibilité connue, utiliser `up{job="laravel"} == 0`.

### 2. Débit par application et méthode

```promql
sum by (application, method) (
  rate(http_requests_total{application=~"express|laravel"}[5m])
)
```

Unité : requêtes/seconde. `rate` traite les réinitialisations des compteurs après redémarrage. Appliquer `rate` avant `sum` conserve cette détection par série.

Pour Spring, le compteur Micrometer est différent :

```promql
sum by (application, method) (
  rate(http_server_requests_seconds_count{application="spring"}[5m])
)
```

Comparer les courbes sur le même intervalle. Les endpoints techniques et le trafic de supervision peuvent contribuer aux mesures selon les filtres de chaque instrument.

### 3. Pourcentage de réponses 5xx

```promql
100 *
sum(rate(http_requests_total{application="express",status=~"5.."}[5m]))
/
sum(rate(http_requests_total{application="express"}[5m]))
```

Ce rapport mesure les erreurs du trafic observé, pas la disponibilité sur une journée. Si aucun trafic n’existe, le dénominateur est nul : le ratio est indéfini. Une série 5xx peut aussi être absente avant la première erreur. Ne pas transformer automatiquement « aucune donnée » en « tout fonctionne ».

Pour Spring :

```promql
100 *
sum(rate(http_server_requests_seconds_count{application="spring",status=~"5.."}[5m]))
/
sum(rate(http_server_requests_seconds_count{application="spring"}[5m]))
```

Générer les 500 uniquement avec le scénario isolé existant, puis attendre plusieurs collectes. L’alerte du dépôt utilise un ratio de 0.05 ; le graphique en pourcentage affiche 5 pour le même seuil.

### 4. Latence moyenne, P95 et P99

```promql
sum(rate(http_request_duration_seconds_sum{application="express"}[5m]))
/
sum(rate(http_request_duration_seconds_count{application="express"}[5m]))
```

Unité : secondes. La moyenne peut masquer une petite proportion de requêtes très lentes.

```promql
histogram_quantile(
  0.95,
  sum by (le) (
    rate(http_request_duration_seconds_bucket{application="express"}[5m])
  )
)
```

Remplacer 0.95 par 0.99 pour le P99. Garder le label `le` lors de l’agrégation : il délimite les buckets cumulatifs. Les quantiles sont estimés à partir de ces bornes, pas calculés à partir de chaque durée exacte. Ne pas moyenner les P95 de plusieurs instances : agréger les buckets avant le calcul.

Pour une courbe par route, conserver également le label `route` dans `sum by (le, route)`. Les routes Express sont normalisées dans le middleware, ce qui évite une série par identifiant produit.

### 5. Mémoire et unités

```promql
process_resident_memory_bytes{application="express"} / 1024 / 1024
```

Résultat en Mio. La règle mémoire compare le RSS à 85 % de 512 Mio. Le RSS Node et le heap JVM ne mesurent pas exactement la même chose ; comparer leurs tendances et leurs limites respectives.

### 6. Nombre de réponses sur un intervalle

```promql
sum by (application, status) (
  increase(http_requests_total{application=~"express|laravel"}[5m])
)
```

`increase` donne une estimation sur la fenêtre et peut renvoyer une valeur non entière à cause de l’extrapolation entre collectes. Le nombre exact du générateur reste celui de son rapport de charge.

## Étape 15 — LogQL : explorer, filtrer et agréger

Dans Grafana Explore, sélectionner la source Loki et un intervalle couvrant le test. Alloy ajoute le label `application`. Les champs JSON sont extraits au moment de la requête ; ils ne deviennent pas automatiquement des labels indexés.

### 1. Sélectionner le service

```logql
{application="express"}
```

### 2. Filtrer les erreurs structurées

```logql
{application="spring"} | json | __error__="" | status >= 500
```

Le pipeline filtre les lignes dont le JSON et la comparaison sont valides. Il correspond au champ `status` du journal HTTP Spring utilisé par la validation. `__error__=""` écarte les erreurs de parsing ; il faut aussi les rechercher séparément pour repérer un changement de format.

### 3. Rechercher une route lente Express

```logql
{application="express"} | json | __error__="" | duration_ms > 250 | __error__=""
```

Le champ `duration_ms` est produit par le middleware Express. Le seuil porte sur des millisecondes, tandis que les histogrammes Prometheus utilisent des secondes. Le dernier filtre écarte une conversion numérique impossible. Examiner les lignes brutes si le résultat semble incomplet.

### 4. Retrouver une trace sans créer un label coûteux

```logql
{application="express"} | json | trace_id="<identifiant de trace observé>"
```

Remplacer la valeur par un identifiant réellement observé. Copier cet identifiant dans la recherche Tempo. Une requête non échantillonnée peut posséder un contexte sans trace exportée : l’absence dans Tempo ne prouve pas l’absence de requête.

### 5. Débit des erreurs dans les journaux

```logql
sum by (application) (
  rate({application=~"spring|express|laravel"} | json | __error__="" | status >= 500 | __error__="" [5m])
)
```

Unité : lignes de logs/seconde. Ce débit ne remplace pas automatiquement le compteur HTTP : une erreur peut générer plusieurs lignes, et une collecte retardée peut décaler leur visibilité.

### 6. Recherche textuelle de secours

```logql
{application="spring"} |= "500"
```

Cette recherche est moins précise : elle peut correspondre à une durée ou à une autre valeur. Préférer le champ structuré `status` lorsqu’il existe. Utiliser le filtre textuel avant `| json` lorsqu’une sous-chaîne spécifique permet de réduire le volume à analyser sans exclure des événements utiles.

### Parcours complet d’un incident

1. Fixer le même intervalle dans Prometheus et Grafana.
2. Repérer l’application et la hausse des 5xx.
3. Filtrer ses journaux JSON par statut puis par route.
4. Relever un identifiant de trace lorsqu’il existe.
5. Examiner les spans Express et Spring dans Tempo, puis leurs durées.
6. Après correction, vérifier cibles, taux d’erreur et logs de rétablissement.

## Étape 19 — Exercices corrigés et justifications

### Pourquoi les trois piliers sont-ils nécessaires ?

Les métriques détectent et quantifient le symptôme. Les logs décrivent les événements. Les traces expliquent le parcours entre services. Une hausse de latence sans erreur peut venir d’un appel SQL lent : croiser histogrammes HTTP et SQL, puis traces disponibles. Une corrélation temporelle reste une hypothèse, à confirmer par une expérience contrôlée.

### Comment choisir un SLI et un SLO ?

Proposition d’exercice, pas engagement déjà mesuré : SLI = réponses hors 5xx divisées par réponses éligibles ; SLO = 99.9 % sur 30 jours. Le budget d’erreur serait 0.1 % des requêtes éligibles. Définir explicitement les routes exclues, les fenêtres et le traitement des échecs avant l’application. Le test de 60 secondes ne permet pas de conclure à ce SLO mensuel.

### Comment détecter une dérive sans bruit excessif ?

Combiner ratio de 5xx, volume minimal de trafic et durée `for`. Un seuil sans volume minimal peut alerter sur une seule erreur. Une fenêtre trop longue masque un incident rapide ; une fenêtre courte est plus sensible aux petits volumes. Les règles actuelles de démonstration favorisent une détection visible rapidement.

### Pourquoi éviter les identifiants utilisateur dans les labels ?

Chaque combinaison de labels crée une série. Des identifiants non bornés multiplient mémoire, stockage et coût des requêtes. Conserver les routes normalisées dans les métriques et les identifiants de trace dans le contenu des logs. Ne jamais journaliser les clés API pour faciliter une corrélation.

### Que changer avec plusieurs réplicas Laravel ?

Le fichier de métriques verrouillé convient à plusieurs processus partageant le même stockage local. Plusieurs réplicas indépendants demandent une collecte par instance ou un stockage partagé adapté. Conserver un label d’instance, agréger les compteurs après `rate`, vérifier la cohérence des histogrammes. Un volume partagé seul ne constitue pas une architecture distribuée robuste.

### Comment vérifier une alerte ?

Tester sa syntaxe avec promtool, sa condition sur des données déterministes, son passage pending puis firing, son acheminement jusqu’au récepteur et son retour à l’état normal. Le dépôt prouve deux alertes déclenchées. L’alerte mémoire est configurée mais son déclenchement n’a pas été exécuté ; cette limite reste explicite.

### Quelle rétention et quelle sécurité ?

Le laboratoire conserve 24 heures. En production, choisir la rétention selon les besoins et obligations, chiffrer et contrôler les accès, limiter les champs collectés, prévoir sauvegarde et capacité. Les notifications actuelles restent dans le Compose ; aucun canal externe n’est revendiqué.

### Comment éviter de fausser le benchmark ?

Exécuter plusieurs cycles, séparer échauffement et mesure, relever CPU/mémoire et générateur, fixer versions et charge, publier erreurs et distributions. Le débit obtenu doit être mesuré. Les 6 000 requêtes réussies prouvent ce scénario, pas une capacité maximale.

## Preuves réellement exécutées et limites

- [Validation des incidents et rétablissement](VALIDATION.md)
- [Charge historique : 6 000 requêtes](validation/03-charge-100rps.json)
- [Erreur Spring retrouvée dans Loki](validation/06-logs-erreur-loki.json)
- [54 contrôles HTTP exécutés](verification-http/EXECUTION.md)
- [JUnit](rapports/spring.xml), [Node](rapports/express.xml), [PHPUnit](rapports/laravel.xml)

Les exemples avancés de ce document ne sont pas présentés comme de nouvelles mesures exécutées. Les cinq captures existantes proviennent des applications lancées et restent intégrées au README.

# LAB 14 — Monitoring, observabilité et centralisation des logs

Ce laboratoire supervise trois API **Spring Boot, Express.js et Laravel** avec Prometheus, Grafana, Loki/Alloy et Tempo. Il vérifie réellement la disponibilité, les métriques, les journaux, une trace distribuée, deux alertes et le rétablissement d’un service.

## 1. Installation, configuration et lancement

Prérequis : Git, Python 3 et Docker Desktop avec Compose, virtualisation active. Libérer les ports 3000, 3001, 8000, 8080, 9090, 9093, 3100 et 3200 avant le lancement.

```powershell
git clone https://github.com/medfree2/lab14-observabilite.git
cd lab14-observabilite
python scripts/setup.py
docker compose config --quiet
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
```

La préparation génère `.env` avec les paramètres MySQL, `API_KEY`, `APP_KEY` et `GRAFANA_PASSWORD`, sans les afficher. Un fichier existant est conservé. Ce fichier ne doit pas être versionné. Les ports sont liés à 127.0.0.1 ; les incidents restent dans ce laboratoire isolé.

| Service | Adresse locale | Utilisation |
| --- | --- | --- |
| Grafana | http://localhost:3000 | Compte admin, mot de passe local du .env |
| Prometheus | http://localhost:9090 | Cibles, requêtes PromQL et alertes |
| Spring | http://localhost:8080/swagger-ui/index.html | API et documentation |
| Express | http://localhost:3001/api-docs | API ; le port 3000 est réservé à Grafana |
| Laravel | http://localhost:8000/api/documentation | API et documentation |
| Loki | http://localhost:3100/ready | Disponibilité du stockage des logs |
| Tempo | http://localhost:3200/ready | Disponibilité du stockage des traces |
| Alertmanager | http://localhost:9093 | Regroupement et transmission des alertes |
| Récepteur local | http://localhost:8085 | Notifications reçues dans la démonstration |

Les routes produit conservent `Authorization: Bearer <API_KEY>`. Les métriques sont collectées par le réseau Compose. Les routes d’incident exigent également la clé et ne sont activées que par `LAB_INCIDENTS_ENABLED=true`.

## 2. Les trois piliers et l’architecture

| Pilier | Question traitée | Outils et exemple |
| --- | --- | --- |
| Métriques | Combien de requêtes, quel délai, quelles ressources ? | Prometheus, débit HTTP et mémoire |
| Journaux | Quel événement s’est produit et à quel moment ? | Logs JSON, Alloy et Loki |
| Traces | Quels services une requête a-t-elle traversés ? | OpenTelemetry, Micrometer Tracing et Tempo |

```mermaid
flowchart TD
 A["API Spring, Express et Laravel"] --> P["Prometheus : métriques et règles"]
 A --> L["Alloy puis Loki : journaux"]
 A --> T["Tempo : traces OTLP"]
 P --> G["Grafana : tableaux de bord"]
 L --> G
 T --> G
 P --> N["Alertmanager puis récepteur local"]
```

Prometheus collecte toutes les **5 secondes** et évalue les alertes toutes les 5 secondes. Les sources et dashboards Grafana sont provisionnés au démarrage : aucune configuration manuelle n’est nécessaire pour connecter Prometheus, Loki et Tempo.

## 3. Instrumentation et fichiers

| Technologie ou service | Mise en œuvre | Fichier principal |
| --- | --- | --- |
| Spring | Actuator, Micrometer, histogrammes HTTP, JVM et OTLP | [application.properties](spring-api/src/main/resources/application.properties), [pom.xml](spring-api/pom.xml) |
| Express | prom-client, compteurs HTTP, histogrammes HTTP/SQL, logs Pino et OpenTelemetry | [observability.js](express-api/src/observability.js) |
| Laravel | Middleware HTTP, temps SQL et métriques partagées entre processus | [PrometheusMetrics.php](laravel-api/app/Services/PrometheusMetrics.php) |
| Prometheus | Trois cibles et règles d’alerte | [prometheus.yml](observability/prometheus/prometheus.yml), [alerts.yml](observability/prometheus/alerts.yml) |
| Grafana | Dashboards et sources provisionnés | [Dashboards](observability/grafana/dashboards/), [sources](observability/grafana/provisioning/datasources/) |
| Journaux | Collecte de fichiers JSON et stockage Loki | [Alloy](observability/alloy/config.alloy), [Loki](observability/loki.yml) |
| Traces | Réception OTLP et stockage Tempo | [tempo.yml](observability/tempo.yml) |
| Notifications | Alertmanager vers le récepteur du Compose | [alertmanager.yml](observability/alertmanager.yml) |

Spring expose `/actuator/prometheus` ; Express et Laravel exposent `/metrics`. Les routes sont normalisées : chaque identifiant produit ne crée pas une série temporelle distincte.

Laravel conserve les métriques dans un fichier verrouillé pour les partager entre processus PHP-FPM. Le temps SQL Laravel représente le temps cumulé par requête HTTP. Il ne faut pas l’interpréter comme le temps moyen d’une instruction SQL. Plusieurs réplicas nécessiteraient un stockage partagé ou un collecteur adapté.

## 4. PromQL et lecture des tableaux de bord

Dans Grafana, ouvrir **Dashboards → Projet Backend - Observabilité → Backend — Métriques, logs et alertes**.

| Mesure | Requête ou interprétation |
| --- | --- |
| Disponibilité | `up{job=~"spring|express|laravel"}` : 1 si collecte réussie |
| Débit Express | `sum(rate(http_requests_total{application="express"}[1m]))` |
| Débit Spring | `sum(rate(http_server_requests_seconds_count{application="spring"}[1m]))` |
| Mémoire JVM | `sum(jvm_memory_used_bytes{area="heap"})` |
| Mémoire Node | `process_resident_memory_bytes{application="express"}` |
| Latence SQL Node P95 | `histogram_quantile(0.95,sum by(le)(rate(sql_query_duration_seconds_bucket{application="express"}[1m])))` |
| Alertes actives | `ALERTS{alertstate="firing"}` |

Les compteurs cumulés se lisent avec `rate` ou `increase`, pas comme un débit instantané. Les histogrammes permettent de suivre la distribution et les requêtes lentes. Le P95 ne se déduit pas de la moyenne. Une cible à 1 prouve que la collecte répond, pas que tous les parcours utilisateur respectent un objectif de latence.

## 5. Journaux, LogQL et corrélation

Alloy lit les fichiers JSON de trois volumes en lecture seule et les envoie à Loki. Il n’a pas accès au socket Docker. Dans Grafana Explore, sélectionner Loki puis utiliser :

```logql
{application=~"spring|express|laravel"}
```

Filtrer ensuite l’application, l’intervalle de temps et le statut de l’événement. Les événements JSON d’Express contiennent notamment méthode, route, statut, durée et identifiant de trace. Les journaux Spring permettent de retrouver l’erreur volontaire du scénario de validation.

Les identifiants de trace restent dans le corps des événements, sans devenir des labels Loki à forte cardinalité. Les logs n’incluent ni corps sensibles ni en-têtes d’autorisation.

## 6. Traces distribuées

La route Express `/api/lab/chain` appelle la santé Spring et propage le contexte de trace. La validation injecte un parent échantillonné, attend la trace dans Tempo et contrôle qu’elle contient les deux services.

Le taux normal d’échantillonnage est de **10 %**. Le parent échantillonné rend le test déterministe ; il ne transforme pas toutes les requêtes en traces. Le scénario prouve une trace Express vers Spring, pas l’instrumentation exhaustive de tous les accès SQL ni de tous les services.

La [preuve de trace publiée](docs/validation/02-trace-distribuee.json) retire les métadonnées d’infrastructure du runner. Les relations entre spans restent conservées.

## 7. Alertes et scénarios exécutés

| Alerte | Condition | Attente avant déclenchement |
| --- | --- | --- |
| BackendIndisponible | Une cible répond avec `up == 0` | 15 secondes |
| ErreursHTTP5xx | Plus de 5 % de 5xx sur une fenêtre de 5 minutes | 30 secondes |
| MemoireNodeElevee | RSS Node supérieure à 85 % de 512 Mio | 2 minutes |

La fenêtre de calcul et la durée `for` sont distinctes. Les règles sont vérifiées par **promtool**. Les alertes passent par Alertmanager et arrivent au récepteur local du Compose. Aucun courriel ni message externe n’est envoyé.

### Validation fonctionnelle et incidents

Depuis la racine :

```powershell
python scripts/valider-windows.py
```

Le script lit la clé localement, puis vérifie :

1. Trois cibles Prometheus disponibles et une trace Express vers Spring.
2. Charge Express pendant 60 secondes à 100 requêtes/seconde, avec contrôle du débit réellement obtenu.
3. Erreurs 500 volontaires de Spring et déclenchement de l’alerte 5xx.
4. Présence des logs des trois API et recherche de l’erreur dans Loki.
5. Arrêt Laravel, alerte d’indisponibilité et réception des deux notifications.
6. Redémarrage Laravel et retour des trois cibles disponibles.

La [validation détaillée](docs/VALIDATION.md) conserve les réponses réelles de chaque scénario. La charge historique documentée a produit **6 000 requêtes en 59,99 secondes, 100,01 req/s, aucune erreur**. Les erreurs 500 injectées sont distinguées des erreurs du test de charge.

L’alerte mémoire est configurée et validée syntaxiquement ; elle n’a pas été artificiellement déclenchée. Cette limite est explicitement conservée.

## 8. Tests exécutés, rapports et reproduction

L’[exécution complète du 4 décembre](docs/verification-http/EXECUTION.md) a réussi : suites applicatives, Docker, promtool, **54 contrôles HTTP**, puis incidents, alertes et rétablissement.

| Suite ou scénario | Résultat exécuté | Rapport |
| --- | --- | --- |
| JUnit / Spring | 4 tests, aucun échec | [XML](docs/rapports/spring.xml) |
| Node / Express | 6 tests, aucun échec | [XML](docs/rapports/express.xml) |
| PHPUnit / Laravel | 4 tests, aucun échec | [XML](docs/rapports/laravel.xml) |
| Contrat HTTP des trois API | 54 contrôles réussis | [JSON](docs/verification-http/resultats.json), [XML](docs/verification-http/contrat-http.xml) |
| Collecte, trace, charge, logs, alertes et rétablissement | Scénarios réussis | [Tableau et preuves](docs/VALIDATION.md) |

Les XML sont issus des artefacts natifs du même workflow ; seules les propriétés machine et sorties techniques annexes sont retirées, sans modification des cas, statuts ou durées. Les chemins absolus du runner ont été remplacés par des chemins relatifs au projet.

Pour rejouer uniquement le contrat fonctionnel après démarrage :

```powershell
$ligne = Get-Content .env | Where-Object { $_ -like "API_KEY=*" }
$env:API_KEY = $ligne.Substring(8)
$env:EXPRESS_PORT = "3001"
python verification/contrat_http.py
Remove-Item Env:API_KEY
Remove-Item Env:EXPRESS_PORT
```

Le [workflow de validation](.github/workflows/validation.yml) exécute les suites avant le build et les scénarios d’observabilité sans pause. Le JAR provient des tests de la même exécution. Les rapports sont conservés même en cas d’échec.

## 9. Diagnostic, réflexion et limites

Une cible indisponible demande de vérifier le conteneur, son réseau et le point de collecte. Une cible disponible mais lente demande de corréler débit, latence et ressources. Une erreur 5xx se recherche dans Loki, puis dans Tempo si un identifiant de trace existe. Après rétablissement, attendre plusieurs collectes et vérifier le retour des cibles.

```powershell
docker compose logs --tail 50 spring-api express-api laravel-php laravel-api
docker compose logs --tail 50 alloy loki tempo
docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose down
```

`down` conserve les volumes ; `down -v` efface volontairement les données du laboratoire. Les métriques, logs et traces ont une rétention de 24 heures. Leur stockage local convient à la démonstration. En production, définir des SLO, adapter la rétention et les droits d’accès, et séparer stockage et génération de charge.

Les trois piliers se complètent : les métriques localisent un symptôme, les logs décrivent ses événements et une trace corrèle les appels. Ni une absence d’erreurs sous charge ni une collecte réussie ne garantit seule la qualité de service.

## 10. Correspondance des 21 étapes

| Étapes | Réalisation et preuve |
| --- | --- |
| 1–3 : prérequis, piliers et architecture | Sections 1–2 et schéma de collecte |
| 4–6 : instrumentation des trois API | Section 3 et liens vers les sources |
| 7–8 : Prometheus et PromQL | Cibles, règles, exemples et interprétation en section 4 |
| 9–12 : Compose et Grafana | docker-compose.yml et dashboards provisionnés |
| 13–15 : Loki, collecte et exploration | Alloy sans socket Docker, LogQL et preuve de logs |
| 16 : traçage | Contexte propagé Express vers Spring et preuve Tempo |
| 17 : alertes | Trois règles, promtool et notifications locales |
| 18 : validation et charge | Scénarios exécutés, mesures et rapports |
| 19 : approfondissement et réflexion | Analyse et limites en section 9 |
| 20–21 : livrables, résumé et conclusion | README, configurations, rapports natifs, résultats et cinq captures |

Le [rapport d’architecture](RAPPORT.md) complète cette documentation.

## Captures après exécution

Cinq captures natives de Chromium sur les applications Docker réellement exécutées dans GitHub Actions. Environnement Linux.

[Exécution validée](https://github.com/medfree2/lab14-observabilite/actions/runs/47203680147) · commit `007766a85361ec1435d9cf0742621fd50a856196` · [résultats détaillés](docs/VALIDATION.md) · [provenance et empreintes](docs/preuves-captures/execution.json).

### Prometheus : les trois cibles disponibles

![Prometheus : les trois cibles disponibles](docs/captures/lab14-01.jpg)

### Grafana : premières collectes après démarrage

![Grafana : premières collectes après démarrage](docs/captures/lab14-02.jpg)

Cette première vue conserve l’état transitoire de démarrage : Spring apparaît encore à 0 et sa mémoire n’a pas encore de point affiché. La vue suivante, après charge, montre les trois API à 1 et les mesures JVM disponibles.

### Grafana : mesures après la charge réelle

![Grafana : mesures après la charge réelle](docs/captures/lab14-03.jpg)

### Prometheus : les deux alertes déclenchées

![Prometheus : les deux alertes déclenchées](docs/captures/lab14-04.jpg)

### Grafana et Loki : erreur Spring retrouvée

![Grafana et Loki : erreur Spring retrouvée](docs/captures/lab14-05.jpg)

La trace distribuée est vérifiée dans le [rapport de validation](docs/VALIDATION.md). Sa réponse JSON est conservée après retrait des métadonnées d’infrastructure du serveur de test.



## Exercices approfondis : étapes 8, 15 et 19

Le [guide PromQL, LogQL et exercices corrigés](docs/APPROFONDISSEMENT.md) détaille les taux de 5xx, P95/P99, unités, compteurs, absence de collecte, filtres JSON, corrélation Tempo, SLI/SLO, cardinalité, rétention et limites du benchmark. Les requêtes utilisent les métriques et champs du code ; les procédures à reproduire sont distinguées des preuves déjà exécutées.

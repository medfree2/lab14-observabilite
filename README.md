# Lab 14 — Monitoring et observabilité des API backend

## Rapport et vérification du contrat

Le [rapport complet de ce laboratoire](RAPPORT.md) explique les choix, les preuves d’exécution et les limites. La [suite HTTP complémentaire](verification/contrat_http.py) vérifie **54 contrôles** sur les trois API démarrées avec MySQL : accès refusés, validation, prix zéro, précision, relecture, PATCH, PUT et suppression. Les rapports JSON/XML sont conservés dans les artefacts de validation, sous `results/contracts/`. **Résultat exécuté : 54 contrôles réussis, aucun échec.** [Rapport JSON](docs/verification-http/resultats.json) · [Rapport XML](docs/verification-http/contrat-http.xml) · [Provenance](docs/verification-http/EXECUTION.md).

Ce projet reprend les trois API produit du Lab 13 et ajoute une supervision réelle : métriques Prometheus, dashboards Grafana, logs JSON centralisés dans Loki par Alloy, traces OpenTelemetry dans Tempo et alertes transmises à un récepteur local de démonstration.

## Démarrage sous Windows

Prérequis : Git, Python 3 et Docker Desktop avec Docker Compose. La virtualisation matérielle doit être active. Arrêter les autres labs utilisant les ports 8080, 8000 ou 3000 avant ce lancement.

```powershell
git clone https://github.com/medfree2/lab14-observabilite.git
cd lab14-observabilite
python scripts/setup.py
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
```

Les mots de passe MySQL, la clé API, la clé Laravel et le mot de passe Grafana sont générés dans `.env`. Le script conserve tout fichier `.env` existant. Ce fichier n’est pas versionné. Les services de démonstration écoutent uniquement sur l’interface locale ; aucune base ni interface de monitoring n’est publiée sur Internet.

| Service | Adresse locale | Utilisation |
| --- | --- | --- |
| Grafana | http://localhost:3000 | Compte `admin`, mot de passe `GRAFANA_PASSWORD` du `.env` |
| Prometheus | http://localhost:9090 | Cibles, requêtes PromQL et alertes |
| Spring | http://localhost:8080/swagger-ui/index.html | Documentation et essais HTTP |
| Express | http://localhost:3001/api-docs | Documentation ; le port 3000 est réservé à Grafana |
| Laravel | http://localhost:8000/api/documentation | Documentation de l’API |
| Loki | http://localhost:3100/ready | Disponibilité du stockage de logs |
| Tempo | http://localhost:3200/ready | Disponibilité du stockage de traces |
| Alertmanager | http://localhost:9093 | Regroupement et transmission locale des alertes |
| Récepteur local | http://localhost:8085 | Notifications de démonstration reçues |

## Instrumentation des applications

Spring utilise Actuator, Micrometer et le registre Prometheus sur `/actuator/prometheus`. Les durées HTTP et la mémoire JVM sont instrumentées. Micrometer Tracing et OpenTelemetry exportent les spans OTLP vers Tempo. Les journaux structurés sont écrits sur stdout et dans le fichier collecté par Alloy.

Express expose `/metrics` avec `prom-client`, un compteur HTTP et des histogrammes de latence HTTP et SQL. Les routes sont normalisées : un identifiant produit ne crée pas une nouvelle série temporelle. Pino émet des logs JSON sans corps, clés API ni en-têtes d’authentification. L’instrumentation OpenTelemetry est chargée avant Express et les clients HTTP.

Laravel expose `/metrics`. Un middleware mesure les requêtes et le temps SQL obtenu par l’écouteur Eloquent. Les compteurs et les compartiments d’histogramme sont conservés dans un fichier verrouillé, afin de partager les mesures entre requêtes et processus PHP-FPM. Ce stockage est adapté au laboratoire, avec un seul conteneur PHP ; Redis ou un collecteur dédié serait préférable pour plusieurs réplicas. Le temps SQL affiché est le temps SQL cumulé par requête HTTP, et non une moyenne par instruction SQL.

Les routes métier conservent leur authentification Bearer. Les points de collecte des métriques restent accessibles à Prometheus sur le réseau interne. La route d’incident Spring et la route de chaînage Express exigent également la clé API et ne sont activées que lorsque `LAB_INCIDENTS_ENABLED=true`.

## Configuration de la supervision

`observability/prometheus/prometheus.yml` collecte les trois API toutes les 5 secondes. Les sources Prometheus, Loki et Tempo et le dashboard sont provisionnés automatiquement dans Grafana. Ouvrir **Dashboards → Projet Backend - Observabilité → Backend — Métriques, logs et alertes**.

Alloy lit les fichiers JSON via trois volumes en lecture seule et les envoie à Loki. Il ne reçoit pas le socket Docker. Les identifiants de traces restent dans le contenu des journaux ; ils ne deviennent pas des labels Loki à forte cardinalité. Loki utilise un index TSDB et le schéma v13. Métriques, logs et traces sont conservés pendant 24 heures dans cette configuration locale.

La route `/api/lab/chain` d’Express appelle la santé Spring en propageant le contexte de trace. Une requête permet ainsi de vérifier une trace traversant deux services. Le taux d’échantillonnage est de 10 % ; le test injecte un contexte parent échantillonné pour une vérification déterministe.

## Alertes et notifications locales

| Alerte | Condition | Attente avant déclenchement |
| --- | --- | --- |
| `BackendIndisponible` | Une cible Prometheus ne répond plus | 15 secondes |
| `ErreursHTTP5xx` | Plus de 5 % de réponses 5xx sur une fenêtre de 5 minutes | 30 secondes |
| `MemoireNodeElevee` | RSS Node supérieure à 85 % de la limite de 512 Mio | 2 minutes |

Le délai d’attente et la fenêtre d’analyse sont deux paramètres distincts. Les alertes sont évaluées par Prometheus, visibles dans Prometheus et dans le panneau Grafana `ALERTS`, puis envoyées à Alertmanager. Son webhook vise uniquement `notification-sink` dans le Compose. Aucun courriel, message Slack ou webhook externe n’est envoyé.

## Validation après exécution

Depuis la racine du projet, sous PowerShell :

```powershell
python scripts/valider-windows.py
```

Ce script charge la clé API localement, sans l’afficher, puis vérifie successivement : trois cibles disponibles, une trace Node vers Spring dans Tempo, 60 secondes à 100 requêtes/seconde sur Express, l’erreur 500 volontaire de Spring, les logs des trois API dans Loki, l’alerte 5xx, l’arrêt du frontal Laravel, l’alerte de disponibilité, la réception des deux notifications locales et le rétablissement de Laravel. Le débit réellement obtenu est mesuré ; un résultat inférieur à 90 requêtes/seconde fait échouer la validation. Les 500 du scénario d’incident sont attendus et distingués des erreurs de charge.

Les résultats JSON réels sont écrits dans `results/observability`. Le script ne prétend pas avoir exécuté une étape simplement parce que sa commande existe.

En CI, le JAR Spring produit par les tests est téléchargé comme artefact du même workflow et copié dans la cible Docker `prebuilt`. Le lancement Windows utilise par défaut la cible `production`, qui compile les sources.

Le workflow `Validation observabilite` exécute les tests Java, Node et PHP, puis construit et démarre le Compose et effectue ces scénarios sans pause. Les journaux et résultats sont conservés en artefacts. Les [résultats vérifiés de la livraison](docs/VALIDATION.md) comprennent les mesures, les incidents, les alertes et le rétablissement.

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


## Commandes utiles

```powershell
docker compose logs --tail 50 spring-api
docker compose logs --tail 50 alloy loki tempo
docker compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose stop
docker compose up -d
```

`docker compose down` conserve les volumes. `docker compose down -v` efface volontairement les seules données de ce laboratoire. Les tests d’incident doivent rester dans cet environnement isolé. Pour des captures montrant les deux alertes, utiliser le script interactif et attendre sa seconde pause.

## Limites et approfondissement

Les images sont épinglées à des versions définies ; les dépendances doivent être réévaluées avant une mise en production. Le stockage local de Loki et Tempo et les ressources du Compose conviennent à une démonstration. Les alertes mémoire sont configurées mais le test n’alloue pas artificiellement presque toute la mémoire du conteneur. Une trace distribuée à deux services ne constitue pas une mesure de toutes les dépendances SQL. Les logs JSON apportent une recherche structurée et une corrélation plus simples, au prix d’un volume et d’un coût de traitement supplémentaires.

## Références

- [Consignes du Lab 14](https://mliaedu.toubkalit.com/student/courses/53/labs/515)
- [Métriques Spring Boot](https://docs.spring.io/spring-boot/3.5/reference/actuator/metrics.html)
- [Traçage Spring Boot](https://docs.spring.io/spring-boot/3.5/reference/actuator/tracing.html)
- [Instrumentation OpenTelemetry Node.js](https://opentelemetry.io/docs/zero-code/js/)
- [Collecte de fichiers avec Alloy](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.file/)
- [Règles d’alerte Prometheus](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)

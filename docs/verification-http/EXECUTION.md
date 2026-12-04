# Validation HTTP et observabilité

Exécution du 4 décembre 2026 : [workflow 47348431927](https://github.com/medfree2/lab14-observabilite/actions/runs/47348431927), commit `c51d316f42b9d46514138069c6e59e84d16c9771`.

**54 contrôles HTTP réussis, aucun échec : 18 pour Spring Boot, 18 pour Express et 18 pour Laravel.** Les rapports proviennent de l’artefact `observabilite-executee` de cette exécution réelle avec Docker et MySQL.

Les suites Spring, Express et PHPUnit, la validation Promtool et le scénario d’observabilité ont également réussi. Les incidents ont été exécutés après la validation fonctionnelle : charge, trace distribuée, erreur Spring, journaux Loki, deux alertes locales et rétablissement. La réussite de la suite HTTP seule n’est pas présentée comme une validation des alertes.

Les [résultats JSON](resultats.json) détaillent les statuts attendus et obtenus. Le [rapport XML](contrat-http.xml) contient les contrôles et leurs durées. Aucun en-tête d’authentification ni secret n’est conservé.

Les cinq captures et les preuves historiques d’observabilité restent associées à leur exécution source dans le README et dans [VALIDATION.md](../VALIDATION.md). Les traces brutes du nouveau runner ne sont pas republiées avec leurs métadonnées d’infrastructure.

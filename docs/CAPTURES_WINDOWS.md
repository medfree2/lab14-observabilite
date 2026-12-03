# Six captures après exécution sur Windows

Utiliser `Windows + Maj + S`, puis enregistrer en PNG. Garder l’adresse locale ou le terminal visible pour identifier l’exécution. Fermer la fenêtre contenant `.env`, le mot de passe Grafana ou la saisie de la clé API avant toute capture.

| Fichier à fournir | Écran à capturer | Moment |
| --- | --- | --- |
| `lab14-01.png` | PowerShell : `docker compose ps`, les services actifs | Après le démarrage |
| `lab14-02.png` | Prometheus, **Status → Target health**, trois API `UP` | Avant les incidents |
| `lab14-03.png` | Dashboard Grafana : débit HTTP et courbes après charge | Première pause du script Windows |
| `lab14-04.png` | Prometheus, **Alerts**, les alertes 5xx et indisponibilité en état `firing` | Seconde pause du script |
| `lab14-05.png` | Grafana **Explore**, source Loki, requête `{application="spring"} | json | status = 500` avec les lignes trouvées | Seconde pause |
| `lab14-06.png` | Grafana **Explore**, source Tempo, ouvrir l’identifiant de `results/observability/bilan.json` ou rechercher les services Express/Spring | Après la validation ; la trace est déjà exportée |

Si `bilan.json` n’est pas encore écrit à la seconde pause, finir la validation puis utiliser son `trace_id`. La trace reste consultable après le rétablissement de Laravel.

Le tableau de bord et les sources sont déjà provisionnés. Sur Grafana, se connecter avec le compte `admin` et le mot de passe local du `.env`. Le mot de passe ne doit pas apparaître dans les images.

Envoyer ces six fichiers dans le chat. Ils seront ajoutés dans `docs/captures/` puis affichés directement dans le README. Aucun lien d’image cassé n’est ajouté avant réception des fichiers.

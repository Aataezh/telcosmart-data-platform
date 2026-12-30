# Capitalisation sur l'ancien projet (aucune modification)

Référence fournie: https://github.com/Aataezh/telco-churn-bigdata-pipeline et rapport RapportBigData_Churn_Mardey_Mimiss_Zahidi.pdf. Le code de TelcoSmart est une nouvelle implémentation; aucun clone, fork, commit ou accès aux volumes historiques n'a été réalisé dans cette livraison.

| Élément historique | Reprise dans TelcoSmart |
|---|---|
| CSV IBM | Schéma de 21 champs repris conceptuellement; données synthétiques fournies |
| Producteur Kafka | Nouveau worker Transactional Outbox |
| HDFS / archivage | Nouveau script Structured Streaming → Parquet |
| Spark SQL | Nouveau script d'agrégation d'événements |
| Spark MLlib, churn_v1 | Non récupéré; nouveau pipeline sklearn fonctionnel |
| PostgreSQL et cinq vues | Modèle neuf, vues réécrites avec noms similaires |
| Power BI | Guide de connexion aux nouvelles vues; aucun PBIX livré |
| Docker Compose | Infrastructure indépendante, services nommés telcosmart |

Avant réutilisation du code/dataset historique : obtenir l'accord des contributeurs, vérifier licence dataset et dépôt, sauvegarder le modèle HDFS, noter commit SHA, versions, checksum, chemin et modifications. Ne pas récupérer le modèle d'un fichier non fiable. Pour intégrer Spark MLlib comme moteur : tester PipelineModel.load sur Spark 3.5.3, vérifier les transformations/19 features sans cible, écrire un adaptateur séparé avec version explicite, benchmark et protocole de validation; remplacer la route synchrone ou ajouter prediction_requests asynchrones. Tester les écritures idempotentes par ID événement + version modèle. Les anciens résultats ne sont pas transférés au nouveau modèle.

Le modèle historique GBT du rapport: accuracy 74,90 %, recall 79,57 %, precision 51,03 %, F1 62,18 %, AUC ROC 84,52 %, AUC PR 64,22 %. Repères historiques uniquement. Le nouveau dataset et le protocole différent rendent une comparaison directe non valide.

### Expérience Spark MLlib indépendante (optionnelle)
Le script `batch/train_spark_model.py` compare LR/RF/GBT sur une séparation Spark aléatoire 60/20/20, puis sauvegarde le gagnant en HDFS dans un **nouveau** chemin (ne remplace pas churn_v1). Il n'a pas été exécuté ici et n'alimente pas le service API scikit-learn. Après validation du cluster :
```bash
docker compose -f compose.yml -f infra/compose.bigdata.yml run --rm --no-deps -v ./batch:/app/batch:ro -v ./data:/app/data:ro spark_archive spark-submit --master 'local[2]' /app/batch/train_spark_model.py
```
Conserver les résultats réellement obtenus et ne pas les confondre avec les métriques sklearn livrées.

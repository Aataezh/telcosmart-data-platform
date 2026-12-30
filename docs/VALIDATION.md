# Rapport de validation de la livraison

## Résultats observés dans l'environnement de création

| Contrôle | Résultat |
|---|---|
| Génération dataset (seed 42) | 1800 lignes, 21 colonnes, 12 cellules manquantes |
| Entraînement reproductible | 3 modèles; LR sélectionnée sur validation AP |
| API automatisée (pytest) | 5 tests passés, incluant de nombreuses assertions; 1 avertissement de dépréciation AnyIO/Starlette |
| Migration initiale Alembic | Exécutée sur une base SQLite vierge |
| Build frontend | TypeScript et Vite réussis (avertissement bundle > 500 kB) |
| Parcours navigateur Chromium headless | Réussi: login, dashboard, qualité, corrélations, création client, prédiction, intervention, ML, viewport 390px; aucune erreur JS |
| Mobile | Android Metro/Hermes export réussi; pas d'exécution physique |
| Notebooks | Code principal exécuté, sorties textuelles persistées; cellule graphique optionnelle à exécuter dans Jupyter |
| PostgreSQL Docker / Kafka / HDFS / Spark | Non exécutés ici : Docker absent |
| Power BI | Guide seulement |
| Collection Postman / OpenAPI | JSON générés et valides; collection pas exécutée dans Postman |

Versions utilisées pour les tests principaux : Python 3.12.16 ; FastAPI 0.115.12 ; Pydantic 2.11.4 ; SQLAlchemy 2.0.41 ; scikit-learn 1.8.0 ; pandas 2.2.3 ; numpy 2.3.5 ; Node 24.24.0 (Node 22 recommandé pour l'installation) ; React 19.0.0 ; Expo SDK 54. Les dépendances sont figées dans requirements et les lockfiles.

## Modèle synthétique (jeu de test de 360 lignes)
- Accuracy au seuil classe 0,50 : 73,89 %.
- Precision : 54,00 % ; recall 27,55 % ; F1 36,49 %.
- AUC ROC 71,47 % ; average precision 48,93 %.
- Seuil d'alerte retenu par F1 de validation: 0,25. Sur test, précision 42,26 %, rappel 72,45 %, F1 53,38 %. Le seuil 0,75 historique donne rappel nul avec ce modèle. Ne pas appliquer automatiquement 0,25 à un modèle IBM.
- Matrice test au seuil 0,50: TN=239, FP=23, FN=71, TP=27.

## Captures réelles du navigateur
Les PNG du dossier evidence/ proviennent du parcours testé sur les données synthétiques :
1. Dashboard (160 clients, 61 scorés, 32 risques prioritaires au seuil 0,25).
2. Rapport qualité (99,99 / 100; 12 cellules vides, aucune ligne dupliquée).
3. Matrice de corrélations.
4. Fiche client créée pendant le test avec prédiction/intervention.
5. Évaluation ML.
6. Web responsive (ne pas présenter comme l'application mobile native).

Les captures sont des preuves d'exécution de cette version, non un remplacement de vos propres tests sur Windows. Les bases et secrets de test ne sont pas livrés.

## Vérifications à faire sur votre machine
- Suivre README sections 1 à 4; conserver captures Swagger, tests pytest, Web, application Expo réelle, profil créé mobile puis visible Web, prédiction, alerte, intervention et rôle interdit.
- Vérifier PostgreSQL et vues SQL avec Docker; vérifier le mode Big Data optionnel et les checkpoints HDFS.
- Exécuter les notebooks et réévaluer le modèle sur un dataset autorisé si souhaité. Consigner la source, version et seuil.
- Tester les erreurs (Wi-Fi coupé, CSV invalide, identifiant dupliqué, expiration/logout) sans données personnelles.

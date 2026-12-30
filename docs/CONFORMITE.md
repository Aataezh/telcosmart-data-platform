# Matrice de conformité (cahier des charges fourni, sections 4 à 13)

Statut: **Core** = implémenté dans la version livrée; **À valider** = code présent, tests sur environnement cible nécessaires; **Option** = non obligatoire. Il ne s'agit pas d'une certification de l'enseignant.

| Référence | Exigence | Preuve/livrable | Statut |
|---|---|---|---|
| 4.1 / 5.6 | Web responsive, composants, routes, REST, dashboards, erreurs, formulaires | React TS, Recharts, frontend/src | Core, parcours navigateur |
| 4.2 / 5.7 | Mobile auth, consultation, collecte, stats, spécifique terrain | Expo mobile/App.js, SecureStore | Build Android OK, appareil à valider |
| 4.3 | Backend REST, logique, rôles, DB, validation, erreurs | FastAPI, SQLAlchemy, Pydantic, tests | Core SQLite, PostgreSQL à valider |
| 5.1 / 5.2 | Visiteur, utilisateur, analyste, admin; compte/profil | Login public, register, roles, me, logout | Core |
| 5.3 | Création/import CSV, titre, description, catégorie, source, date, propriétaire, gestion | Datasets import/delete + DB metadata | Core |
| 5.4 | Exploration tabulaire, recherche, filtre, tri, pagination, types, dimensions, manquants, stats | Explorer, /rows, /analysis | Core |
| 5.5 | Sommes moyennes min max, répartitions, classements, temps, comparaisons, KPI | Statistiques, segments, dashboard timeline | Core |
| 5.6 | Histogrammes, courbes, circulaires, KPI, filtres | Bar/Pie/Line Charts, filtre contrat; IQR + notebook | Core |
| 5.6 | Cartographie selon pertinence | Pas de géolocalisation dans Telco | Non applicable |
| 5.8 / 6 | Classification prédictive | Pipeline sklearn et score intégré | Core |
| 6 | Score de qualité des données | 4 dimensions, visualisation | Core |
| 6 | Analyse de corrélation | Pearson et matrice Web | Core |
| 6 | Détection de valeurs aberrantes | IQR dans stats | Core (bonus) |
| 7 / 8 | Web/Mobile/API/Data intégrés, scénario de bout en bout | API commune, workflow collecte/predict/retention | Web et API testés; mobile physique à valider |
| 9 | Base cohérente utilisateurs/rôles, datasets, métier, analyses, KPI, historique | ORM, migration, SQL, diagramme MCD/MLD | Core SQLite; PG à valider |
| 10 | Sécurité, hash, tokens, droits, validation, erreurs | Argon2id, JWT avec session révocable, RBAC | Core démo; audit production non réalisé |
| 11 | Git commun, branches/issues, commits, contributions | CONTRIBUTING, workflow CI | À réaliser par le groupe |
| 12 | Code source complet | ZIP | Livré |
| 12 | Application Web | frontend/src et dist | Livré / compilé / parcours E2E |
| 12 | Application Mobile | mobile/App.js, package-lock | Livré / bundle exporté, tests natifs requis |
| 12 | Backend REST | backend/app | Livré / tests API |
| 12 | Modèle DB, scripts | SQL, ORM, Alembic, docs | Livré |
| 12 | Datasets et source | data/telco_demo.csv, data/README.md, générateur | Livré synthétique |
| 12 | Notebooks | 01, 02 ipynb | Livré, sorties réelles |
| 12 | Modèle et évaluation | models/churn.joblib, metrics.json, batch/train_model.py | Livré |
| 12 | Service exploitation modèle | POST /customers/{id}/predict | Livré / testé |
| 12 | Documentation architecture | ARCHITECTURE.md | Livré |
| 12 | Documentation API / collection | API.md, OpenAPI, Postman | Livré |
| 13 | Installation, technologies, limites, modules | README, docs/* | Livré |
| Extra | PostgreSQL, Kafka, HDFS, Spark, Power BI | compose, scripts et guide | À valider / Power BI non livré en PBIX |

La conformité finale nécessite le test du Mobile sur téléphone, la validation du domaine par l'enseignant, les contributions Git de l'équipe et la soutenance. Aucun résultat de sécurité ou performance de production n'est revendiqué.

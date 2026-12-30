# Architecture et conception

## Besoin métier
Centraliser les profils de clients télécom, détecter un risque de résiliation et organiser les interventions de fidélisation. L'agent collecte et agit; l'analyste explore les datasets et analyse les résultats; l'administrateur supervise et attribue les rôles. Le visiteur voit l'accueil / présentation et peut s'inscrire comme USER (aucun droit privilégié automatique).

## Diagramme de composants
```mermaid
flowchart TD
  W[Web React / Recharts] -->|REST JSON| B[FastAPI modulaire]
  M[Mobile React Native / Expo] -->|REST JSON| B
  B --> A[Auth JWT / Argon2id / RBAC]
  B --> D[SQLAlchemy]
  D --> P[(SQLite local ou PostgreSQL Docker)]
  B --> Q[Pandas: qualité et corrélations]
  B --> ML[Pipeline scikit-learn versionnée]
  ML --> D
  P --> O[Worker Transactional Outbox]
  O --> K[Kafka]
  K --> S[Spark Structured Streaming]
  S --> H[(HDFS Parquet)]
  H --> I[Spark SQL batch]
  P --> BI[Power BI optionnel / vues SQL]
```
Le Web et le Mobile ne communiquent jamais directement avec les bases. En Core, les prédictions sont synchrones, persistées dans la même transaction que l'alerte et l'outbox. La couche Big Data optionnelle distribue les événements après la transaction (pas l'inférence MLlib). Le stockage est partagé entre interfaces mais isolé du précédent projet. Le modèle est chargé une fois au démarrage depuis le fichier de confiance.

### Séquence
```mermaid
sequenceDiagram
    participant Agent
    participant Mobile
    participant API
    participant DB
    participant ML
    participant Web
    Agent->>Mobile: Saisir profil
    Mobile->>API: POST /customers (JWT)
    API->>DB: Customer + Outbox, commit
    Mobile->>API: POST /customers/id/predict
    API->>DB: Chercher prédiction de la révision
    API->>ML: Score à partir des 19 features
    ML-->>API: Score + classe
    API->>DB: Prédiction + alerte éventuelle + Outbox
    API-->>Mobile: score, modèle et révision
    Web->>API: GET /analytics/kpis, /alerts
    Agent->>Mobile: Enregistrer intervention
    Mobile->>API: POST /retention-actions
    API->>DB: Action + changement statut alerte + Outbox
```

## MCD / MLD
```mermaid
erDiagram
    USERS ||--o{ SESSIONS : authenticates
    USERS ||--o{ DATASETS : owns
    DATASETS ||--o| ANALYSIS_RESULTS : profiled
    CUSTOMERS ||--o{ PREDICTIONS : receives
    PREDICTIONS ||--o| ALERTS : creates
    CUSTOMERS ||--o{ ALERTS : concerns
    CUSTOMERS ||--o{ RETENTION_ACTIONS : receives
    USERS ||--o{ RETENTION_ACTIONS : records
    ALERTS o|--o{ RETENTION_ACTIONS : motivates
    USERS ||--o{ AUDIT_LOGS : triggers
```
Clés primaires UUID texte, FK déclarées, dates ISO UTC, révision entière par client. Rôle enum logique USER/ANALYST/ADMIN stocké dans users; contrôle Pydantic et RBAC. Outbox indépendante (event_id, type, payload JSON, published). Données de profil JSON avec validation forte: compromis de flexibilité pour MVP, migration future vers features typées si besoin. La contrainte unique (customer_id, revision, model_version) évite les doublons de prédiction. L'identifiant code client est unique. Les sessions sont révocables.

- users(id, email UNIQUE, name, password_hash, role, created_at)
- sessions(id, user_id FK, expires_at, revoked)
- datasets(id, title, description, category, source, owner_id FK, created_at, rows JSON, columns JSON, shared)
- analysis_results(id, dataset_id FK UNIQUE, result JSON, created_at)
- customers(id, code UNIQUE, profile JSON, observed_churn nullable, revision, created_at, updated_at)
- predictions(id, customer_id FK, revision, profile JSON, model_version, score, label, threshold, created_at)
- alerts(id, prediction_id FK UNIQUE, customer_id FK, score, status, created_at)
- retention_actions(id, customer_id FK, alert_id FK nullable, agent_id FK, kind, outcome, notes, created_at)
- outbox_events(id, event_type, payload JSON, published, created_at)
- audit_logs(id, actor_id FK, action, target, created_at)

Schéma exact SQL PostgreSQL et migration Alembic 0001 dans le dépôt. Les vues SQL sont dérivées et ne remplacent pas les tables.

## Sécurité et décisions
JWT HS256 signé avec secret généré en démo, expiration 8 h, vérification serveur de la session et du rôle actuel, révocation logout; Argon2id; paramètres SQLAlchemy; validation Pydantic; erreurs HTTP explicites; contrôle d'accès dataset propriétaire/partagé/admin; route d'admin limitée au rôle. Les comptes de démo ne doivent jamais être déployés. Limite de tentatives en mémoire (mono-instance), 20/minute/ip; HTTPS via reverse proxy si publication. Tous les agents et analystes autorisés ont accès à l'espace client commun; pas de segmentation multi-tenant ni de données sensibles réelles.

## Data Analytics
CSV UTF-8: contrôle d'en-tête, limites de taille, valeurs vides normalisées null, statistiques descriptives (somme, moyenne, min, max), distributions, valeurs aberrantes IQR, score de qualité 30% complétude, 30% validité selon type inféré, 20% unicité des lignes, 20% cohérence Telco (si mesurable, sinon normalisation des poids). La cohérence vérifie catégories et services associés. Valeurs manquantes non imputées dans le catalogue: préservation du brut, imputations uniquement pour le modèle. Corrélations Pearson par paires valides, jusqu'à 30 variables numériques, cible Yes=1/No=0. Corrélation ≠ causalité.

## Machine Learning
Pipeline sklearn: médiane numérique, StandardScaler, mode catégoriel, one-hot (catégories inconnues ignorées), comparaison LR / RF / Gradient Boosting. Split stratifié 60/20/20 seed 42. Choix de l'algorithme sur Average Precision en validation; seuil métier choisi sur F1 de validation (grille 0,15 à 0,75). Le jeu test n'est utilisé qu'après sélection. Classification à 0,5, alerte strictement au-dessus du seuil métier distinct. Scores non calibrés, dataset synthétique et performances non transférables au réel. Chaque prédiction stocke sa version et le snapshot du profil.

## Intégration distribuée optionnelle
Transaction outbox: création de l'événement dans la transaction métier. Worker lit et verrouille un lot, publie avec acks=all puis marque publié. Une panne entre publication Kafka et commit DB peut dupliquer une enveloppe (at-least-once), event_id permit de dédupliquer les agrégats Spark. Les checkpoints HDFS persistent. L'archivage stocke les doublons éventuels de façon transparente; batch déduplique. Kafka/HDFS/Spark sont en mode local de démonstration, sans sécurité de cluster; ne pas exposer.

# Sources et dictionnaire

## telco_demo.csv (livré)
1800 lignes, 21 colonnes, simulation créée par `batch/generate_demo.py` avec random seed 42. Les identifiants DEMO-xxxxx ne représentent personne. Le churn est simulé à partir d'un logit dépendant du contrat, du service, de l'ancienneté, du support et des charges, puis tirage aléatoire. 12 cellules TotalCharges ont été volontairement laissées vides. La qualité et les métriques ML concernent ces données synthétiques seulement. Les 160 clients opérationnels de démo sont initialisés sans étiquette réelle.

## IBM Telco Customer Churn (non livré)
Source historique indiquée par le rapport du groupe : IBM Telco Customer Churn, 7 043 lignes et 21 colonnes. Repère du rapport: 26,54 % de churn, 64,76 de charge mensuelle moyenne, 32,4 mois d'ancienneté moyenne, 11 TotalCharges manquantes. Aucun fichier IBM ni autorisation de redistribution n'a été fourni à cet environnement. Utiliser une copie légitime du groupe, vérifier licence/source exacte, conserver CSV et SHA-256 localement; ne pas publier automatiquement le CSV. Le dépôt historique reste intact.

Schéma attendu (orthographe sensible pour entraînement):
- customerID : identifiant, exclu des features.
- gender (Female/Male), SeniorCitizen (0/1), Partner/Dependents (Yes/No).
- tenure : ancienneté en mois, non négative.
- PhoneService : Yes/No; MultipleLines : Yes/No/No phone service.
- InternetService : DSL/Fiber optic/No.
- OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies : Yes/No/No internet service.
- Contract : Month-to-month/One year/Two year.
- PaperlessBilling : Yes/No; PaymentMethod : Electronic check, Mailed check, Bank transfer (automatic), Credit card (automatic).
- MonthlyCharges, TotalCharges : montants numériques (unités du dataset; pas de conversion de devises).
- Churn : Yes/No (cible historique, jamais imposée à un nouveau client).

Le catalogue générique accepte tout CSV UTF-8 séparé par virgules, 5 Mo / 20 000 lignes / 100 colonnes. Les datasets ne sont pas automatiquement transformés en clients opérationnels. Les imports sont stockés en JSON en base, solution adaptée à une démonstration, pas aux très gros volumes.

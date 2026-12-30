# Organisation Git (nouveau dépôt uniquement)
Ne jamais pousser l'archive vers l'ancien dépôt. À la racine, créer un dépôt vide neuf sur GitHub: telcosmart-data-platform.
```bash
git init -b main
git add .
git commit -m "chore: initialize TelcoSmart integrator platform"
git remote add origin https://github.com/VOTRE_COMPTE/telcosmart-data-platform.git
git push -u origin main
```
L'archive contient un frontend/dist pour démarrage immédiat; .gitignore l'exclut du dépôt de développement (CI le reconstruit). Ne jamais ajouter runtime, .env, .venv, node_modules ni CSV non autorisés. Créer des issues et des branches feat/... courtes, PR avec tests et captures, revue par un autre membre. main stable/protégée. 
Répartition proposée à valider: Aatae (Web/Analytics, SQL/visualisation), Salma (Backend, PostgreSQL, sécurité/infra), Zineb (Mobile, ML, évaluation). Intégration et soutenance collectives.
Backlog: 1) exécution Core et reproduction des tests; 2) test Expo physique; 3) test PostgreSQL/Compose; 4) valider extension Kafka/HDFS/Spark; 5) importer IBM autorisé et réévaluer ML; 6) personnaliser les interfaces et écrire un rapport; 7) revue sécurité, démo et release. 

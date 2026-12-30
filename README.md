# TelcoSmart — Intelligent Customer Analytics & Retention Platform

Version 1.0 de démonstration intégrée du projet **Smart Data Platform**. Une application Web pour les analystes, une application mobile pour les agents, une API centrale et un service de classification du churn. Les données et performances livrées sont **synthétiques**, jamais présentées comme les résultats IBM du projet historique.

## 1. Lancer d'abord sans Docker (recommandé sous Windows)

### Préparer le PC

- Windows 10/11 64 bits, Python **3.12.x**, Git/Git Bash, VS Code.
- Node.js **22 LTS** (nécessaire pour reconstruire le Web et lancer Expo).
- Docker Desktop avec WSL2 uniquement pour le mode PostgreSQL / Big Data. 16 Go de RAM conseillés pour Core, davantage pour le cluster.
- Un téléphone Android/iOS ou un émulateur Android pour Expo; téléphone et PC sur le même Wi-Fi privé.
- Téléchargements officiels : https://www.python.org/downloads/ · https://nodejs.org/ · https://git-scm.com/downloads · https://code.visualstudio.com/ · https://www.docker.com/products/docker-desktop/ · https://expo.dev/go

Décompressez l'archive dans un dossier court, par exemple `C:\\Projects\\telcosmart-data-platform`. Ouvrez **Git Bash** dans le dossier contenant ce README (pas son dossier parent).

```bash
python --version
node --version
npm --version
git --version
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
python -m alembic -c backend/alembic.ini upgrade head
python -m uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000
```

Si `python` ne correspond pas à 3.12, utilisez `py -3.12 -m venv .venv` pour créer l'environnement. Sous PowerShell, l'activation est `.venv\Scripts\Activate.ps1` (ou utilisez Git Bash sans modifier la stratégie d'exécution). Le premier démarrage crée la base SQLite dans `runtime/`, trois comptes de démo, le catalogue synthétique de 1 800 lignes, 160 clients opérationnels et 61 prédictions initiales. Le modèle est fourni, compatible scikit-learn 1.8.0. Il ne faut pas lancer l'entraînement pour le premier test.

Ouvrez :

| URL | Usage |
|---|---|
| http://localhost:8000/ | Web (version React déjà compilée dans frontend/dist) |
| http://localhost:8000/docs | Swagger interactif |
| http://localhost:8000/api/v1/health | Test API minimal |
| http://localhost:8000/redoc | Documentation alternative |

**Comptes de démonstration (mot de passe commun : `TelcoDemo!2026`)**

| Identifiant | Rôle |
|---|---|
| admin@telcosmart.local | Administrateur |
| analyste@telcosmart.local | Analyste |
| agent@telcosmart.local | Agent de fidélisation |

Le premier écran Web propose les trois comptes. Les mots de passe de démo sont publics : **ne pas exposer ce mode sur Internet.**

### Développer le Web (deuxième terminal)

```bash
cd frontend
npm ci
npm run dev
```

Ouvrez http://localhost:5173/. Vite redirige les appels API vers 127.0.0.1:8000. Conservez le Backend lancé. Pour mettre à jour la version distribuée : `npm run build` puis redémarrez l'API pour qu'elle serve le nouveau bundle.

## 2. Application mobile réelle React Native / Expo

Dans un autre Git Bash à la racine du projet :

```bash
ipconfig
cd mobile
npm ci
npx expo start --lan
```

1. Repérez l'IPv4 de la carte Wi-Fi du PC (exemple fictif : 192.168.1.20).
2. Installez Expo Go **compatible SDK 54** sur Android; si la version actuelle du téléphone ne prend pas en charge SDK 54, utilisez un émulateur Android avec une version compatible ou un development build Expo. Sur iOS, les anciennes versions Go ne sont généralement pas disponibles; privilégiez un development build si nécessaire.
3. Connectez le téléphone au même Wi-Fi. Scannez le QR code de Metro.
4. Dans l'écran de connexion TelcoSmart, saisissez l'adresse du Backend `http://VOTRE_IP:8000` (ne pas écrire littéralement VOTRE_IP). Exemple : `http://192.168.1.20:8000`.
5. Utilisez le compte agent (bouton de remplissage de démo).
6. Si une demande de pare-feu Windows apparaît, autorisez Python/Node uniquement sur votre réseau privé. Sur le téléphone, ouvrez d'abord `http://VOTRE_IP:8000/api/v1/health` dans le navigateur. Si inaccessible, vérifiez l'adresse, le Wi-Fi et le pare-feu.
7. Émulateur Android Studio standard : Backend sur `http://10.0.2.2:8000`. Pour tester l'application sans téléphone, lancez l'émulateur puis appuyez sur `a` dans Expo.

SecureStore enregistre le token localement sur le téléphone; déconnexion révoque la session sur le Backend lorsque le réseau est disponible. Les données ne sont pas mises en cache hors ligne. Le bundle Android Expo est compilable (`npm run export:android`), mais ce n'est pas un APK installable. Voir https://docs.expo.dev/develop/development-builds/introduction/ pour les builds natifs.

## 3. Mode Docker/PostgreSQL (alternatif)

Arrêtez le serveur Python / Vite si le port 8000 est déjà occupé. Lancez Docker Desktop avec WSL2. Depuis la racine :

```bash
docker --version
docker compose version
docker compose up -d --build
docker compose ps
docker compose logs -f backend
```

Attendez l'état healthy, puis http://localhost:8000/. Ce mode utilise une nouvelle base PostgreSQL 15, des volumes préfixés telcosmart, et crée les migrations avant la démo. Aucun volume historique n'est modifié. Les données de la base SQLite locale ne sont pas automatiquement transférées.

```bash
docker compose exec -T postgres psql -U telco -d telcosmart < analytics/sql/create_views.sql
docker compose exec postgres psql -U telco -d telcosmart -c "SELECT * FROM vw_realtime_kpis;"
docker compose down
```

`down` arrête les services sans effacer les volumes. **Ne lancez pas `down -v`** si vous voulez les conserver. PostgreSQL, images Docker et réseau Compose n'ont pas été exécutés dans l'environnement de création (Docker absent); validez ce mode sur votre PC.

### Extension Big Data

Option avancée, séparée du MVP pour ne pas bloquer le Web/Mobile.

```bash
docker compose -f compose.yml -f infra/compose.bigdata.yml up -d --build
docker compose -f compose.yml -f infra/compose.bigdata.yml logs -f outbox spark_archive
```

Le worker publie les événements en attente de la table outbox vers Kafka; Spark Structured Streaming archive les enveloppes en Parquet HDFS. La première résolution Maven et les images nécessitent Internet et plusieurs Go. HDFS UI locale : http://localhost:9870. Une fois des événements archivés :

```bash
docker compose -f compose.yml -f infra/compose.bigdata.yml exec namenode hdfs dfs -ls /telcosmart/events
docker compose -f compose.yml -f infra/compose.bigdata.yml run --rm --no-deps -v ./batch:/app/batch:ro spark_archive spark-submit --master 'local[2]' /app/batch/spark_indicators.py
docker compose -f compose.yml -f infra/compose.bigdata.yml down
```

**Statut : extension fournie en code, à valider sur machine Docker.** Spark archive/agrège les événements; l'inférence du MVP est scikit-learn synchrone via l'API, pas Spark MLlib. L'intégration de votre artefact Spark `churn_v1` est un chantier documenté dans `docs/REUSE.md`. Aucun code historique ni dataset IBM n'est inventé ni copié.

## 4. Tester le scénario de soutenance

1. Web admin : vérifier le Dashboard, les KPI et les alertes initiales.
2. Web analyste : aller à Datasets → dataset synthétique → Explorateur, Statistiques, Qualité, Corrélations. Importer `data/small_quality_test.csv` avec un nouveau titre; vérifier 2 cellules manquantes et 1 doublon. Supprimer ce dataset de test si souhaité.
3. Mobile agent : créer un client `SOUTENANCE-001` avec ancienneté 1, contrat Month-to-month, fibre, charge mensuelle 115, total 115, Electronic check, sans TechSupport. Vérifier que le nouveau client apparaît sur le Web.
4. Mobile : lancer « Prédire le churn ». Noter score, version et révision. Le seuil d'alerte vient de la validation (0,25 pour le modèle synthétique initial). Il faut distinguer score, étiquette réelle inconnue et seuil métier. Si le score dépasse le seuil, alerte; sinon le workflow d'intervention reste possible.
5. Appuyer une deuxième fois sur Prédire; vérifier que l'historique ne contient qu'une prédiction de cette révision. Modifier le profil, prédire à nouveau : une seconde révision apparaît.
6. Depuis le Mobile saisir une intervention CALL / RESOLVED. Dans le Web, Fidélisation → vérifier l'action; si elle concernait une alerte active, celle-ci est résolue. Actualiser l'Overview.
7. Administration : vérifier les rôles, et l'outbox (en attente tant que l'extension Kafka n'est pas activée). Testez l'accès agent aux endpoints datasets : HTTP 403.
8. Performance ML : relever les métriques du modèle synthétique et le tableau de comparaison (validation uniquement); ne pas confondre les chiffres avec l'ancien GBT IBM.

Pour des tests automatisés, serveur arrêté ou en marche (base de test indépendante) :

```bash
source .venv/Scripts/activate
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q
```

Tests navigateur optionnels : `python -m pip install playwright`, `python -m playwright install chromium`, lancer le Backend puis `python scripts/browser_smoke.py` (crée un client de test et une action dans la base lancée; à réserver au mode démo). 

## 5. Notebooks, données, modèle, documentation

```bash
source .venv/Scripts/activate
python -m pip install -r backend/requirements-dev.txt
python -m jupyter lab
```

Ouvrir `notebooks/01_data_analytics.ipynb` puis `notebooks/02_data_science.ipynb`.
Pour réentraîner de façon reproductible : `python batch/generate_demo.py && python batch/train_model.py`. Arrêtez puis redémarrez l'API pour recharger le modèle. Les artefacts joblib doivent provenir d'une source de confiance ; ne chargez pas de modèle envoyé par un tiers inconnu.

Pour IBM, apportez localement votre CSV autorisé avec les 21 colonnes attendues (voir `data/README.md`). Lancez `python batch/train_model.py --csv data/ibm_telco.csv --source "IBM Telco Customer Churn — fichier fourni par le groupe"`. Ce changement écrase les artefacts livrés : faites-en une copie, conservez les versions et expliquez le changement de source. Le catalogue démo reste synthétique; importez IBM comme dataset distinct.

| Ressource | Fichier |
|---|---|
| Documentation architecture, UML, MCD/MLD | docs/ARCHITECTURE.md |
| API, endpoints, Postman | docs/API.md, docs/openapi.json, docs/TelcoSmart.postman_collection.json |
| Conformité et livrables | docs/CONFORMITE.md |
| Reprise historique et limites | docs/REUSE.md, docs/LIMITES.md |
| Procédure tests et preuves | docs/VALIDATION.md |
| Guide travail en équipe | CONTRIBUTING.md |
| Base SQL | analytics/sql/schema_postgresql.sql, analytics/sql/create_views.sql, backend/alembic/ |
| ML et résultats | models/churn.joblib, models/metrics.json, batch/train_model.py |
| Power BI | dashboard/README.md |

## 6. Dépannage

- Port 8000 utilisé : arrêter l'ancien processus ou choisir un autre port et modifier Vite/URL mobile.
- Commande introuvable : réouvrir Git Bash après installation; vérifier PATH.
- `ModuleNotFoundError` : activer .venv, `python -m pip install -r backend/requirements.txt`.
- Modèle 503 / erreur de chargement : vérifier `models/churn.joblib` et la version scikit-learn; régénérer avec l'environnement fixé.
- Web vide : consulter /api/v1/health puis F12 → Network. Si vous avez supprimé dist, `cd frontend && npm ci && npm run build` et relancer le Backend.
- Mobile « Network request failed » : URL IP correcte, serveur host 0.0.0.0, même Wi-Fi, pare-feu; HTTP est uniquement pour développement local. Un build natif de production doit utiliser HTTPS.
- PostgreSQL non sain : `docker compose logs postgres`; éviter de réinitialiser sans sauvegarde.
- HDFS/Spark ne démarre pas : regarder les logs, la RAM et l'accès aux dépôts Maven/aux images. Le mode Core reste indépendant.

## 7. Points forts

One Product – Multiple Specializations : le même Backend relie le Web, le Mobile, la donnée, la ML et les actions de fidélisation. La démonstration montre une prédiction réellement calculée, persistée et exploitable; l'analyse de qualité et les corrélations répondent aux fonctionnalités avancées. Les résultats sont traçables, reproductibles, auditables et honnêtement contextualisés. Il faudra confirmer les apports de chacun au moyen de commits/PR et compléter les tests natifs/Big Data avant la soutenance.

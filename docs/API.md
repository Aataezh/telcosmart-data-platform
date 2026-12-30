# API REST v1

Base URL: http://localhost:8000/api/v1. Swagger: http://localhost:8000/docs. Schéma OpenAPI exporté en JSON. Collection Postman fournie. Les routes privées attendent `Authorization: Bearer <token>`.

| Méthode | Route | Rôle |
|---|---|---|
| GET | /health | Public |
| POST | /auth/register | Public, USER seulement |
| POST | /auth/login | Public, JSON email/password |
| POST | /auth/token | Public, form OAuth Swagger |
| POST | /auth/logout | Authentifié |
| GET/PATCH | /users/me | Authentifié |
| GET | /users | ADMIN |
| PATCH | /users/{id}/role | ADMIN, pas son propre rôle |
| GET/POST | /datasets | ANALYST, ADMIN, propriétaire/partagé |
| GET | /datasets/{id}/rows | ANALYST, ADMIN, q/filter_column/filter_value/sort/descending/offset/limit |
| GET | /datasets/{id}/analysis | ANALYST, ADMIN |
| DELETE | /datasets/{id} | Propriétaire ou ADMIN, dataset de référence protégé |
| GET/POST | /customers | GET tous authentifiés; POST USER/ADMIN |
| GET/PATCH | /customers/{id} | GET authentifié; PATCH USER/ADMIN |
| POST | /customers/{id}/predict | Authentifié |
| GET | /customers/{id}/predictions | Authentifié |
| GET | /models/metrics | Authentifié |
| GET | /analytics/kpis?contract=... | Authentifié |
| GET | /alerts?status=OPEN | Authentifié |
| PATCH | /alerts/{id} | USER/ADMIN |
| POST/GET | /retention-actions | POST USER/ADMIN, GET authentifié |
| GET | /admin/status | ADMIN |

### Exemple de session Git Bash
```bash
curl -s http://localhost:8000/api/v1/health
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"agent@telcosmart.local","password":"TelcoDemo!2026"}'
```
Copier access_token, puis:
```bash
curl http://localhost:8000/api/v1/customers -H "Authorization: Bearer VOTRE_TOKEN"
```
Création profil minimale: `{"code":"SOUTENANCE-001","profile":{"tenure":1,"MonthlyCharges":115,"TotalCharges":115,"Contract":"Month-to-month","InternetService":"Fiber optic"}}`. Le Backend complète les catégories par défaut. Pour InternetService No, utiliser "No internet service" pour les six services annexes. Pour PhoneService No, MultipleLines = "No phone service".

Codes HTTP: 200 succès, 201 créé, 400 règle métier, 401 session invalide, 403 rôle/accès ressources, 404 ressource absente, 409 conflit, 413 import trop volumineux, 422 données invalides, 429 limitation login, 503 modèle indisponible.

Import via multipart/form-data: title, description facultative, category, source, file CSV. Pour Swagger, cliquer Authorize et entrer email dans username, mot de passe. Ne jamais committer un vrai token.

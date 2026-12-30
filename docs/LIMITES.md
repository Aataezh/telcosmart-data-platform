# Limites et améliorations

- Core Web/API/ML testé en local sur SQLite. PostgreSQL et extension Kafka/HDFS/Spark fournies, non lancées faute de Docker. Mobile: export Android compilé mais pas testé sur téléphone ou émulateur réel; APK non fourni. Tests natifs restent à faire.
- Modèle entraîné sur une simulation de 1 800 lignes, et non les 7 043 profils IBM. Aucune validité commerciale réelle, pas de calibration de probabilité. Seuil 0,25 issu de la validation synthétique; 0,75 historique inadapté ici. Réentraîner sur données autorisées et valider sur une population externe.
- Scoring synchrone sklearn; Spark n'est pas le moteur d'inférence de cette version. HDFS stocke un flux d'événements, pas les datasets génériques; Big Data optionnel. Pas de PBIX.
- Gestion des comptes: JWT 8 h, pas de refresh token ni procédure réinitialisation mot de passe, pas de 2FA. Un seul espace opérationnel, pas de multi-tenant. Mode démo uniquement sur réseau privé ; chiffrement TLS, secret manager, RBAC plus fin et conformité vie privée à mettre en place avant production.
- Base relationnelle + champs JSON adaptée au volume pédagogique; import en mémoire limité à 5 Mo, pagination et agrégats à optimiser avec SQL/Spark si volume important.
- Pas de notifications push, clustering, géographie, import Excel/JSON, offline mobile ni recommandations causales. IQR disponible dans statistiques.
- Dates opérationnelles réelles à compter de l'initialisation; pas de séries historiques fictives attribuées à IBM.
- Les résultats d'évaluation de rétention mesurent le suivi, pas une réduction causale du churn. Pas de test de charge / audit de sécurité complet.
- Respecter la validation enseignant, le travail de l'équipe et les droits de réutilisation. Adapter, comprendre et expliquer chaque composant.

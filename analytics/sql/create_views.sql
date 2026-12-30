-- PostgreSQL only; new definitions, not copied from the historical repository.
CREATE OR REPLACE VIEW vw_latest_predictions AS
SELECT DISTINCT ON (p.customer_id) p.*,c.code
FROM predictions p JOIN customers c ON c.id=p.customer_id AND c.revision=p.revision
ORDER BY p.customer_id,p.created_at DESC,p.id DESC;
CREATE OR REPLACE VIEW vw_churn_alerts AS
SELECT a.*, c.code FROM alerts a JOIN customers c ON c.id=a.customer_id
WHERE a.status IN ('OPEN','IN_PROGRESS');
CREATE OR REPLACE VIEW vw_realtime_kpis AS
SELECT (SELECT COUNT(*) FROM customers) AS customers,
(SELECT COUNT(*) FROM vw_latest_predictions) AS scored,
(SELECT COUNT(*) FROM vw_latest_predictions WHERE score > threshold) AS high_risk,
(SELECT COUNT(*) FROM vw_churn_alerts) AS open_alerts,
(SELECT COUNT(*) FROM retention_actions) AS actions;
CREATE OR REPLACE VIEW vw_risk_by_contract AS
SELECT c.profile->>'Contract' AS contract,COUNT(*) AS customers,
COUNT(p.id) AS scored,COUNT(*) FILTER(WHERE p.score>p.threshold) AS high_risk
FROM customers c LEFT JOIN vw_latest_predictions p ON p.customer_id=c.id GROUP BY 1;
CREATE OR REPLACE VIEW vw_streaming_performance AS
SELECT event_type,COUNT(*) AS total,COUNT(*) FILTER(WHERE published) AS published
FROM outbox_events GROUP BY event_type;

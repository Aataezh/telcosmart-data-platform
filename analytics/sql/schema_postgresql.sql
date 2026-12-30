-- TelcoSmart PostgreSQL schema snapshot. Normally use Alembic/API initialization.
BEGIN;

CREATE TABLE IF NOT EXISTS customers (
	id VARCHAR(36) NOT NULL, 
	code VARCHAR(80) NOT NULL, 
	profile JSON NOT NULL, 
	observed_churn INTEGER, 
	created_at VARCHAR(32) NOT NULL, 
	updated_at VARCHAR(32) NOT NULL, 
	revision INTEGER NOT NULL, 
	PRIMARY KEY (id)
)

;
CREATE UNIQUE INDEX IF NOT EXISTS ix_customers_code ON customers (code);

CREATE TABLE IF NOT EXISTS outbox_events (
	id VARCHAR(36) NOT NULL, 
	event_type VARCHAR(80) NOT NULL, 
	payload JSON NOT NULL, 
	published BOOLEAN NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id)
)

;
CREATE INDEX IF NOT EXISTS ix_outbox_events_published ON outbox_events (published);

CREATE TABLE IF NOT EXISTS users (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	password_hash TEXT NOT NULL, 
	role VARCHAR(12) NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id)
)

;
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email);

CREATE TABLE IF NOT EXISTS audit_logs (
	id VARCHAR(36) NOT NULL, 
	actor_id VARCHAR(36) NOT NULL, 
	action VARCHAR(80) NOT NULL, 
	target VARCHAR(100) NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_id) REFERENCES users (id)
)

;

CREATE TABLE IF NOT EXISTS datasets (
	id VARCHAR(36) NOT NULL, 
	title VARCHAR(120) NOT NULL, 
	description TEXT NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	source VARCHAR(200) NOT NULL, 
	owner_id VARCHAR(36) NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	rows JSON NOT NULL, 
	columns JSON NOT NULL, 
	shared BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES users (id)
)

;

CREATE TABLE IF NOT EXISTS predictions (
	id VARCHAR(36) NOT NULL, 
	customer_id VARCHAR(36) NOT NULL, 
	revision INTEGER NOT NULL, 
	profile JSON NOT NULL, 
	model_version VARCHAR(100) NOT NULL, 
	score FLOAT NOT NULL, 
	label INTEGER NOT NULL, 
	threshold FLOAT NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_prediction_revision UNIQUE (customer_id, revision, model_version), 
	FOREIGN KEY(customer_id) REFERENCES customers (id)
)

;
CREATE INDEX IF NOT EXISTS ix_predictions_customer_id ON predictions (customer_id);

CREATE TABLE IF NOT EXISTS sessions (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	expires_at INTEGER NOT NULL, 
	revoked BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;
CREATE INDEX IF NOT EXISTS ix_sessions_user_id ON sessions (user_id);

CREATE TABLE IF NOT EXISTS alerts (
	id VARCHAR(36) NOT NULL, 
	prediction_id VARCHAR(36) NOT NULL, 
	customer_id VARCHAR(36) NOT NULL, 
	score FLOAT NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (prediction_id), 
	FOREIGN KEY(prediction_id) REFERENCES predictions (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id)
)

;
CREATE INDEX IF NOT EXISTS ix_alerts_customer_id ON alerts (customer_id);

CREATE TABLE IF NOT EXISTS analysis_results (
	id VARCHAR(36) NOT NULL, 
	dataset_id VARCHAR(36) NOT NULL, 
	result JSON NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (dataset_id), 
	FOREIGN KEY(dataset_id) REFERENCES datasets (id)
)

;

CREATE TABLE IF NOT EXISTS retention_actions (
	id VARCHAR(36) NOT NULL, 
	customer_id VARCHAR(36) NOT NULL, 
	alert_id VARCHAR(36), 
	agent_id VARCHAR(36) NOT NULL, 
	kind VARCHAR(30) NOT NULL, 
	outcome VARCHAR(30) NOT NULL, 
	notes TEXT NOT NULL, 
	created_at VARCHAR(32) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(customer_id) REFERENCES customers (id), 
	FOREIGN KEY(alert_id) REFERENCES alerts (id), 
	FOREIGN KEY(agent_id) REFERENCES users (id)
)

;
CREATE INDEX IF NOT EXISTS ix_retention_actions_customer_id ON retention_actions (customer_id);
COMMIT;

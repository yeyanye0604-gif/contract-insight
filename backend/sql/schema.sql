-- 合同慧眼 MySQL 8.0 数据库结构参考。
-- 应用启动时也会通过 SQLAlchemy 自动建表；此文件用于 DBA 手工初始化。
-- 执行前请先创建数据库，并按 .env.example 创建专用用户。

CREATE DATABASE IF NOT EXISTS contract_guardian
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE contract_guardian;
SET NAMES utf8mb4;

-- users

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	username VARCHAR(32) NOT NULL, 
	email VARCHAR(255), 
	display_name VARCHAR(80) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	is_active BOOL NOT NULL, 
	last_login_at DATETIME, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	CONSTRAINT pk_users PRIMARY KEY (id), 
	CONSTRAINT uq_users_email UNIQUE (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_users_username ON users (username);

-- contracts

CREATE TABLE contracts (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	original_filename VARCHAR(255) NOT NULL, 
	stored_path VARCHAR(500) NOT NULL, 
	file_type VARCHAR(10) NOT NULL, 
	file_size BIGINT NOT NULL, 
	sha256 VARCHAR(64) NOT NULL, 
	page_count INTEGER NOT NULL, 
	char_count INTEGER NOT NULL, 
	clause_count INTEGER NOT NULL, 
	extracted_text LONGTEXT NOT NULL, 
	parse_meta JSON, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	CONSTRAINT pk_contracts PRIMARY KEY (id), 
	CONSTRAINT fk_contracts_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_contracts_sha256 ON contracts (sha256);
CREATE INDEX ix_contracts_user_id ON contracts (user_id);

-- reviews

CREATE TABLE reviews (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	contract_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	stage VARCHAR(50) NOT NULL, 
	progress INTEGER NOT NULL, 
	overall_risk_level VARCHAR(20), 
	risk_score INTEGER NOT NULL, 
	summary TEXT, 
	engine_mode VARCHAR(100), 
	rule_hit_count INTEGER NOT NULL, 
	llm_hit_count INTEGER NOT NULL, 
	risk_count INTEGER NOT NULL, 
	high_count INTEGER NOT NULL, 
	medium_count INTEGER NOT NULL, 
	low_count INTEGER NOT NULL, 
	error_message TEXT, 
	started_at DATETIME, 
	finished_at DATETIME, 
	elapsed_ms INTEGER, 
	clauses JSON, 
	analysis_meta JSON, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	CONSTRAINT pk_reviews PRIMARY KEY (id), 
	CONSTRAINT fk_reviews_contract_id_contracts FOREIGN KEY(contract_id) REFERENCES contracts (id) ON DELETE CASCADE, 
	CONSTRAINT fk_reviews_user_id_users FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_reviews_contract_id ON reviews (contract_id);
CREATE INDEX ix_reviews_status ON reviews (status);
CREATE INDEX ix_reviews_user_id ON reviews (user_id);

-- reports

CREATE TABLE reports (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	review_id INTEGER NOT NULL, 
	file_name VARCHAR(255) NOT NULL, 
	file_path VARCHAR(500) NOT NULL, 
	file_size BIGINT NOT NULL, 
	report_format VARCHAR(20) NOT NULL, 
	snapshot JSON, 
	generated_at DATETIME NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	CONSTRAINT pk_reports PRIMARY KEY (id), 
	CONSTRAINT fk_reports_review_id_reviews FOREIGN KEY(review_id) REFERENCES reviews (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE UNIQUE INDEX ix_reports_review_id ON reports (review_id);

-- risk_items

CREATE TABLE risk_items (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	review_id INTEGER NOT NULL, 
	rule_id VARCHAR(32), 
	source VARCHAR(40) NOT NULL, 
	category VARCHAR(40) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	severity VARCHAR(20) NOT NULL, 
	evidence TEXT NOT NULL, 
	clause_index INTEGER, 
	clause_title VARCHAR(255), 
	explanation TEXT NOT NULL, 
	suggestion TEXT NOT NULL, 
	legal_basis TEXT, 
	confidence FLOAT NOT NULL, 
	sort_order INTEGER NOT NULL, 
	fingerprint VARCHAR(120), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	CONSTRAINT pk_risk_items PRIMARY KEY (id), 
	CONSTRAINT fk_risk_items_review_id_reviews FOREIGN KEY(review_id) REFERENCES reviews (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE INDEX ix_risk_items_review_id ON risk_items (review_id);
CREATE INDEX ix_risk_items_severity ON risk_items (severity);

-- END OF SCHEMA
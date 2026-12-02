-- MindCare schema for MySQL / MariaDB (XAMPP).
-- Import with phpMyAdmin or run:  python -m database.init_db
CREATE DATABASE IF NOT EXISTS mental_wellness CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE mental_wellness;

CREATE TABLE IF NOT EXISTS users (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(190) NOT NULL UNIQUE,
  display_name VARCHAR(80) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(10) NOT NULL DEFAULT 'student',
  preferred_lang CHAR(2) NOT NULL DEFAULT 'en',
  consent_at DATETIME NOT NULL,
  created_at DATETIME NOT NULL,
  last_login_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- One row per completed check-in.
-- Written answers and matched phrases live only inside private_enc (encrypted).
CREATE TABLE IF NOT EXISTS assessments (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  context VARCHAR(20) NOT NULL,
  lang CHAR(2) NOT NULL,
  mcq_answers VARCHAR(64) NOT NULL,
  private_enc MEDIUMTEXT NOT NULL,
  wellness_score TINYINT UNSIGNED NOT NULL,
  level TINYINT UNSIGNED NOT NULL,
  probabilities VARCHAR(120) NOT NULL,
  nlp_scores TEXT NOT NULL,
  explanation MEDIUMTEXT NOT NULL,
  model_name VARCHAR(40) NOT NULL,
  model_version VARCHAR(20) NOT NULL,
  crisis_flag TINYINT(1) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL,
  INDEX idx_user_created (user_id, created_at),
  CONSTRAINT fk_assessments_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS login_attempts (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(190) NOT NULL,
  ip VARCHAR(45) NOT NULL,
  attempted_at DATETIME NOT NULL,
  INDEX idx_attempt_email (email, attempted_at),
  INDEX idx_attempt_ip (ip, attempted_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

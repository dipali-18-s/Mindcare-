-- SQLite twin of schema.sql. Used only by the automated tests and the optional DB_BACKEND=sqlite demo mode.
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  display_name TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'student',
  preferred_lang TEXT NOT NULL DEFAULT 'en',
  consent_at TEXT NOT NULL,
  created_at TEXT NOT NULL,
  last_login_at TEXT NULL
);

CREATE TABLE IF NOT EXISTS assessments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  context TEXT NOT NULL,
  lang TEXT NOT NULL,
  mcq_answers TEXT NOT NULL,
  private_enc TEXT NOT NULL,
  wellness_score INTEGER NOT NULL,
  level INTEGER NOT NULL,
  probabilities TEXT NOT NULL,
  nlp_scores TEXT NOT NULL,
  explanation TEXT NOT NULL,
  model_name TEXT NOT NULL,
  model_version TEXT NOT NULL,
  crisis_flag INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_user_created ON assessments (user_id, created_at);

CREATE TABLE IF NOT EXISTS login_attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL,
  ip TEXT NOT NULL,
  attempted_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_attempt_email ON login_attempts (email, attempted_at);
CREATE INDEX IF NOT EXISTS idx_attempt_ip ON login_attempts (ip, attempted_at);

"""Tiny database layer. MySQL (PyMySQL) is the real backend; SQLite exists for tests/demo.

All SQL in the project uses %s placeholders. For SQLite they are converted to ?.
"""
import os
import re
import sqlite3
from datetime import datetime, timezone

from flask import current_app, g
from werkzeug.security import generate_password_hash

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DT_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_str():
    """Current UTC time as a string both MySQL DATETIME and SQLite accept."""
    return datetime.now(timezone.utc).strftime(DT_FORMAT)


def parse_dt(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.strptime(str(value)[:19], DT_FORMAT)


def _is_sqlite():
    return current_app.config["DB_BACKEND"] == "sqlite"


def _connect():
    cfg = current_app.config
    if cfg["DB_BACKEND"] == "sqlite":
        path = cfg["SQLITE_PATH"]
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    import pymysql

    return pymysql.connect(
        host=cfg["DB_HOST"],
        port=cfg["DB_PORT"],
        user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"],
        database=cfg["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        connect_timeout=10,
    )


def get_db():
    if "db" not in g:
        g.db = _connect()
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql, params=()):
    db = get_db()
    if _is_sqlite():
        cur = db.execute(sql.replace("%s", "?"), tuple(params))
        return [dict(r) for r in cur.fetchall()]
    with db.cursor() as cur:
        cur.execute(sql, tuple(params))
        return list(cur.fetchall())


def query_one(sql, params=()):
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run INSERT/UPDATE/DELETE. Returns lastrowid."""
    db = get_db()
    if _is_sqlite():
        try:
            cur = db.execute(sql.replace("%s", "?"), tuple(params))
            db.commit()
            return cur.lastrowid
        except Exception:
            db.rollback()
            raise
    with db.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.lastrowid


def init_app(app):
    app.teardown_appcontext(close_db)


# ---------------------------------------------------------------- schema / setup

def split_sql(text):
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def init_schema(app):
    """Create the database (MySQL) and all tables. Safe to run repeatedly."""
    cfg = app.config
    if cfg["DB_BACKEND"] == "sqlite":
        path = cfg["SQLITE_PATH"]
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        conn = sqlite3.connect(path)
        with open(os.path.join(DB_DIR, "schema_sqlite.sql"), encoding="utf-8") as fh:
            conn.executescript(fh.read())
        conn.close()
        return
    import pymysql

    name = cfg["DB_NAME"]
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError("DB_NAME may contain only letters, digits and underscores")
    conn = pymysql.connect(
        host=cfg["DB_HOST"], port=cfg["DB_PORT"], user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"], charset="utf8mb4", autocommit=True, connect_timeout=10,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            cur.execute(f"USE `{name}`")
            with open(os.path.join(DB_DIR, "schema.sql"), encoding="utf-8") as fh:
                for stmt in split_sql(fh.read()):
                    if stmt.upper().startswith(("CREATE DATABASE", "USE ")):
                        continue
                    cur.execute(stmt)
    finally:
        conn.close()


def ensure_admin(app):
    """Create the admin account from ADMIN_EMAIL / ADMIN_PASSWORD if it does not exist."""
    email, password = app.config["ADMIN_EMAIL"], app.config["ADMIN_PASSWORD"]
    if not email or not password:
        return False
    with app.app_context():
        if query_one("SELECT id FROM users WHERE email = %s", (email,)):
            return False
        now = now_str()
        execute(
            "INSERT INTO users (email, display_name, password_hash, role, preferred_lang, consent_at, created_at) "
            "VALUES (%s, %s, %s, 'admin', 'en', %s, %s)",
            (email, "Administrator", generate_password_hash(password), now, now),
        )
        return True

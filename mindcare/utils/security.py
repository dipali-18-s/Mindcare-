"""CSRF protection, login helpers, security headers, validation helpers."""
import hmac
import re
import secrets
from functools import wraps
from urllib.parse import urlparse

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from database.db import query_one
from utils.i18n import t

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")

CSP = (
    "default-src 'self'; "
    "script-src 'self' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
    "font-src 'self' https://cdn.jsdelivr.net https://fonts.gstatic.com; "
    "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
    "base-uri 'self'; form-action 'self'"
)


# ------------------------------------------------------------------ CSRF
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


def _csrf_check():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken", "")
        expected = session.get("_csrf", "")
        if not expected or not sent or not hmac.compare_digest(str(sent), str(expected)):
            abort(400)


# ------------------------------------------------------------------ users / auth
def _load_user():
    g.user = None
    uid = session.get("user_id")
    if uid:
        row = query_one(
            "SELECT id, email, display_name, role, preferred_lang FROM users WHERE id = %s", (uid,)
        )
        if row:
            g.user = row
        else:
            session.pop("user_id", None)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            flash(t("flash.login_required"), "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def safe_next(target, default="/dashboard"):
    """Only allow redirects to paths on this site (prevents open-redirect attacks)."""
    if not target:
        return default
    parsed = urlparse(target)
    if parsed.netloc and parsed.netloc != request.host:
        return default
    if parsed.scheme and parsed.scheme not in ("http", "https"):
        return default
    path = parsed.path or "/"
    if not path.startswith("/") or path.startswith("//") or "\\" in path:
        return default
    return path + ("?" + parsed.query if parsed.query else "")


def check_password_strength(password):
    """Returns an error-translation key, or None if the password is acceptable."""
    if len(password) < 8 or len(password) > 128:
        return "err.password_weak"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "err.password_weak"
    return None


def client_ip():
    return (request.remote_addr or "unknown")[:45]


# ------------------------------------------------------------------ headers
def _security_headers(resp):
    resp.headers.setdefault("Content-Security-Policy", CSP)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
    if current_app.config["SESSION_COOKIE_SECURE"]:
        resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.endpoint != "static":
        resp.headers["Cache-Control"] = "no-store"
    return resp


def init_app(app):
    app.before_request(_csrf_check)
    app.before_request(_load_user)
    app.after_request(_security_headers)
    app.jinja_env.globals["csrf_token"] = csrf_token

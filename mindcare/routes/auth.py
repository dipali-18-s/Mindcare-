from datetime import datetime, timedelta, timezone

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import DT_FORMAT, execute, now_str, query_one
from utils.i18n import LANGUAGES, current_lang, t
from utils.security import EMAIL_RE, check_password_strength, client_ip, safe_next

bp = Blueprint("auth", __name__)
_dummy_hash = None


def _dummy():
    """A fixed hash so unknown e-mails take as long to check as real ones (prevents user enumeration)."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = generate_password_hash("not-a-real-password")
    return _dummy_hash


def _too_many_attempts(email, ip):
    from flask import current_app

    cfg = current_app.config
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=cfg["LOGIN_WINDOW_MINUTES"])).strftime(DT_FORMAT)
    by_email = query_one(
        "SELECT COUNT(*) AS n FROM login_attempts WHERE email = %s AND attempted_at >= %s", (email, cutoff))["n"]
    by_ip = query_one(
        "SELECT COUNT(*) AS n FROM login_attempts WHERE ip = %s AND attempted_at >= %s", (ip, cutoff))["n"]
    return by_email >= cfg["LOGIN_MAX_FAILS_PER_EMAIL"] or by_ip >= cfg["LOGIN_MAX_FAILS_PER_IP"]


def _start_session(user_id, lang):
    session.clear()
    session["user_id"] = user_id
    session["lang"] = lang
    session.permanent = True


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("dashboard.dashboard"))
    form = {}
    if request.method == "POST":
        form = request.form
        email = form.get("email", "").strip().lower()
        name = " ".join(form.get("display_name", "").split())
        password = form.get("password", "")
        lang = form.get("language", current_lang())
        errors = []
        if not EMAIL_RE.match(email):
            errors.append("err.email_invalid")
        if not name or len(name) > 80:
            errors.append("err.name_required")
        weak = check_password_strength(password)
        if weak:
            errors.append(weak)
        if password != form.get("confirm_password", ""):
            errors.append("err.password_mismatch")
        if form.get("consent") != "on":
            errors.append("err.consent_required")
        if lang not in LANGUAGES:
            lang = "en"
        if not errors and query_one("SELECT id FROM users WHERE email = %s", (email,)):
            errors.append("err.email_taken")
        if errors:
            for key in errors:
                flash(t(key), "danger")
            return render_template("auth/register.html", form=form), 400
        now = now_str()
        user_id = execute(
            "INSERT INTO users (email, display_name, password_hash, role, preferred_lang, consent_at, created_at) "
            "VALUES (%s, %s, %s, 'student', %s, %s, %s)",
            (email, name, generate_password_hash(password), lang, now, now),
        )
        _start_session(user_id, lang)
        flash(t("flash.register_ok"), "success")
        return redirect(url_for("dashboard.dashboard"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()[:190]
        password = request.form.get("password", "")
        ip = client_ip()
        if _too_many_attempts(email, ip):
            flash(t("flash.too_many_attempts"), "danger")
            return render_template("auth/login.html"), 429
        user = query_one("SELECT id, password_hash, preferred_lang FROM users WHERE email = %s", (email,))
        valid = check_password_hash(user["password_hash"] if user else _dummy(), password) and user is not None
        if not valid:
            execute("INSERT INTO login_attempts (email, ip, attempted_at) VALUES (%s, %s, %s)", (email, ip, now_str()))
            flash(t("flash.invalid_login"), "danger")
            return render_template("auth/login.html"), 401
        execute("DELETE FROM login_attempts WHERE email = %s", (email,))
        execute("UPDATE users SET last_login_at = %s WHERE id = %s", (now_str(), user["id"]))
        _start_session(user["id"], user["preferred_lang"])
        flash(t("flash.login_ok"), "success")
        return redirect(safe_next(request.args.get("next"), url_for("dashboard.dashboard")))
    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    lang = session.get("lang")
    session.clear()
    if lang:
        session["lang"] = lang
    flash(t("flash.logout_ok"), "info")
    return redirect(url_for("main.index"))

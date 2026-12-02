import json

from flask import Blueprint, Response, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database.db import execute, now_str, query_all, query_one
from utils.crypto import decrypt_json
from utils.i18n import LANGUAGES, t
from utils.security import check_password_strength, login_required

bp = Blueprint("settings", __name__)


@bp.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


@bp.route("/settings/profile", methods=["POST"])
@login_required
def profile():
    name = " ".join(request.form.get("display_name", "").split())
    lang = request.form.get("language", "en")
    if not name or len(name) > 80:
        flash(t("err.name_required"), "danger")
        return redirect(url_for("settings.settings"))
    if lang not in LANGUAGES:
        lang = "en"
    execute("UPDATE users SET display_name = %s, preferred_lang = %s WHERE id = %s", (name, lang, g.user["id"]))
    session["lang"] = lang
    flash(t("flash.profile_saved"), "success")
    return redirect(url_for("settings.settings"))


@bp.route("/settings/password", methods=["POST"])
@login_required
def change_password():
    row = query_one("SELECT password_hash FROM users WHERE id = %s", (g.user["id"],))
    if not check_password_hash(row["password_hash"], request.form.get("current_password", "")):
        flash(t("flash.wrong_password"), "danger")
        return redirect(url_for("settings.settings"))
    new = request.form.get("new_password", "")
    weak = check_password_strength(new)
    if weak:
        flash(t(weak), "danger")
        return redirect(url_for("settings.settings"))
    execute("UPDATE users SET password_hash = %s WHERE id = %s", (generate_password_hash(new), g.user["id"]))
    flash(t("flash.password_changed"), "success")
    return redirect(url_for("settings.settings"))


@bp.route("/settings/export")
@login_required
def export_data():
    user = query_one("SELECT email, display_name, preferred_lang, consent_at, created_at FROM users WHERE id = %s",
                     (g.user["id"],))
    rows = query_all("SELECT * FROM assessments WHERE user_id = %s ORDER BY created_at ASC, id ASC", (g.user["id"],))
    items = []
    for r in rows:
        private = decrypt_json(r["private_enc"]) or {}
        items.append({
            "id": r["id"], "created_at_utc": str(r["created_at"]), "focus_area": r["context"], "language": r["lang"],
            "multiple_choice_answers": json.loads(r["mcq_answers"]), "written_answers": private.get("answers", []),
            "matched_phrases": private.get("evidence", {}), "wellness_score": r["wellness_score"],
            "level": r["level"], "level_probabilities": json.loads(r["probabilities"]),
            "concern_scores": json.loads(r["nlp_scores"]), "model": "%s v%s (trained on synthetic data)" % (
                r["model_name"], r["model_version"]),
        })
    payload = {
        "exported_at_utc": now_str(),
        "note": "This is an AI-based wellness screening record, not a medical diagnosis.",
        "profile": {k: str(v) for k, v in user.items()},
        "assessments": items,
    }
    resp = Response(json.dumps(payload, ensure_ascii=False, indent=2), mimetype="application/json")
    resp.headers["Content-Disposition"] = "attachment; filename=mindcare-my-data.json"
    return resp


@bp.route("/settings/delete-assessments", methods=["POST"])
@login_required
def delete_assessments():
    execute("DELETE FROM assessments WHERE user_id = %s", (g.user["id"],))
    flash(t("flash.assessments_deleted"), "info")
    return redirect(url_for("settings.settings"))


@bp.route("/settings/delete-account", methods=["POST"])
@login_required
def delete_account():
    row = query_one("SELECT password_hash FROM users WHERE id = %s", (g.user["id"],))
    if not check_password_hash(row["password_hash"], request.form.get("password", "")):
        flash(t("flash.wrong_password"), "danger")
        return redirect(url_for("settings.settings"))
    execute("DELETE FROM assessments WHERE user_id = %s", (g.user["id"],))
    execute("DELETE FROM users WHERE id = %s", (g.user["id"],))
    session.clear()
    flash(t("flash.account_deleted"), "info")
    return redirect(url_for("main.index"))

from flask import Blueprint, abort, g, redirect, render_template, request, session

from database.db import execute
from ml.predict import get_metrics
from utils.i18n import LANGUAGES
from utils.security import safe_next

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/privacy")
def privacy():
    return render_template("privacy.html", sections=range(1, 6))


@bp.route("/terms")
def terms():
    return render_template("terms.html", points=range(1, 5))


@bp.route("/helplines")
def helplines():
    return render_template("helplines.html")


@bp.route("/about")
def about():
    metrics = get_metrics()
    models = metrics["models"]
    chart = {
        "labels": list(models.keys()),
        "datasets": {
            "accuracy": [round(m["accuracy"], 4) for m in models.values()],
            "f1": [round(m["f1_macro"], 4) for m in models.values()],
            "auc": [round(m["roc_auc_ovr_macro"], 4) for m in models.values()],
        },
    }
    importance = {}
    best = metrics["models"][metrics["selected_model"]]["feature_importance"]
    for name, value in sorted(best.items(), key=lambda kv: kv[1], reverse=True)[:8]:
        importance[name] = round(value, 4)
    return render_template("about.html", metrics=metrics, chart=chart, importance=importance)


@bp.route("/lang/<code>")
def set_language(code):
    if code not in LANGUAGES:
        abort(404)
    session["lang"] = code
    if g.user:
        execute("UPDATE users SET preferred_lang = %s WHERE id = %s", (code, g.user["id"]))
    return redirect(safe_next(request.args.get("next"), "/"))


@bp.route("/healthz")
def healthz():
    return {"status": "ok"}

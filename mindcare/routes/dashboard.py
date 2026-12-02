import json

from flask import Blueprint, g, jsonify, render_template, request

from database.db import now_str, query_all
from nlp.lexicon import CATEGORIES
from utils.i18n import t
from utils.questions import CONTEXTS
from utils.security import login_required
from utils.timefmt import format_local, to_local

bp = Blueprint("dashboard", __name__)

TIP_KEYS = ["rec.stress.2", "rec.sleep.1", "rec.low_mood.1", "rec.burnout.2", "rec.isolation.1",
            "rec.anxiety.2", "rec.general.1"]


def _user_rows(context=None, ascending=False):
    sql = "SELECT id, context, wellness_score, level, nlp_scores, created_at FROM assessments WHERE user_id = %s"
    params = [g.user["id"]]
    if context in CONTEXTS:
        sql += " AND context = %s"
        params.append(context)
    sql += " ORDER BY created_at %s, id %s" % (("ASC", "ASC") if ascending else ("DESC", "DESC"))
    return query_all(sql, params)


@bp.route("/dashboard")
@login_required
def dashboard():
    rows = _user_rows()
    stats = {"total": len(rows), "average": None, "change": None}
    if rows:
        stats["average"] = int(round(sum(r["wellness_score"] for r in rows) / len(rows)))
    if len(rows) >= 2:
        stats["change"] = rows[0]["wellness_score"] - rows[1]["wellness_score"]
    local_now = to_local(now_str())
    greeting = ("dash.good_morning" if local_now.hour < 12
                else "dash.good_afternoon" if local_now.hour < 17 else "dash.good_evening")
    tip = TIP_KEYS[local_now.toordinal() % len(TIP_KEYS)]
    return render_template("dashboard.html", latest=rows[0] if rows else None, recent=rows[:3], stats=stats,
                           greeting=greeting, tip=tip)


@bp.route("/progress")
@login_required
def progress():
    context = request.args.get("context", "")
    if context not in CONTEXTS:
        context = ""
    rows = _user_rows(context)
    best = max((r["wellness_score"] for r in rows), default=None)
    return render_template("progress.html", context=context, contexts=CONTEXTS, count=len(rows), best=best,
                           latest=rows[0]["wellness_score"] if rows else None)


@bp.route("/api/progress")
@login_required
def api_progress():
    context = request.args.get("context", "")
    rows = _user_rows(context, ascending=True)
    totals = {c: 0.0 for c in CATEGORIES}
    for r in rows:
        for cat, value in json.loads(r["nlp_scores"]).items():
            if cat in totals:
                totals[cat] += value
    n = max(1, len(rows))
    return jsonify({
        "labels": [format_local(r["created_at"], "%d/%m") for r in rows],
        "scores": [r["wellness_score"] for r in rows],
        "levels": [r["level"] for r in rows],
        "series_label": t("res.score_label"),
        "concerns": [{"label": t("cat." + c), "value": int(round(100 * totals[c] / n))} for c in CATEGORIES],
    })

import json

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from database.db import execute, now_str, query_all, query_one
from recommendations.engine import recommend
from utils.crypto import decrypt_json, encrypt_json
from utils.i18n import current_lang, t
from utils.pipeline import run_assessment
from utils.questions import CONTEXTS, build_questions, validate_submission
from utils.security import login_required

bp = Blueprint("assessment", __name__)


@bp.route("/assessment")
@login_required
def choose():
    return render_template("assessment/choose.html", contexts=CONTEXTS)


@bp.route("/assessment/new/<context>", methods=["GET", "POST"])
@login_required
def new(context):
    if context not in CONTEXTS:
        abort(404)
    form = {}
    if request.method == "POST":
        form = request.form
        mcq, written, error = validate_submission(form)
        if error:
            flash(t(error), "danger")
        else:
            result = run_assessment(mcq, written)
            private = encrypt_json({"answers": written, "evidence": result["evidence"]})
            assessment_id = execute(
                "INSERT INTO assessments (user_id, context, lang, mcq_answers, private_enc, wellness_score, level, "
                "probabilities, nlp_scores, explanation, model_name, model_version, crisis_flag, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    g.user["id"], context, current_lang(), json.dumps(mcq), private, result["score"], result["level"],
                    json.dumps(result["probabilities"]), json.dumps(result["nlp_scores"]),
                    json.dumps({**result["explanation"], "safety_override": result["safety_override"],
                                "low_text": result["low_text"]}),
                    result["model_name"], result["model_version"], 1 if result["crisis"] else 0, now_str(),
                ),
            )
            flash(t("flash.assessment_saved"), "success")
            return redirect(url_for("assessment.detail", aid=assessment_id))
    status = 400 if request.method == "POST" else 200
    return render_template(
        "assessment/form.html", context=context, form=form, questions=build_questions(context)
    ), status


def _own_assessment(aid):
    row = query_one("SELECT * FROM assessments WHERE id = %s AND user_id = %s", (aid, g.user["id"]))
    if not row:
        abort(404)
    return row


def build_view(row):
    """Turn a database row into everything the result template needs."""
    mcq = json.loads(row["mcq_answers"])
    nlp_scores = json.loads(row["nlp_scores"])
    explanation = json.loads(row["explanation"])
    private = decrypt_json(row["private_enc"]) or {"answers": [], "evidence": {}}
    level = row["level"]
    recs = recommend(level, row["context"], mcq, nlp_scores)
    concerns = sorted(((c, int(round(v * 100))) for c, v in nlp_scores.items() if v > 0), key=lambda x: -x[1])
    items = explanation.get("items", [])
    chart = {
        "labels": [t("feat." + it["feature"]) for it in items],
        "values": [it["contribution"] for it in items],
        "increase": t("res.increases"),
        "decrease": t("res.decreases"),
    }
    speech = ". ".join(
        [t("res.level_%d" % level), "%s %d" % (t("res.score_label"), row["wellness_score"])]
        + [t(r["key"]) for r in recs]
        + [t("common.disclaimer")]
    )
    return {
        "row": row,
        "level": level,
        "probabilities": [int(round(p * 100)) for p in json.loads(row["probabilities"])],
        "concerns": concerns,
        "evidence": {c: ph for c, ph in private.get("evidence", {}).items() if ph},
        "explanation": explanation,
        "chart": chart,
        "recs": recs,
        "speech": speech,
        "crisis": bool(row["crisis_flag"]),
    }


@bp.route("/assessment/<int:aid>")
@login_required
def detail(aid):
    return render_template("assessment/result.html", a=build_view(_own_assessment(aid)))


@bp.route("/assessment/<int:aid>/delete", methods=["POST"])
@login_required
def delete(aid):
    _own_assessment(aid)
    execute("DELETE FROM assessments WHERE id = %s AND user_id = %s", (aid, g.user["id"]))
    flash(t("flash.assessment_deleted"), "info")
    return redirect(url_for("assessment.history"))


@bp.route("/history")
@login_required
def history():
    rows = query_all(
        "SELECT id, context, wellness_score, level, crisis_flag, created_at FROM assessments "
        "WHERE user_id = %s ORDER BY created_at DESC, id DESC", (g.user["id"],))
    return render_template("history.html", rows=rows)

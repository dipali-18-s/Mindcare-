from flask import Blueprint, render_template

from database.db import query_all, query_one
from ml.predict import get_bundle
from utils.security import admin_required

bp = Blueprint("admin", __name__)


@bp.route("/admin")
@admin_required
def index():
    """Aggregate statistics only. Admins can never see anyone's answers or individual results."""
    users = query_one("SELECT COUNT(*) AS n FROM users WHERE role = 'student'")["n"]
    totals = query_one("SELECT COUNT(*) AS n, AVG(wellness_score) AS avg_score FROM assessments")
    return render_template(
        "admin/index.html",
        users=users,
        total=totals["n"],
        avg_score=int(round(float(totals["avg_score"]))) if totals["avg_score"] is not None else None,
        by_level=query_all("SELECT level AS k, COUNT(*) AS n FROM assessments GROUP BY level ORDER BY level"),
        by_context=query_all("SELECT context AS k, COUNT(*) AS n FROM assessments GROUP BY context ORDER BY n DESC"),
        by_lang=query_all("SELECT lang AS k, COUNT(*) AS n FROM assessments GROUP BY lang ORDER BY n DESC"),
        model=get_bundle(),
    )

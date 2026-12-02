"""Rule-based personalised recommendations. Returns translation keys, never free text."""
from nlp.lexicon import CATEGORIES

MCQ_TO_CATEGORY = {"mcq_sleep": "sleep", "mcq_mood": "low_mood", "mcq_stress": "stress",
                   "mcq_focus": "burnout", "mcq_social": "isolation"}
MCQ_ORDER = ["mcq_sleep", "mcq_mood", "mcq_stress", "mcq_focus", "mcq_social"]


def concern_ranking(mcq_scores, nlp_scores):
    """Combine the MCQ answers (0-3) and NLP scores (0-1) into one 0-1 value per category."""
    combined = {c: float(nlp_scores.get(c, 0.0)) for c in CATEGORIES}
    for name, value in zip(MCQ_ORDER, mcq_scores):
        cat = MCQ_TO_CATEGORY[name]
        combined[cat] = max(combined[cat], value / 3.0)
    return sorted(combined.items(), key=lambda kv: kv[1], reverse=True)


def recommend(level, context, mcq_scores, nlp_scores, max_categories=3):
    ranking = [(c, v) for c, v in concern_ranking(mcq_scores, nlp_scores) if v >= 0.34][:max_categories]
    recs = [{"key": "rec.level.%d" % level, "kind": "level"}]
    for cat, _value in ranking:
        recs.append({"key": "rec.%s.1" % cat, "kind": cat})
        recs.append({"key": "rec.%s.2" % cat, "kind": cat})
    if not ranking:
        recs.append({"key": "rec.general.1", "kind": "general"})
        recs.append({"key": "rec.general.2", "kind": "general"})
    recs.append({"key": "rec.context.%s" % context, "kind": "context"})
    if level == 2:
        recs.append({"key": "rec.seek_support", "kind": "support"})
    return recs

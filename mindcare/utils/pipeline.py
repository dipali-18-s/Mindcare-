"""Runs the full analysis for one check-in: NLP -> features -> ML -> explanation."""
from explainability.explain import explain
from ml.features import build_features
from ml.predict import get_bundle, predict
from nlp.analyzer import analyze_text

LOW_TEXT_WORDS = 15  # fewer words than this across all 5 answers -> text signal is unreliable


def run_assessment(mcq_scores, written_answers):
    analysis = analyze_text(written_answers)
    row = build_features(mcq_scores, analysis)
    result = predict(row)
    explanation = explain(get_bundle(), row)

    level, score, override = result["level"], result["score"], False
    if analysis["crisis"] and level < 2:  # safety rule: never show 'low' when crisis language is present
        level, override = 2, True
    if analysis["crisis"]:
        score = min(score, 39)

    return {
        "level": level,
        "score": score,
        "safety_override": override,
        "probabilities": [round(p, 4) for p in result["probabilities"]],
        "nlp_scores": analysis["scores"],
        "evidence": analysis["evidence"],
        "sentiment": analysis["sentiment"],
        "crisis": analysis["crisis"],
        "word_count": analysis["word_count"],
        "low_text": analysis["word_count"] < LOW_TEXT_WORDS,
        "explanation": explanation,
        "model_name": result["model_name"],
        "model_version": result["model_version"],
    }

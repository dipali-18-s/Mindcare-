"""Feature definitions shared by training and prediction."""
import pandas as pd

from nlp.lexicon import CATEGORIES

MCQ_FEATURES = ["mcq_sleep", "mcq_mood", "mcq_stress", "mcq_focus", "mcq_social"]
NLP_FEATURES = ["nlp_" + c for c in CATEGORIES] + ["nlp_sentiment"]
FEATURE_NAMES = MCQ_FEATURES + NLP_FEATURES
LEVELS = [0, 1, 2]  # 0 = low concern, 1 = moderate concern, 2 = high concern
HIGH_CLASS = 2


def build_features(mcq_scores, analysis):
    """mcq_scores: list of 5 ints (0-3). analysis: output of nlp.analyzer.analyze_text."""
    if len(mcq_scores) != len(MCQ_FEATURES):
        raise ValueError("Exactly %d multiple-choice scores are required" % len(MCQ_FEATURES))
    row = {name: float(v) for name, v in zip(MCQ_FEATURES, mcq_scores)}
    for cat in CATEGORIES:
        row["nlp_" + cat] = float(analysis["scores"][cat])
    row["nlp_sentiment"] = float(analysis["sentiment"])
    return row


def to_frame(rows, names=None):
    """DataFrame with the model's feature columns (a model trained on questionnaire data only uses 5 of the 13)."""
    return pd.DataFrame(rows, columns=list(names) if names else FEATURE_NAMES)

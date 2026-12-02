"""Load the trained model (training it automatically on first run) and make predictions."""
import json
import os
import threading

import joblib

from ml.features import FEATURE_NAMES, MCQ_FEATURES, to_frame
from ml.train import METRICS_PATH, MODEL_PATH, train_and_evaluate

_lock = threading.Lock()
_bundle = None


def _compatible(bundle):
    names = list(bundle["feature_names"])
    if bundle.get("synthetic", True):
        return names == list(FEATURE_NAMES)
    # a model trained on real data may use the 5 questionnaire items only, or all 13 features
    return set(MCQ_FEATURES) <= set(names) <= set(FEATURE_NAMES)


def model_is_synthetic():
    """True if the active model was trained on synthetic data (used to pick the right wording on the website)."""
    if _bundle is not None:
        return bool(_bundle.get("synthetic", True))
    try:
        with open(METRICS_PATH, encoding="utf-8") as fh:
            return bool(json.load(fh).get("synthetic", True))
    except (OSError, ValueError):
        return True


def get_bundle():
    global _bundle
    if _bundle is not None:
        return _bundle
    with _lock:
        if _bundle is None:
            if not os.path.exists(MODEL_PATH):
                print("[MindCare] No trained model found. Training on synthetic demo data (takes a few seconds)...")
                train_and_evaluate()
            _bundle = joblib.load(MODEL_PATH)
            if not _compatible(_bundle):
                print("[MindCare] Feature set changed. Retraining the model...")
                train_and_evaluate()
                _bundle = joblib.load(MODEL_PATH)
    return _bundle


def reset_bundle():
    global _bundle
    _bundle = None


def get_metrics():
    get_bundle()
    with open(METRICS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def predict(feature_row):
    """feature_row: dict of FEATURE_NAMES -> value. Returns probabilities, level and 0-100 wellness score."""
    return predict_with_bundle(get_bundle(), feature_row)


def predict_with_bundle(bundle, feature_row):
    proba = bundle["model"].predict_proba(to_frame([feature_row], bundle["feature_names"]))[0]
    proba = [float(p) for p in proba]
    level = max(range(len(proba)), key=lambda i: proba[i])
    expected = proba[1] + 2 * proba[2]  # expected concern level in 0..2
    score = int(round(100 * (1 - expected / 2)))
    return {
        "probabilities": proba,
        "level": level,
        "score": max(0, min(100, score)),
        "model_name": bundle["model_name"],
        "model_version": bundle["model_version"],
    }

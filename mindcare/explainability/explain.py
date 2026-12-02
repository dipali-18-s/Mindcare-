"""Explainable AI: which inputs pushed the model towards 'high concern'?

Primary method: SHAP TreeExplainer on the 'high concern' class output.
Fallback (only if the shap package is missing or fails): occlusion, i.e. replace one feature at a time with
its training-set average and measure how the 'high concern' probability changes.
Positive contribution = raises the likelihood of 'high concern'. Negative = lowers it.
"""
import numpy as np

from ml.features import HIGH_CLASS, to_frame

_explainers = {}


def _class_values(shap_values, cls):
    if isinstance(shap_values, list):  # older shap: list of (n, features) arrays, one per class
        return np.asarray(shap_values[cls])[0]
    arr = np.asarray(shap_values)
    if arr.ndim == 3:  # newer shap: (n, features, classes)
        return arr[0, :, cls]
    if arr.ndim == 2:
        return arr[0]
    raise ValueError("Unexpected SHAP output shape %s" % (arr.shape,))


def _shap_contributions(bundle, frame):
    import shap

    key = id(bundle["model"])
    if key not in _explainers:
        _explainers[key] = shap.TreeExplainer(bundle["model"])
    return _class_values(_explainers[key].shap_values(frame), HIGH_CLASS)


def _occlusion_contributions(bundle, frame):
    names = bundle["feature_names"]
    base = np.asarray(bundle["baseline"], dtype=float)
    batch = frame.loc[frame.index.repeat(len(names))].reset_index(drop=True)
    for j in range(len(names)):
        batch.iloc[j, j] = base[j]
    model = bundle["model"]
    p_full = model.predict_proba(frame)[0][HIGH_CLASS]
    p_occluded = model.predict_proba(batch)[:, HIGH_CLASS]
    return p_full - p_occluded


def explain(bundle, feature_row, top_k=8):
    names = bundle["feature_names"]
    frame = to_frame([feature_row], names).astype(float)
    method = "SHAP"
    try:
        contrib = _shap_contributions(bundle, frame)
    except Exception:  # shap not installed or incompatible: use the fallback and say so
        method = "Occlusion"
        contrib = _occlusion_contributions(bundle, frame)
    items = [
        {"feature": n, "value": round(float(feature_row[n]), 3), "contribution": round(float(c), 4)}
        for n, c in zip(names, contrib)
    ]
    items.sort(key=lambda it: abs(it["contribution"]), reverse=True)
    return {"method": method, "target": "high_concern", "items": items[:top_k]}

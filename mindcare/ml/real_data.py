"""Load a REAL student dataset for training MindCare's model.

Two ways to describe the data:

1. Direct format: a CSV with the MindCare columns mcq_sleep, mcq_mood, mcq_stress, mcq_focus, mcq_social (0-3)
   and a `label` column (0 = low, 1 = moderate, 2 = high concern). The 8 nlp_* columns are optional (all or none).
2. Mapping file (JSON): says which of YOUR dataset's columns become which MindCare feature, and how the label is
   built (see ml/real_data_mapping.example.json).

IMPORTANT (label leakage): the label must NOT be computed from the same questions that are used as features.
If it is, the model only memorises the scoring formula and its accuracy is meaningless. The loader refuses a column
that is used as both feature and label, and warns when column names look related.
"""
import json
import re

import pandas as pd

from ml.features import FEATURE_NAMES, LEVELS, MCQ_FEATURES, NLP_FEATURES

MIN_ROWS = 100
RECOMMENDED_ROWS = 300
MIN_PER_CLASS = 20


class DataError(ValueError):
    """The dataset or mapping file cannot be used. The message says how to fix it."""


def band_level(value, bands):
    for low, high, level in bands:
        if low <= value <= high:
            return level
    return None


def _rescale(series, low, high, reverse, column):
    if high <= low:
        raise DataError("Mapping for '%s': max must be larger than min." % column)
    values = pd.to_numeric(series, errors="coerce")
    scaled = ((values - low) / (high - low) * 3).clip(0, 3).round()
    return 3 - scaled if reverse else scaled


def _require_columns(df, columns):
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise DataError("Column(s) not found in the CSV: %s. Columns available: %s" % (
            ", ".join(missing), ", ".join(map(str, df.columns))))


def _prefix(name):
    return re.sub(r"[^a-z]", "", str(name).lower())[:3]


def _from_mapping(raw, mapping):
    features, label_spec = mapping.get("features", {}), mapping.get("label", {})
    for needed in MCQ_FEATURES:
        if needed not in features:
            raise DataError("Mapping must define all 5 questionnaire features. Missing: %s" % needed)
    unknown = set(features) - set(FEATURE_NAMES)
    if unknown:
        raise DataError("Unknown feature name(s) in mapping: %s" % ", ".join(sorted(unknown)))
    label_cols = label_spec.get("columns", [])
    if not label_cols:
        raise DataError("Mapping needs label.columns (one or more columns with optional bands).")

    feature_sources = [features[f]["column"] for f in features]
    label_sources = [c["column"] for c in label_cols]
    _require_columns(raw, feature_sources + label_sources)
    clash = set(feature_sources) & set(label_sources)
    if clash:
        raise DataError("Column(s) %s are used both as a feature and to build the label. This leaks the answer "
                        "into the inputs. Remove them from one side." % ", ".join(sorted(clash)))

    warnings = []
    for f_col in feature_sources:
        for l_col in label_sources:
            if _prefix(f_col) and _prefix(f_col) == _prefix(l_col):
                warnings.append("Feature column '%s' looks related to label column '%s'. If the label is computed "
                                "from the same questions, the model will memorise the formula and the accuracy will "
                                "be misleading." % (f_col, l_col))

    out = pd.DataFrame(index=raw.index)
    for name, spec in features.items():
        low, high = spec.get("min", 0), spec.get("max", 3)
        out[name] = _rescale(raw[spec["column"]], low, high, bool(spec.get("reverse", False)), spec["column"])

    level_parts = []
    for spec in label_cols:
        values = pd.to_numeric(raw[spec["column"]], errors="coerce")
        bands = spec.get("bands")
        if bands:
            level_parts.append(values.map(lambda v, b=bands: band_level(v, b) if pd.notna(v) else None))
        else:
            level_parts.append(values)
    levels = pd.concat(level_parts, axis=1).astype(float)
    out["label"] = levels.max(axis=1, skipna=False)
    return out, label_spec.get("rule", "label built from: " + ", ".join(label_sources)), warnings


def _from_direct(raw):
    _require_columns(raw, MCQ_FEATURES + ["label"])
    nlp_present = [c for c in NLP_FEATURES if c in raw.columns]
    if nlp_present and len(nlp_present) != len(NLP_FEATURES):
        raise DataError("Provide either all %d nlp_* columns or none of them. Found only: %s" % (
            len(NLP_FEATURES), ", ".join(nlp_present)))
    return raw[MCQ_FEATURES + nlp_present + ["label"]].apply(pd.to_numeric, errors="coerce"), \
        "label column supplied in the CSV", []


def load_real_dataset(csv_path, mapping_path=None, name=None):
    """Returns dict(df, feature_names, name, label_rule, warnings, dropped_rows) or raises DataError."""
    try:
        raw = pd.read_csv(csv_path)
    except (OSError, UnicodeDecodeError, pd.errors.ParserError) as exc:
        raise DataError("Could not read %s: %s" % (csv_path, exc)) from exc

    mapping = None
    if mapping_path:
        try:
            with open(mapping_path, encoding="utf-8") as fh:
                mapping = json.load(fh)
        except (OSError, ValueError) as exc:
            raise DataError("Could not read mapping file %s: %s" % (mapping_path, exc)) from exc
    df, rule, warnings = _from_mapping(raw, mapping) if mapping else _from_direct(raw)
    dataset_name = name or (mapping or {}).get("name") or str(csv_path)

    before = len(df)
    df = df.dropna()
    dropped = before - len(df)
    if dropped:
        warnings.append("%d row(s) with missing values were dropped." % dropped)

    for col in MCQ_FEATURES:
        if not df[col].between(0, 3).all():
            raise DataError("Column %s must contain values from 0 to 3." % col)
    if "nlp_sentiment" in df.columns:
        if not df["nlp_sentiment"].between(-1, 1).all():
            raise DataError("nlp_sentiment must be between -1 and 1.")
        for col in NLP_FEATURES[:-1]:
            if not df[col].between(0, 1).all():
                raise DataError("%s must be between 0 and 1." % col)
    df["label"] = df["label"].astype(int)
    if not df["label"].isin(LEVELS).all():
        raise DataError("Labels must be 0 (low), 1 (moderate) or 2 (high). Check the label bands in your mapping.")

    counts = df["label"].value_counts().reindex(LEVELS, fill_value=0)
    if len(df) < MIN_ROWS:
        raise DataError("Only %d usable rows. At least %d are needed to train and test." % (len(df), MIN_ROWS))
    low_classes = [str(k) for k, v in counts.items() if v < MIN_PER_CLASS]
    if low_classes:
        raise DataError("Each level needs at least %d rows. Class counts (0/1/2): %s. Adjust the label bands or "
                        "collect more data for level(s) %s." % (MIN_PER_CLASS, "/".join(map(str, counts.tolist())),
                                                                ", ".join(low_classes)))
    if len(df) < RECOMMENDED_ROWS:
        warnings.append("Only %d rows. Results will be unstable; %d or more is recommended." % (len(df), RECOMMENDED_ROWS))

    feature_names = [c for c in FEATURE_NAMES if c in df.columns]
    return {
        "df": df[feature_names + ["label"]].reset_index(drop=True),
        "feature_names": feature_names,
        "name": dataset_name,
        "label_rule": rule,
        "warnings": warnings,
        "dropped_rows": dropped,
    }

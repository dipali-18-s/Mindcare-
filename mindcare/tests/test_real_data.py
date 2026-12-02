import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from explainability.explain import explain
from ml.features import MCQ_FEATURES, FEATURE_NAMES
from ml.predict import predict_with_bundle
from ml.real_data import DataError, load_real_dataset
from ml.synthetic_data import generate
from ml.train import main as train_main, train_and_evaluate

# NOTE: these tests only check the plumbing with artificial files. They are not real student data.


def toy_survey(n=500, seed=3):
    rng = np.random.default_rng(seed)
    z = rng.uniform(0, 1, n)  # hidden "severity"
    def item(lo, hi, flip=False):
        base = (1 - z if flip else z) * (hi - lo) + lo
        return np.clip(np.round(base + rng.normal(0, 0.6, n)), lo, hi).astype(int)
    return pd.DataFrame({
        "sleep_quality": item(1, 5, flip=True), "low_mood_days": item(0, 3), "stress_level": item(1, 5),
        "focus_problem": item(1, 5), "isolation": item(1, 5),
        "phq9_total": np.round(z * 27 + rng.normal(0, 1.5, n)).clip(0, 27).astype(int),
        "gad7_total": np.round(z * 21 + rng.normal(0, 1.5, n)).clip(0, 21).astype(int),
    })


MAPPING = {
    "name": "Toy survey",
    "features": {
        "mcq_sleep": {"column": "sleep_quality", "min": 1, "max": 5, "reverse": True},
        "mcq_mood": {"column": "low_mood_days", "min": 0, "max": 3},
        "mcq_stress": {"column": "stress_level", "min": 1, "max": 5},
        "mcq_focus": {"column": "focus_problem", "min": 1, "max": 5},
        "mcq_social": {"column": "isolation", "min": 1, "max": 5},
    },
    "label": {"rule": "higher of PHQ-9 and GAD-7 band", "columns": [
        {"column": "phq9_total", "bands": [[0, 4, 0], [5, 14, 1], [15, 27, 2]]},
        {"column": "gad7_total", "bands": [[0, 4, 0], [5, 14, 1], [15, 21, 2]]}]},
}


class RealDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, df, name="d.csv"):
        path = os.path.join(self.tmp, name)
        df.to_csv(path, index=False)
        return path

    def write_map(self, mapping):
        path = os.path.join(self.tmp, "map.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(mapping, fh)
        return path

    def test_mapping_loads_rescales_and_bands(self):
        data = load_real_dataset(self.write(toy_survey()), self.write_map(MAPPING))
        df = data["df"]
        self.assertEqual(data["feature_names"], MCQ_FEATURES)
        self.assertTrue(df[MCQ_FEATURES].apply(lambda c: c.between(0, 3).all()).all())
        self.assertEqual(sorted(df["label"].unique()), [0, 1, 2])
        # sleep_quality was reversed: best sleep (5) must become 0 concern
        raw = toy_survey()
        best = raw["sleep_quality"] == 5
        self.assertTrue((df.loc[best.values, "mcq_sleep"] == 0).all())

    def test_direct_schema_and_training_marks_data_as_real(self):
        syn = generate(n_samples=500, seed=5)
        direct = syn[MCQ_FEATURES + ["label"]]
        data = load_real_dataset(self.write(direct), name="plumbing test")
        bundle, metrics = train_and_evaluate(save=False, real=data)
        self.assertFalse(metrics["synthetic"])
        self.assertEqual(metrics["data_source"], "REAL")
        self.assertEqual(metrics["feature_mode"], "survey")
        self.assertIn("TRAINED ON REAL DATA", metrics["data_notice"])
        self.assertNotIn("SYNTHETIC DATA", metrics["data_notice"])
        self.assertTrue(bundle["model_version"].endswith("-real"))
        self.assertEqual(bundle["feature_names"], MCQ_FEATURES)
        row = {n: 0.0 for n in FEATURE_NAMES}
        row.update({"mcq_sleep": 3, "mcq_mood": 3, "mcq_stress": 3, "mcq_focus": 3, "mcq_social": 3})
        result = predict_with_bundle(bundle, row)
        self.assertAlmostEqual(sum(result["probabilities"]), 1.0, places=3)
        exp = explain(bundle, row)
        self.assertTrue(all(it["feature"] in MCQ_FEATURES for it in exp["items"]))

    def test_nlp_columns_all_or_none(self):
        syn = generate(n_samples=300, seed=6)
        partial = syn[MCQ_FEATURES + ["nlp_stress", "label"]]
        with self.assertRaises(DataError):
            load_real_dataset(self.write(partial))
        full = syn[FEATURE_NAMES + ["label"]]
        self.assertEqual(load_real_dataset(self.write(full, "full.csv"))["feature_names"], FEATURE_NAMES)

    def test_rejects_bad_data(self):
        raw = toy_survey()
        leak = json.loads(json.dumps(MAPPING))
        leak["features"]["mcq_stress"]["column"] = "phq9_total"
        with self.assertRaises(DataError):
            load_real_dataset(self.write(raw), self.write_map(leak))
        with self.assertRaises(DataError):                      # missing column
            load_real_dataset(self.write(raw.drop(columns=["isolation"])), self.write_map(MAPPING))
        one_class = json.loads(json.dumps(MAPPING))
        one_class["label"]["columns"] = [{"column": "phq9_total", "bands": [[0, 27, 1]]}]
        with self.assertRaises(DataError):                      # only one level present
            load_real_dataset(self.write(raw), self.write_map(one_class))
        with self.assertRaises(DataError):                      # too few rows
            load_real_dataset(self.write(raw.head(40)), self.write_map(MAPPING))
        bad = generate(n_samples=300, seed=7)[MCQ_FEATURES + ["label"]].copy()
        bad.loc[0, "mcq_mood"] = 7
        with self.assertRaises(DataError):                      # outside 0-3
            load_real_dataset(self.write(bad, "bad.csv"))

    def test_leakage_warning_for_related_columns(self):
        raw = toy_survey().rename(columns={"stress_level": "phq9_item2"})
        mapping = json.loads(json.dumps(MAPPING))
        mapping["features"]["mcq_stress"]["column"] = "phq9_item2"
        data = load_real_dataset(self.write(raw), self.write_map(mapping))
        self.assertTrue(any("memorise" in w for w in data["warnings"]))

    def test_cli_check_and_errors(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = train_main(["--data", self.write(toy_survey()), "--map", self.write_map(MAPPING), "--check"])
        self.assertEqual(code, 0)
        self.assertIn("Dataset looks usable", out.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = train_main(["--data", self.write(toy_survey().head(30)), "--map", self.write_map(MAPPING)])
        self.assertEqual(code, 1)
        self.assertIn("DATASET PROBLEM", out.getvalue())


class WordingTests(unittest.TestCase):
    def test_website_wording_switches_for_a_real_model(self):
        from app import create_app
        from cryptography.fernet import Fernet
        tmp = tempfile.mkdtemp()
        try:
            app = create_app({"TESTING": True, "SKIP_MODEL_WARMUP": True, "DB_BACKEND": "sqlite",
                              "SQLITE_PATH": os.path.join(tmp, "t.db"), "SECRET_KEY": "k" * 24,
                              "FIELD_ENCRYPTION_KEY": Fernet.generate_key().decode()})
            data = load_real_dataset(os.path.join(tmp, "x.csv")) if False else None
            syn = generate(n_samples=400, seed=9)[MCQ_FEATURES + ["label"]]
            csv = os.path.join(tmp, "x.csv")
            syn.to_csv(csv, index=False)
            _, metrics = train_and_evaluate(save=False, real=load_real_dataset(csv, name="Toy"))
            with mock.patch("routes.main.get_metrics", return_value=metrics), \
                    mock.patch("ml.predict.model_is_synthetic", return_value=False):
                client = app.test_client()
                about = client.get("/about").get_data(as_text=True)
                home = client.get("/").get_data(as_text=True)
                terms = client.get("/terms").get_data(as_text=True)
            self.assertIn("real student dataset", about)
            self.assertIn("questionnaire answers only", about)
            self.assertNotIn("synthetic (artificial)", about)
            self.assertIn("Model trained on a real student dataset", home)
            self.assertIn("a student dataset", terms)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

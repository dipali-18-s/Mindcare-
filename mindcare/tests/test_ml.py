import unittest

from explainability.explain import explain
from ml.features import FEATURE_NAMES, build_features
from ml.synthetic_data import generate
from ml.train import train_and_evaluate
from nlp.analyzer import analyze_text
from utils.pipeline import run_assessment


class MlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.metrics = train_and_evaluate(n_samples=700, save=False)

    def test_synthetic_data_is_labelled(self):
        df = generate(n_samples=60, seed=1)
        self.assertTrue((df["data_source"] == "SYNTHETIC").all())
        self.assertEqual(set(df["label"].unique()) <= {0, 1, 2}, True)
        self.assertEqual(list(df[FEATURE_NAMES].columns), FEATURE_NAMES)

    def test_metrics_structure_and_warning(self):
        self.assertTrue(self.metrics["synthetic"])
        self.assertIn("SYNTHETIC", self.metrics["data_notice"])
        self.assertIn("Random Forest", self.metrics["models"])
        for m in self.metrics["models"].values():
            for key in ("accuracy", "f1_macro", "roc_auc_ovr_macro", "cv_f1_macro_mean", "confusion_matrix"):
                self.assertIn(key, m)
            self.assertEqual(len(m["confusion_matrix"]), 3)
        self.assertIn(self.metrics["selected_model"], self.metrics["models"])

    def test_explanation_shape(self):
        analysis = analyze_text(["stress and I can't sleep"] * 5)
        row = build_features([3, 3, 3, 2, 3], analysis)
        exp = explain(self.bundle, row)
        self.assertIn(exp["method"], ("SHAP", "Occlusion"))
        self.assertTrue(0 < len(exp["items"]) <= 8)
        self.assertEqual(exp["items"][0]["feature"] in FEATURE_NAMES, True)

    def test_pipeline_extremes(self):
        high = run_assessment([3, 3, 3, 3, 3], ["I feel so much stress and pressure", "I can't sleep and I am exhausted",
                              "lonely, no one to talk to", "exam pressure, afraid to fail", "I want to give up"])
        low = run_assessment([0, 0, 0, 0, 0], ["I feel fine and calm", "Sleeping well", "Friends are supportive",
                             "Studies going well and I feel hopeful", "A holiday would be nice"])
        self.assertEqual(high["level"], 2)
        self.assertEqual(low["level"], 0)
        self.assertGreater(low["score"], high["score"])
        self.assertAlmostEqual(sum(high["probabilities"]), 1.0, places=2)

    def test_crisis_forces_high_level(self):
        res = run_assessment([0, 0, 0, 0, 0], ["I feel fine", "I want to die", "ok", "ok fine", "calm"])
        self.assertTrue(res["crisis"])
        self.assertEqual(res["level"], 2)
        self.assertLessEqual(res["score"], 39)


if __name__ == "__main__":
    unittest.main()

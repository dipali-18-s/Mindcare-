# -*- coding: utf-8 -*-
import unittest

from nlp.analyzer import analyze_text


def active(result):
    return {k for k, v in result["scores"].items() if v > 0}


class NlpTests(unittest.TestCase):
    def test_english_detection(self):
        r = analyze_text(["I feel so much stress and I can't sleep, I am very lonely"])
        self.assertTrue({"stress", "sleep", "isolation"} <= active(r))
        self.assertLess(r["sentiment"], 0)

    def test_english_negation(self):
        r = analyze_text(["I am not stressed at all. I sleep well and feel happy"])
        self.assertEqual(active(r), set())
        self.assertGreater(r["sentiment"], 0)

    def test_negation_does_not_leak_across_but(self):
        r = analyze_text(["I am not sad but stressed"])
        self.assertIn("stress", active(r))
        self.assertNotIn("low_mood", active(r))

    def test_hindi(self):
        r = analyze_text(["मुझे बहुत तनाव है और रात को नींद नहीं आती"])
        self.assertTrue({"stress", "sleep"} <= active(r))

    def test_hindi_negation(self):
        r = analyze_text(["मुझे तनाव नहीं है पर नींद नहीं आती"])
        self.assertNotIn("stress", active(r))
        self.assertIn("sleep", active(r))

    def test_marathi(self):
        r = analyze_text(["मला खूप ताण आहे आणि झोप येत नाही, मी एकटा आहे"])
        self.assertTrue({"stress", "sleep", "isolation"} <= active(r))

    def test_intensifier_raises_score(self):
        plain = analyze_text(["I feel stress"])["scores"]["stress"]
        strong = analyze_text(["I feel very stress"])["scores"]["stress"]
        self.assertGreater(strong, plain)

    def test_crisis_detection_all_languages(self):
        for text in ("I want to die", "आत्महत्या के विचार आते हैं", "मला जगावेसे वाटत नाही"):
            self.assertTrue(analyze_text([text])["crisis"], text)
        self.assertFalse(analyze_text(["I feel fine today"])["crisis"])

    def test_empty_and_evidence_is_users_own_words(self):
        self.assertEqual(active(analyze_text([""])), set())
        r = analyze_text(["I keep worrying about exams"])
        self.assertIn("worrying", r["evidence"]["anxiety"])
        self.assertLessEqual(max(r["scores"].values()), 1.0)


if __name__ == "__main__":
    unittest.main()

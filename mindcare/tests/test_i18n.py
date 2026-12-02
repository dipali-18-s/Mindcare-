import json
import os
import re
import unittest

from nlp.lexicon import CATEGORIES
from ml.features import FEATURE_NAMES
from recommendations.engine import recommend
from utils.questions import CONTEXTS, MCQ_IDS, WRITTEN_IDS, SCALES, mcq_text_key, option_key, written_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(code):
    with open(os.path.join(ROOT, "translations", code + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


class I18nTests(unittest.TestCase):
    def test_same_keys_and_placeholders(self):
        en, hi, mr = load("en"), load("hi"), load("mr")
        for name, other in (("hi", hi), ("mr", mr)):
            self.assertEqual(set(en), set(other), name)
            for key in en:
                self.assertEqual(sorted(re.findall(r"\{(\w+)\}", en[key])),
                                 sorted(re.findall(r"\{(\w+)\}", other[key])), "%s:%s" % (name, key))
                self.assertTrue(other[key].strip(), "%s:%s empty" % (name, key))

    def test_static_keys_used_in_code_exist(self):
        en = load("en")
        pattern = re.compile(r"""\bt\(\s*['"]([a-z0-9_.]+)['"]""")
        missing = set()
        for folder in ("templates", "routes", "utils"):
            for dirpath, _dirs, files in os.walk(os.path.join(ROOT, folder)):
                for f in files:
                    if f.endswith((".html", ".py")):
                        with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                            text = fh.read()
                        # keys ending in '.' are built dynamically (e.g. t('cat.' ~ name)) and checked below
                        missing |= {k for k in pattern.findall(text) if not k.endswith(".") and k not in en}
        self.assertEqual(missing, set())

    def test_dynamic_key_families_exist(self):
        en = load("en")
        needed = []
        for c in CONTEXTS:
            needed += ["ctx.%s.name" % c, "ctx.%s.desc" % c, "rec.context.%s" % c]
        for c in CONTEXTS:
            for q in MCQ_IDS:
                needed += [mcq_text_key(c, q)] + [option_key(c, q, i) for i in range(4)]
            needed += [written_key(c, n) for n in WRITTEN_IDS]
        needed += ["res.level_%d" % i for i in range(3)] + ["res.level_desc_%d" % i for i in range(3)]
        needed += ["rec.level.%d" % i for i in range(3)]
        needed += ["cat." + c for c in CATEGORIES] + ["rec.%s.%d" % (c, i) for c in CATEGORIES for i in (1, 2)]
        needed += ["feat." + f for f in FEATURE_NAMES]
        needed += ["rec.general.1", "rec.general.2", "rec.seek_support"]
        needed += ["dash.good_morning", "dash.good_afternoon", "dash.good_evening"]
        needed += ["errpage.%d_%s" % (c, s) for c in (400, 403, 404, 500) for s in "tb"]
        needed += ["priv.s%d_%s" % (i, s) for i in range(1, 6) for s in "tb"] + ["terms.p%d" % i for i in range(1, 5)]
        needed += ["home.step%d_%s" % (i, s) for i in range(1, 4) for s in "td"]
        needed += ["home.feat%d_%s" % (i, s) for i in range(1, 5) for s in "td"]
        needed += ["faq.q%d" % i for i in range(1, 4)] + ["faq.a%d" % i for i in range(1, 4)]
        self.assertEqual([k for k in needed if k not in en], [])

    def test_each_focus_area_has_its_own_questions(self):
        for code in ("en", "hi", "mr"):
            strings = load(code)
            mcq_texts, written_texts = [], []
            for c in CONTEXTS:
                mcq_texts += [strings[mcq_text_key(c, q)] for q in MCQ_IDS]
                written_texts += [strings[written_key(c, n)] for n in WRITTEN_IDS]
            self.assertEqual(len(mcq_texts), 25)
            self.assertEqual(len(set(mcq_texts)), 25, code + ": MCQ texts must be unique across areas")
            self.assertEqual(len(written_texts), 25)
            self.assertEqual(len(set(written_texts)), 25, code + ": written texts must be unique across areas")

    def test_no_prototype_wording_on_the_website(self):
        for code in ("en", "hi", "mr"):
            blob = json.dumps(load(code), ensure_ascii=False).lower()
            for banned in ("prototype", "demo", "mca", "डेमो", "प्रोटोटाइप"):
                self.assertNotIn(banned, blob, (code, banned))

    def test_every_recommendation_key_exists(self):
        en = load("en")
        for level in range(3):
            for ctx in CONTEXTS:
                for r in recommend(level, ctx, [3, 3, 3, 3, 3], {c: 1.0 for c in CATEGORIES}):
                    self.assertIn(r["key"], en)
                for r in recommend(level, ctx, [0, 0, 0, 0, 0], {c: 0.0 for c in CATEGORIES}):
                    self.assertIn(r["key"], en)


if __name__ == "__main__":
    unittest.main()

"""Assessment structure: every focus area has its OWN 5 multiple-choice + 5 written questions.

The 5 multiple-choice questions of each area measure the same five dimensions the ML model was built on
(sleep, mood, stress, focus/energy, social support), worded for that area. The answer scale of each question
is chosen to match its wording (frequency, intensity, ease, support ...).
"""
CONTEXTS = ["general", "academic", "exam", "family_social", "career"]

# Order matters: the position of each dimension is the position of the model feature.
MCQ_IDS = ["sleep", "mood", "stress", "focus", "social"]
WRITTEN_IDS = [1, 2, 3, 4, 5]

# Which answer scale each multiple-choice question uses (translation keys scale.<name>.o0 .. o3)
SCALES = {
    "general":       {"sleep": "sleep", "mood": "freq", "stress": "intensity", "focus": "ease", "social": "connect"},
    "academic":      {"sleep": "sleep", "mood": "freq", "stress": "intensity", "focus": "ease", "social": "comfort"},
    "exam":          {"sleep": "sleep", "mood": "freq", "stress": "intensity", "focus": "ease", "social": "support"},
    "family_social": {"sleep": "sleep", "mood": "freq", "stress": "intensity", "focus": "ease", "social": "connect"},
    "career":        {"sleep": "sleep", "mood": "freq", "stress": "intensity", "focus": "ease", "social": "support"},
}

MAX_ANSWER_LEN = 1000
MIN_ANSWER_LEN = 3


def mcq_text_key(context, dim):
    return "q.%s.%s" % (context, dim)


def option_key(context, dim, index):
    return "scale.%s.o%d" % (SCALES[context][dim], index)


def written_key(context, number):
    return "w.%s.%d" % (context, number)


def build_questions(context):
    """Everything the form template needs for one focus area (translation keys only)."""
    return {
        "mcq": [
            {"id": dim, "text_key": mcq_text_key(context, dim),
             "option_keys": [option_key(context, dim, i) for i in range(4)]}
            for dim in MCQ_IDS
        ],
        "written": [{"n": n, "text_key": written_key(context, n)} for n in WRITTEN_IDS],
    }


def validate_submission(form):
    """Returns (mcq_scores, written_answers, error_key). error_key is None when valid."""
    mcq = []
    for qid in MCQ_IDS:
        raw = form.get("mcq_" + qid, "")
        if raw not in ("0", "1", "2", "3"):
            return None, None, "err.answer_all_mcq"
        mcq.append(int(raw))
    written = []
    for n in WRITTEN_IDS:
        text = " ".join(form.get("written_%d" % n, "").split())
        if len(text) < MIN_ANSWER_LEN or len(text) > MAX_ANSWER_LEN:
            return None, None, "err.answer_len"
        written.append(text)
    return mcq, written, None

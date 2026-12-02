# -*- coding: utf-8 -*-
"""SYNTHETIC training data generator.

!!! Every row produced here is artificial. It is generated from hand-written probability rules and
sentence templates in English, Hindi and Marathi. It is NOT real student data, so any accuracy measured on it
says nothing about real-world performance. The CSV written by ml/train.py carries data_source=SYNTHETIC.
"""
import numpy as np
import pandas as pd

from ml.features import FEATURE_NAMES, build_features
from nlp.analyzer import analyze_text
from nlp.lexicon import CATEGORIES

BANK = {
    "en": {
        "stress": ["I feel so much stress and pressure these days.",
                   "Everything feels overwhelming and I am under constant pressure."],
        "anxiety": ["I keep worrying about the future and feel nervous all the time.",
                    "I get anxious and panic before small things."],
        "low_mood": ["I feel sad and empty most days.", "I feel hopeless and unhappy and I cry sometimes."],
        "sleep": ["I can't sleep properly and wake up at night.", "I have insomnia and get very little sleep."],
        "academic": ["The exam pressure and pending assignments are too much.",
                     "I am afraid I will fail and fall behind with my backlog."],
        "isolation": ["I feel lonely and have no one to talk to.", "I stay alone and avoid my friends."],
        "burnout": ["I am completely exhausted and drained with no energy.", "I feel burned out and want to give up."],
        "neutral": ["I am doing fine and feeling calm.", "I enjoy time with my friends and feel supported.",
                    "My studies are going well and I feel hopeful.", "I feel happy and motivated."],
        "vague": ["Things feel heavy lately.", "I am not feeling like myself."],
    },
    "hi": {
        "stress": ["मुझे बहुत तनाव और दबाव महसूस होता है।", "सब कुछ बोझ लगता है और मैं परेशान रहता हूँ।"],
        "anxiety": ["मुझे हर समय चिंता और घबराहट रहती है।", "मुझे भविष्य का डर लगता है।"],
        "low_mood": ["मैं उदास और निराश महसूस करता हूँ।", "मुझे खालीपन लगता है और रोने का मन करता है।"],
        "sleep": ["मुझे रात को नींद नहीं आती।", "मैं कम नींद लेता हूँ और रात भर जागता रहता हूँ।"],
        "academic": ["परीक्षा का दबाव बहुत है और मैं फेल होने से डरता हूँ।",
                     "पढ़ाई में पिछड़ गया हूँ और बैकलॉग बढ़ रहे हैं।"],
        "isolation": ["मैं अकेला महसूस करता हूँ और मेरे पास बात करने के लिए कोई नहीं।",
                      "मैं दोस्तों से दूर रहता हूँ और अकेलापन लगता है।"],
        "burnout": ["मैं बहुत थका हुआ हूँ और ऊर्जा नहीं बची।", "मुझे थकान रहती है और हार मान लेने का मन करता है।"],
        "neutral": ["मैं ठीक हूँ और शांत महसूस करता हूँ।", "मुझे दोस्तों के साथ समय बिताना अच्छा लगता है।",
                    "मेरी पढ़ाई अच्छी चल रही है और मैं खुश हूँ।"],
        "vague": ["सब कुछ भारी सा लगता है।"],
    },
    "mr": {
        "stress": ["मला खूप ताण आणि दडपण जाणवते.", "सगळे ओझे वाटते आणि मी त्रस्त असतो."],
        "anxiety": ["मला सतत काळजी आणि भीती वाटते.", "मला भविष्याची चिंता वाटते."],
        "low_mood": ["मी उदास आणि निराश आहे.", "मला रिकामे वाटते आणि रडावेसे वाटते."],
        "sleep": ["मला रात्री झोप येत नाही.", "माझी झोप कमी आहे आणि रात्रभर जागा असतो."],
        "academic": ["परीक्षेचा ताण खूप आहे आणि मला नापास होण्याची भीती वाटते.",
                     "अभ्यासात मागे पडलो आहे आणि बॅकलॉग वाढत आहेत."],
        "isolation": ["मला एकटे वाटते आणि बोलायला कोणीच नाही.", "मी मित्रांपासून दूर राहतो आणि एकटेपणा जाणवतो."],
        "burnout": ["मी खूप थकलो आहे आणि उत्साह नाही.", "मला थकवा जाणवतो आणि हार मानावीशी वाटते."],
        "neutral": ["मी ठीक आहे आणि शांत वाटते.", "मला मित्रांसोबत वेळ घालवायला आवडते.",
                    "माझा अभ्यास चांगला चालला आहे आणि मी आनंदी आहे."],
        "vague": ["सगळे जड वाटते."],
    },
}

# probability of each answer option (0..3) for each latent level (0 low, 1 moderate, 2 high)
MCQ_PROBS = {
    0: [0.55, 0.30, 0.12, 0.03],
    1: [0.12, 0.35, 0.38, 0.15],
    2: [0.03, 0.12, 0.35, 0.50],
}
ACTIVE_RANGE = {0: (0, 1), 1: (1, 3), 2: (3, 6)}
P_CONCERN_SENTENCE = {0: 0.12, 1: 0.45, 2: 0.70}
P_VAGUE = 0.08
LABEL_NOISE = 0.06


def _make_answer(rng, lang, active, level):
    bank = BANK[lang]
    sentences = []
    for _ in range(int(rng.integers(1, 3))):
        r = rng.random()
        if active and r < P_CONCERN_SENTENCE[level]:
            cat = active[int(rng.integers(0, len(active)))]
            sentences.append(rng.choice(bank[cat]))
        elif r < P_CONCERN_SENTENCE[level] + P_VAGUE:
            sentences.append(rng.choice(bank["vague"]))
        else:
            sentences.append(rng.choice(bank["neutral"]))
    return " ".join(str(s) for s in sentences)


def generate(n_samples=3000, seed=42):
    """Return a DataFrame with FEATURE_NAMES + label + sample_text + language + data_source."""
    rng = np.random.default_rng(seed)
    levels = rng.choice([0, 1, 2], size=n_samples, p=[0.40, 0.33, 0.27])
    langs = rng.choice(["en", "hi", "mr"], size=n_samples, p=[0.50, 0.25, 0.25])
    rows = []
    for level, lang in zip(levels, langs):
        level = int(level)
        mcq = [int(rng.choice(4, p=MCQ_PROBS[level])) for _ in range(5)]
        lo, hi = ACTIVE_RANGE[level]
        n_active = int(rng.integers(lo, hi + 1))
        active = [CATEGORIES[i] for i in rng.choice(len(CATEGORIES), size=n_active, replace=False)]
        answers = [_make_answer(rng, str(lang), active, level) for _ in range(5)]
        analysis = analyze_text(answers)
        row = build_features(mcq, analysis)

        label = level
        if rng.random() < LABEL_NOISE:  # label noise so classes overlap like real data would
            label = 1 if level in (0, 2) else int(rng.choice([0, 2]))
        row["label"] = label
        row["sample_text"] = " | ".join(answers)
        row["language"] = str(lang)
        row["data_source"] = "SYNTHETIC"
        rows.append(row)
    return pd.DataFrame(rows, columns=FEATURE_NAMES + ["label", "sample_text", "language", "data_source"])

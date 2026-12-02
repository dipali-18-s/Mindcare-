# -*- coding: utf-8 -*-
"""Concern lexicons for English, Hindi (Devanagari) and Marathi (Devanagari).

Matching rules (see nlp/analyzer.py):
  * Latin single words must match exactly, unless they end with '*' (prefix match).
  * Devanagari words always match as prefixes (to cover Hindi/Marathi inflections).
  * Entries with spaces are phrases (each word follows the same rule).
  * 'strong' entries count 1.0, 'weak' (topic words such as 'exam') count 0.5.
This is a transparent, rule-based lexicon, not a clinical instrument.
"""

CATEGORIES = ["stress", "anxiety", "low_mood", "sleep", "academic", "isolation", "burnout"]

LEXICON = {
    "stress": {
        "strong": [
            "stress*", "overwhelm*", "pressur*", "tense", "burden*", "breaking down", "fed up",
            "can't cope", "cannot cope", "irritable", "irritated",
            "तनाव", "दबाव", "बोझ", "परेशान", "ताण", "दडपण", "ओझे", "त्रास", "त्रस्त", "वैतागल",
        ],
        "weak": ["too much", "workload", "hectic", "भारी"],
    },
    "anxiety": {
        "strong": [
            "anxi*", "worr*", "panic*", "nervous*", "fear", "fears", "fearful", "afraid", "scared",
            "restless", "overthink*", "uneasy", "dread*",
            "चिंता", "घबराहट", "घबरा", "डर", "बेचैन", "काळजी", "चिंता", "भीती", "घाबर", "अस्वस्थ",
        ],
        "weak": [],
    },
    "low_mood": {
        "strong": [
            "sad", "sadness", "depress*", "hopeless*", "empty", "cry", "crying", "cried", "worthless",
            "numb", "unhappy", "miserable", "guilty", "lost interest", "no interest", "feel low",
            "feeling low", "feel down", "feeling down", "failure", "useless", "gloomy", "tearful",
            "उदास", "निराश", "रोना", "रोता", "रोती", "रोने", "खालीपन", "बेकार", "हताश", "मन नहीं लगता",
            "रडू", "रडत", "रडावेसे", "रिकामे", "निरुपयोगी", "मन लागत नाही",
        ],
        "weak": ["bored"],
    },
    "sleep": {
        "strong": [
            "insomnia", "sleepless*", "can't sleep", "cannot sleep", "couldn't sleep", "trouble sleeping",
            "poor sleep", "bad sleep", "not sleeping", "nightmare*", "wake up at night",
            "waking up at night", "no sleep", "little sleep", "less sleep", "oversleep*",
            "sleeping too much", "sleep problems", "sleep issues", "disturbed sleep", "irregular sleep",
            "नींद नहीं", "कम नींद", "अनिद्रा", "रात भर जाग", "सो नहीं पा", "नींद पूरी नहीं", "बुरे सपने",
            "झोप येत नाही", "झोप लागत नाही", "झोप नाही", "झोप कमी", "कमी झोप", "निद्रानाश", "रात्रभर जाग",
            "झोप पूर्ण नाही",
        ],
        "weak": ["late nights", "sleepy"],
    },
    "academic": {
        "strong": [
            "fail*", "backlog*", "behind", "falling behind", "deadline*", "can't study", "cannot study",
            "unable to study", "low marks", "poor grades", "bad grades", "drop out", "dropout",
            "back to back", "exam pressure", "exam stress", "study pressure", "academic pressure",
            "फेल", "बैकलॉग", "पिछड़", "पढ़ नहीं पा", "पढ़ाई का दबाव",
            "नापास", "बॅकलॉग", "मागे पडल", "मागे पडत", "अभ्यासाचा ताण", "अभ्यास करू शकत नाही",
        ],
        "weak": [
            "exam*", "assignment*", "marks", "grades", "syllabus", "placement*", "interview*", "viva",
            "attendance", "results", "project*", "study*", "studies", "semester", "rank", "competition",
            "परीक्षा", "असाइनमेंट", "सिलेबस", "प्लेसमेंट", "इंटरव्यू", "परिणाम", "उपस्थिति", "प्रोजेक्ट", "पढ़ाई",
            "परीक्षे", "गुण", "अभ्यास", "मुलाखत", "निकाल",
        ],
    },
    "isolation": {
        "strong": [
            "lonely", "loneliness", "alone", "isolated", "isolation", "no friends", "nobody",
            "no one to talk", "no one", "left out", "avoid* people", "avoiding friends", "avoid friends",
            "withdrawn", "homesick*", "miss home", "missing home", "friendless", "disconnected",
            "अकेला", "अकेली", "अकेलापन", "कोई नहीं", "दोस्त नहीं", "घर की याद", "अलग-थलग", "अलग थलग",
            "किसी से बात नहीं", "दोस्तों से दूर",
            "एकटा", "एकटे", "एकटी", "एकटेपणा", "कोणीच नाही", "मित्र नाहीत", "घराची आठवण", "मित्रांपासून दूर",
            "कोणाशी बोलत नाही",
        ],
        "weak": [],
    },
    "burnout": {
        "strong": [
            "burnout", "burnt out", "burned out", "exhaust*", "drained", "tired", "fatigue*", "no energy",
            "low energy", "worn out", "give up", "giving up", "gave up", "tired of", "lazy",
            "can't focus", "cannot focus", "can't concentrate", "cannot concentrate", "unmotivated",
            "demotivated", "lost motivation", "no motivation",
            "थक", "थकान", "थकावट", "बर्नआउट", "ऊर्जा नहीं", "हार मान", "ध्यान नहीं लगता",
            "थकवा", "दमल", "उत्साह नाही", "कंटाळा", "लक्ष लागत नाही",
        ],
        "weak": ["lethargic"],
    },
}

# Safety phrases: never negated, never stored as text. They only raise the support banner.
CRISIS = [
    "suicid*", "kill myself", "end my life", "want to die", "wanna die", "better off dead", "self harm",
    "hurt myself", "harm myself", "no reason to live", "don't want to live", "do not want to live",
    "end it all", "take my own life", "cut myself",
    "आत्महत्या", "मर जाना", "मरना चाहत", "मर जाऊ", "जीना नहीं चाह", "जीने का मन नहीं", "जान दे दू",
    "खुद को नुकसान", "खुद को खत्म", "खुद को चोट", "अपनी जान ले",
    "मरावेसे", "मरून जा", "मरायचे आहे", "जगावेसे वाटत नाही", "जगायचे नाही", "जगावे असे वाटत नाही",
    "स्वतःला इजा", "स्वतःला संपव", "जीव द्यावा",
]

POSITIVE = [
    "good", "great", "happy", "calm", "relaxed", "hopeful", "confident", "motivated", "supported",
    "enjoy*", "grateful", "peaceful", "fine", "better", "well", "energetic", "positive", "proud",
    "cheerful", "excited", "optimistic", "fun", "love", "loved", "comfortable", "balanced", "content",
    "अच्छा", "अच्छी", "अच्छे", "खुश", "खुशी", "शांत", "ठीक", "आनंद", "उम्मीद", "आत्मविश्वास", "प्रेरित",
    "सुकून", "मजा", "बेहतर", "संतुष्ट", "सकारात्मक", "आभारी",
    "छान", "चांगल", "आनंदी", "आशा", "उत्साह", "समाधान", "बरं",
]

NEGATIVE = [
    "bad", "sad", "angry", "upset", "terrible", "awful", "worse", "worst", "hopeless*", "tired",
    "stressed", "worried", "lonely", "afraid", "anxious", "depressed", "hate", "horrible", "miserable",
    "exhausted", "overwhelmed", "frustrated", "helpless", "nervous", "scared", "failure", "useless",
    "बुरा", "बुरी", "दुखी", "उदास", "निराश", "गुस्सा", "परेशान", "थका", "थकान", "चिंता", "डर", "अकेला",
    "तनाव", "घबराहट", "बेचैन", "हताश", "बेकार", "नफरत",
    "वाईट", "दुःखी", "राग", "त्रस्त", "थकलो", "थकले", "थकवा", "काळजी", "भीती", "एकटे", "एकटा", "ताण",
    "अस्वस्थ", "कंटाळा",
]

NEGATORS = {
    "not", "no", "never", "without", "none", "hardly", "nor", "neither", "don't", "doesn't", "didn't",
    "isn't", "aren't", "wasn't", "weren't", "won't", "haven't", "hasn't",
    "नहीं", "नही", "न", "बिना",
    "नाही", "नाहीत", "नको", "नव्हे", "नव्हती", "नव्हता",
}

CONJUNCTIONS = {
    "but", "however", "though", "although", "yet", "while",
    "लेकिन", "पर", "मगर", "परंतु", "किंतु",
    "पण", "परंतु", "मात्र", "तरी",
}

INTENSIFIERS = {
    "very", "extremely", "so", "too", "really", "super", "totally", "constantly", "always", "deeply",
    "बहुत", "काफी", "बेहद", "अत्यधिक", "हमेशा", "लगातार",
    "खूप", "फार", "अतिशय", "प्रचंड", "सतत", "नेहमी", "खुपच",
}

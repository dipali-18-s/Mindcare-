# -*- coding: utf-8 -*-
"""Rule-based multilingual concern detection (English / Hindi / Marathi).

Pipeline: normalise -> split into clauses -> tokenise -> lexicon match (longest match wins)
-> negation check -> intensifier weighting -> per-category scores in 0..1.
No external NLP library is required, so it works offline and handles Devanagari text.
"""
import re
import unicodedata

from nlp.lexicon import (
    CATEGORIES, CONJUNCTIONS, CRISIS, INTENSIFIERS, LEXICON, NEGATIVE, NEGATORS, POSITIVE,
)

SCORE_CAP = 4.0  # a category reaches 1.0 when its weighted matches sum to 4
MAX_EVIDENCE = 5

_CLAUSE_SPLIT = re.compile(r"[.!?।\n;,|]+")
_TOKEN_SPLIT = re.compile(r"[\s\-–—/\\()\[\]{}\"“”:]+")
_ZERO_WIDTH = re.compile("[\u200b\u200c\u200d\ufeff]")


def normalize(text):
    text = unicodedata.normalize("NFC", str(text or ""))
    text = _ZERO_WIDTH.sub("", text).lower()
    return text.replace("\u2019", "'").replace("\u2018", "'")


def tokenize(clause):
    tokens = []
    for raw in _TOKEN_SPLIT.split(clause):
        tok = raw.strip("'")
        if tok:
            tokens.append(tok)
    return tokens


def _is_indic(s):
    return any("\u0900" <= ch <= "\u097f" for ch in s)


class _Entry:
    __slots__ = ("parts", "weight")

    def __init__(self, text, weight):
        self.weight = weight
        self.parts = []
        for word in unicodedata.normalize("NFC", text.lower().strip()).split():
            prefix = word.endswith("*") or _is_indic(word)
            self.parts.append((word.rstrip("*"), prefix))


def _compile(words, weight=1.0):
    return [_Entry(w, weight) for w in words]


_COMPILED = {
    cat: _compile(LEXICON[cat]["strong"], 1.0) + _compile(LEXICON[cat]["weak"], 0.5) for cat in CATEGORIES
}
_CRISIS = _compile(CRISIS)
_POS = _compile(POSITIVE)
_NEG = _compile(NEGATIVE)


def _matches_at(entry, tokens, i):
    if i + len(entry.parts) > len(tokens):
        return False
    for k, (word, prefix) in enumerate(entry.parts):
        tok = tokens[i + k]
        if prefix:
            if not tok.startswith(word):
                return False
        elif tok != word:
            return False
    return True


def _find(entries, tokens):
    """All (start, end, entry) matches, with overlaps resolved in favour of the longest match."""
    found = []
    for entry in entries:
        for i in range(len(tokens)):
            if _matches_at(entry, tokens, i):
                found.append((i, i + len(entry.parts), entry))
    found.sort(key=lambda m: (-(m[1] - m[0]), -m[2].weight, m[0]))
    kept, used = [], set()
    for start, end, entry in found:
        span = set(range(start, end))
        if span & used:
            continue
        used |= span
        kept.append((start, end, entry))
    kept.sort(key=lambda m: m[0])
    return kept


def _negated(tokens, start, end):
    j, steps = start - 1, 0
    while j >= 0 and steps < 3:
        if tokens[j] in CONJUNCTIONS:
            break
        if tokens[j] in NEGATORS:
            return True
        j, steps = j - 1, steps + 1
    j, steps = end, 0
    while j < len(tokens) and steps < 2:
        if tokens[j] in CONJUNCTIONS:
            break
        if tokens[j] in NEGATORS:
            return True
        j, steps = j + 1, steps + 1
    return False


def _intensified(tokens, start):
    return any(tok in INTENSIFIERS for tok in tokens[max(0, start - 2):start])


def analyze_text(answers):
    """Analyse a list of free-text answers.

    Returns dict(scores, evidence, sentiment, crisis, word_count).
    scores: category -> 0..1; evidence: category -> list of matched phrases (user's own words).
    """
    raw = {c: 0.0 for c in CATEGORIES}
    evidence = {c: [] for c in CATEGORIES}
    pos = neg = 0.0
    words = 0
    crisis = False

    for answer in answers:
        for clause in _CLAUSE_SPLIT.split(normalize(answer)):
            tokens = tokenize(clause)
            if not tokens:
                continue
            words += len(tokens)
            if _find(_CRISIS, tokens):
                crisis = True
            for cat in CATEGORIES:
                for start, end, entry in _find(_COMPILED[cat], tokens):
                    if _negated(tokens, start, end):
                        continue
                    raw[cat] += entry.weight * (1.5 if _intensified(tokens, start) else 1.0)
                    phrase = " ".join(tokens[start:end])
                    if phrase not in evidence[cat] and len(evidence[cat]) < MAX_EVIDENCE:
                        evidence[cat].append(phrase)
            for start, end, _entry in _find(_POS, tokens):
                if _negated(tokens, start, end):
                    neg += 1.0
                else:
                    pos += 1.0
            for start, end, _entry in _find(_NEG, tokens):
                if _negated(tokens, start, end):
                    pos += 0.5
                else:
                    neg += 1.0

    scores = {c: round(min(raw[c], SCORE_CAP) / SCORE_CAP, 3) for c in CATEGORIES}
    sentiment = round((pos - neg) / max(1.0, pos + neg), 3)
    return {
        "scores": scores,
        "evidence": evidence,
        "sentiment": sentiment,
        "crisis": crisis,
        "word_count": words,
    }

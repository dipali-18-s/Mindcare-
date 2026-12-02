"""Very small translation system: one flat JSON file per language."""
import json
import os

from flask import g, session

LANGUAGES = {
    "en": {"name": "English", "speech": "en-IN"},
    "hi": {"name": "हिन्दी", "speech": "hi-IN"},
    "mr": {"name": "मराठी", "speech": "mr-IN"},
}
DEFAULT_LANG = "en"
_STRINGS = {}


def init_app(app):
    folder = os.path.join(app.root_path, "translations")
    for code in LANGUAGES:
        with open(os.path.join(folder, code + ".json"), encoding="utf-8") as fh:
            _STRINGS[code] = json.load(fh)
    app.jinja_env.globals.update(
        t=t, current_lang=current_lang, LANGUAGES=LANGUAGES, speech_code=speech_code
    )


def all_strings():
    return _STRINGS


def current_lang():
    code = session.get("lang")
    if code in LANGUAGES:
        return code
    user = g.get("user")
    if user and user.get("preferred_lang") in LANGUAGES:
        return user["preferred_lang"]
    return DEFAULT_LANG


def speech_code(lang=None):
    return LANGUAGES[lang or current_lang()]["speech"]


def t_lang(key, lang, **kwargs):
    text = _STRINGS.get(lang, {}).get(key) or _STRINGS[DEFAULT_LANG].get(key) or key
    return text.format(**kwargs) if kwargs else text


def t(key, **kwargs):
    return t_lang(key, current_lang(), **kwargs)

"""Field-level encryption (Fernet / AES-128-CBC + HMAC) for sensitive text."""
import json

from cryptography.fernet import Fernet, InvalidToken
from flask import current_app


def init_app(app):
    try:
        app.extensions["field_cipher"] = Fernet(app.config["FIELD_ENCRYPTION_KEY"].encode("ascii"))
    except (ValueError, TypeError) as exc:
        raise RuntimeError(
            "FIELD_ENCRYPTION_KEY is invalid. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
        ) from exc


def _cipher():
    return current_app.extensions["field_cipher"]


def encrypt_json(obj):
    raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    return _cipher().encrypt(raw).decode("ascii")


def decrypt_json(token):
    """Returns the original object, or None if the token cannot be decrypted."""
    try:
        return json.loads(_cipher().decrypt(token.encode("ascii")).decode("utf-8"))
    except (InvalidToken, ValueError, AttributeError):
        return None

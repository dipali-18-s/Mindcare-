"""MindCare - application factory.

Run in development:   python app.py
Run in production:    gunicorn wsgi:app
"""
import logging
import os
import secrets

from cryptography.fernet import Fernet
from flask import Flask, render_template

from config import Config
from database import db as database
from utils import crypto, i18n, security
from utils.timefmt import format_local

PLACEHOLDER_VALUES = {"", "change-me", "changeme", "your-secret-key"}


def _persistent_dev_secret(path, generator):
    """Development convenience: create a key once and reuse it so data survives restarts."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    value = generator()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(value)
    return value


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    production = app.config["APP_ENV"] == "production"
    instance_dir = os.path.join(app.root_path, "instance")
    for key, filename, generator in (
        ("SECRET_KEY", "dev_secret.key", lambda: secrets.token_urlsafe(48)),
        ("FIELD_ENCRYPTION_KEY", "dev_field.key", lambda: Fernet.generate_key().decode()),
    ):
        if app.config.get(key, "") in PLACEHOLDER_VALUES:
            if production:
                raise RuntimeError("%s must be set in .env when APP_ENV=production" % key)
            app.config[key] = _persistent_dev_secret(os.path.join(instance_dir, filename), generator)
            logging.warning("%s not set; using a development key stored in instance/%s", key, filename)
    if production and not app.config["SESSION_COOKIE_SECURE"]:
        logging.warning("SESSION_COOKIE_SECURE is false. Set it to true when serving over HTTPS.")

    crypto.init_app(app)
    database.init_app(app)
    i18n.init_app(app)
    security.init_app(app)

    from routes import register

    register(app)

    @app.context_processor
    def _model_wording():
        from ml.predict import model_is_synthetic

        synthetic = model_is_synthetic()
        return {"model_synthetic": synthetic,
                "model_badge": i18n.t("common.synthetic" if synthetic else "common.trained_real")}

    app.add_template_filter(lambda v, fmt="%d/%m/%Y %H:%M": format_local(v, fmt), "localdt")

    def _make_error_handler(status, key_code):
        def handler(_exc):
            return render_template("errors/error.html", code=status, key_code=key_code), status

        return handler

    for status, key_code in ((400, 400), (403, 403), (404, 404), (413, 400), (500, 500)):
        app.register_error_handler(status, _make_error_handler(status, key_code))

    if not app.config["SKIP_MODEL_WARMUP"]:
        from ml.predict import get_bundle

        get_bundle()  # loads the model (trains it on first run)
    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=application.config["DEBUG"],
    )

from datetime import timedelta

from flask import current_app

from database.db import parse_dt


def to_local(value):
    dt = parse_dt(value)
    if dt is None:
        return None
    return dt + timedelta(minutes=current_app.config["DISPLAY_UTC_OFFSET_MINUTES"])


def format_local(value, fmt="%d/%m/%Y %H:%M"):
    dt = to_local(value)
    return dt.strftime(fmt) if dt else ""

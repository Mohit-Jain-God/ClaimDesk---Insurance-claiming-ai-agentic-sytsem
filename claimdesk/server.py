"""Loopback records workspace. Only explicit server settings are read from .env."""

import os
from importlib import import_module
from pathlib import Path

from dotenv import dotenv_values


def create_app():
    settings = dotenv_values(
        Path(__file__).resolve().parents[1] / ".env",
        encoding="utf-8-sig",
        interpolate=False,
    )
    for key in (
        "CLAIMDESK_LIVE",
        "GEMINI_API_KEY",
        "GEMINI_MODEL",
        "GEMINI_RETRIES",
        "GEMINI_TIMEOUT",
        "GEMINI_TEMPERATURE",
        "GEMINI_MAX_TOKENS",
    ):
        if settings.get(key):
            os.environ.setdefault(key, settings[key])
    os.environ["CLAIMDESK_RECORDS"] = "1"
    os.environ["CLAIMDESK_DEMO"] = "0"
    return import_module("claimdesk.api").app

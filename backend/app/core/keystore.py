"""The Gemini API key and model name, kept in backend/data/keys.json (never in the browser,
never in git). The key can also come from the GEMINI_API_KEY environment variable."""

import json
import os

from .stages.correct import DEFAULT_MODEL


def load_settings(path):
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_settings(path, settings):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)   # only this user can read it
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)
    os.replace(tmp, path)


def mask(key):
    """'AIzaSyABCDEFGH1234' -> 'AIza…1234' (the browser never gets the full key). """
    if not key:
        return ""
    return key[:4] + "…" + key[-4:] if len(key) > 12 else "…"


def get_api_key(path):
    return load_settings(path).get("api_key") or os.environ.get("GEMINI_API_KEY") or None


def key_source(path):
    if load_settings(path).get("api_key"):
        return "saved"
    return "environment" if os.environ.get("GEMINI_API_KEY") else "none"  #note need to palce key in the .env


def get_model(path):
    return load_settings(path).get("model") or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
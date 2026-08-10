"""
Local settings store for the desktop app.

Persists user settings (Anthropic API key, model, company context) to a
settings.json in the per-user data directory, with 0600 permissions so the
key is not world-readable. Environment variables act as fallbacks, so the
existing server workflow (ANTHROPIC_API_KEY etc.) keeps working.
"""

import json
import os
import threading

from app.config import (
    SETTINGS_PATH,
    ANTHROPIC_MODEL,
    COMPANY_NAME,
    COMPANY_CONTEXT,
)

_lock = threading.Lock()

_DEFAULTS = {
    "anthropic_api_key": "",
    "model": "",
    "company_name": "",
    "company_context": "",
}


def _read() -> dict:
    if SETTINGS_PATH.exists():
        try:
            data = json.loads(SETTINGS_PATH.read_text())
            return {**_DEFAULTS, **{k: data.get(k, v) for k, v in _DEFAULTS.items()}}
        except (json.JSONDecodeError, OSError):
            return dict(_DEFAULTS)
    return dict(_DEFAULTS)


def get_settings() -> dict:
    return _read()


def save_settings(patch: dict) -> dict:
    """Merge and persist. Only known keys are written. None values are ignored."""
    with _lock:
        current = _read()
        for key in _DEFAULTS:
            if key in patch and patch[key] is not None:
                current[key] = patch[key]
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_PATH.write_text(json.dumps(current, indent=2))
        try:
            os.chmod(SETTINGS_PATH, 0o600)
        except OSError:
            pass
    return current


# --- accessors used by the AI engine ---------------------------------------
def get_api_key() -> str:
    return (
        _read().get("anthropic_api_key")
        or os.getenv("ANTHROPIC_API_KEY")
        or os.getenv("ANTHROPIC_AUTH_TOKEN")
        or ""
    )


def get_model() -> str:
    return _read().get("model") or ANTHROPIC_MODEL


def get_company() -> tuple[str, str]:
    s = _read()
    return (
        s.get("company_name") or COMPANY_NAME,
        s.get("company_context") or COMPANY_CONTEXT,
    )


def is_configured() -> bool:
    return bool(get_api_key())

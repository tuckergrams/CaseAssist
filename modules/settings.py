# modules/settings.py
# Pure helpers for reading and writing the project-root .env file.

import os
import re

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ENV_PATH = os.path.join(PROJECT_ROOT, ".env")

# Keys we expose on the settings page.
SETTINGS_KEYS = ["ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"]

DEFAULT_MODEL = "claude-opus-4-5"


def _parse_env(text: str) -> dict:
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def _render_env(values: dict, preserved_lines: list[str]) -> str:
    """Re-render the .env, preserving unknown lines (comments, other vars)."""
    known_keys = set(values.keys())
    new_lines = []

    # Keep lines we don't manage (comments, blanks, other vars), replacing
    # in-place when a managed key appears.
    seen = set()
    for raw in preserved_lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            new_lines.append(raw)
            continue
        key = stripped.split("=", 1)[0].strip()
        if key in known_keys:
            new_lines.append(f'{key}={values[key]}')
            seen.add(key)
        else:
            new_lines.append(raw)

    # Append any managed keys not already in the file
    for key in known_keys - seen:
        new_lines.append(f'{key}={values[key]}')

    return "\n".join(new_lines) + ("\n" if new_lines and not new_lines[-1].endswith("\n") else "")


def load_settings() -> dict:
    """Return the current values for managed settings. Values come from the
    process environment (so a freshly-launched app reflects what the user
    has already set). Missing keys return an empty string."""
    return {key: os.environ.get(key, "") for key in SETTINGS_KEYS}


def save_settings(new_values: dict) -> tuple[bool, str]:
    """Write the given keys to the .env file and update os.environ. Returns
    (success, message). Only keys in SETTINGS_KEYS are written."""
    filtered = {
        key: (new_values.get(key) or "").strip()
        for key in SETTINGS_KEYS
        if key in new_values
    }

    try:
        existing = ""
        if os.path.exists(ENV_PATH):
            with open(ENV_PATH, "r", encoding="utf-8") as f:
                existing = f.read()

        preserved_lines = existing.splitlines()
        current = _parse_env(existing)
        current.update(filtered)

        new_text = _render_env(current, preserved_lines)
        with open(ENV_PATH, "w", encoding="utf-8") as f:
            f.write(new_text)

        # Update the running process so new API calls use the new values
        for key, val in filtered.items():
            if val:
                os.environ[key] = val
            else:
                os.environ.pop(key, None)
    except OSError as e:
        return False, f"Couldn't write .env: {e}"

    return True, "Settings saved."


def mask_key(value: str) -> str:
    """Return a partially-hidden version of a secret for display."""
    if not value:
        return ""
    if len(value) <= 8:
        return "•" * len(value)
    return f"{value[:4]}{'•' * (len(value) - 8)}{value[-4:]}"
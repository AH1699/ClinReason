"""Prospective OpenRouter-only credential reader; no network or secret logging.

Kept separate from the source-pinned Gemini/MiniMax settings allowlist.
Pass read_api_key as Transport's key_reader after native admission is wired.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

NAME = "OPENROUTER_API_KEY"
DEFAULT_FILE = Path(__file__).resolve().parents[2] / ".env.openrouter.local"


def read_api_key(
    env_file: str | Path = DEFAULT_FILE,
    *,
    environ: Mapping[str, str] | None = None,
) -> str:
    """Environment takes precedence over one literal, dedicated file setting."""
    variables = os.environ if environ is None else environ
    value = variables.get(NAME, "").strip()
    if not value:
        try:
            lines = Path(env_file).read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            raise ValueError("OpenRouter credential file unavailable") from None
        found = False
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, separator, literal = line.partition("=")
            if not separator or name.strip() != NAME or found:
                raise ValueError("OpenRouter credential file has an unsupported or duplicate setting")
            found = True
            value = literal.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
    if (
        not value
        or value in {"replace-with-your-key", "YOUR_OPENROUTER_KEY"}
        or not value.isascii()
        or any(c.isspace() or c in "\"'`$\\" for c in value)
    ):
        raise ValueError("OpenRouter credential is missing or malformed")
    return value

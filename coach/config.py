"""Load API keys: from st.secrets when deployed, from .env when running locally.

Saving writing to `records/` is allowed only locally and only when SAVE_RECORDS=1 is set,
so the deployed app never stores other people's writing on the server.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
DOTENV_PATH = ROOT / ".env"
REQUIRED_KEYS = ("OPENROUTER_API_KEY", "OPENDICT_KEY")
# Paid coach model chosen 12/18 (the free ones kept failing); AGENT_MODEL in .env must be on the allowlist.
DEFAULT_AGENT_MODEL = "anthropic/claude-haiku-5.5"


class ConfigError(RuntimeError):
    """A required key is missing. `missing` lists the names (never the values)."""

    def __init__(self, message: str = "", missing: list | None = None):
        super().__init__(message)
        self.missing = list(missing or [])


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str = field(repr=False)
    opendict_key: str = field(repr=False)
    source: str  # "secrets" (deployed) or "env" (local)
    save_records: bool
    agent_model: str = DEFAULT_AGENT_MODEL


def streamlit_secrets() -> dict:
    """Return st.secrets as a dict, or {} when there is no secrets file (local run)."""
    try:
        import streamlit as st

        return dict(st.secrets)
    except Exception:  # no secrets.toml, or not running under Streamlit
        return {}


def load_settings(
    secrets: Mapping[str, object] | None = None,
    environ: Mapping[str, str] | None = None,
    dotenv_path: Path = DOTENV_PATH,
) -> Settings:
    secrets = streamlit_secrets() if secrets is None else secrets
    environ = os.environ if environ is None else environ
    deployed = bool(secrets)  # Streamlit Cloud has secrets; a local run uses .env instead

    if deployed:
        values = dict(secrets)
    else:
        values = {k: v for k, v in dotenv_values(dotenv_path).items() if v is not None}
        values.update(environ)

    missing = [key for key in REQUIRED_KEYS if not values.get(key)]
    if missing:
        raise ConfigError(
            "Missing " + ", ".join(missing)
            + ". Set them in .env locally or in the app's Secrets on Streamlit Community Cloud.",
            missing=missing,
        )
    return Settings(
        openrouter_api_key=str(values["OPENROUTER_API_KEY"]),
        opendict_key=str(values["OPENDICT_KEY"]),
        source="secrets" if deployed else "env",
        save_records=not deployed and str(values.get("SAVE_RECORDS")) == "1",
        agent_model=str(values.get("AGENT_MODEL") or DEFAULT_AGENT_MODEL),
    )

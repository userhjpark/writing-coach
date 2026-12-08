"""Settings come from st.secrets when deployed and from .env locally.

These tests never read the real .env: they pass their own secrets, environment, and dotenv path.
"""
from pathlib import Path

import pytest

from coach.config import ConfigError, load_settings

SECRETS = {"OPENROUTER_API_KEY": "sk-secret", "OPENDICT_KEY": "dict-secret"}


def write_dotenv(tmp_path: Path, text: str) -> Path:
    path = tmp_path / ".env"
    path.write_text(text, encoding="utf-8")
    return path


def test_deployed_reads_keys_from_secrets(tmp_path):
    settings = load_settings(secrets=SECRETS, environ={}, dotenv_path=tmp_path / "missing.env")
    assert settings.openrouter_api_key == "sk-secret"
    assert settings.opendict_key == "dict-secret"
    assert settings.source == "secrets"


def test_local_reads_keys_from_dotenv(tmp_path):
    dotenv = write_dotenv(tmp_path, "OPENROUTER_API_KEY=sk-local\nOPENDICT_KEY=dict-local\n")
    settings = load_settings(secrets={}, environ={}, dotenv_path=dotenv)
    assert settings.openrouter_api_key == "sk-local"
    assert settings.opendict_key == "dict-local"
    assert settings.source == "env"


def test_environment_overrides_dotenv(tmp_path):
    dotenv = write_dotenv(tmp_path, "OPENROUTER_API_KEY=sk-file\nOPENDICT_KEY=dict-file\n")
    settings = load_settings(secrets={}, environ={"OPENROUTER_API_KEY": "sk-shell"}, dotenv_path=dotenv)
    assert settings.openrouter_api_key == "sk-shell"
    assert settings.opendict_key == "dict-file"


def test_secrets_win_over_dotenv(tmp_path):
    dotenv = write_dotenv(tmp_path, "OPENROUTER_API_KEY=sk-file\nOPENDICT_KEY=dict-file\n")
    settings = load_settings(secrets=SECRETS, environ={}, dotenv_path=dotenv)
    assert settings.openrouter_api_key == "sk-secret"


def test_missing_key_raises_without_echoing_values(tmp_path):
    with pytest.raises(ConfigError) as err:
        load_settings(secrets={"OPENROUTER_API_KEY": "sk-secret"}, environ={}, dotenv_path=tmp_path / "x")
    assert "OPENDICT_KEY" in str(err.value)
    assert "sk-secret" not in str(err.value)


def test_keys_are_hidden_in_repr(tmp_path):
    settings = load_settings(secrets=SECRETS, environ={}, dotenv_path=tmp_path / "x")
    assert "sk-secret" not in repr(settings)


def test_records_are_off_by_default_locally(tmp_path):
    dotenv = write_dotenv(tmp_path, "OPENROUTER_API_KEY=a\nOPENDICT_KEY=b\n")
    assert load_settings(secrets={}, environ={}, dotenv_path=dotenv).save_records is False


def test_records_can_be_turned_on_locally(tmp_path):
    dotenv = write_dotenv(tmp_path, "OPENROUTER_API_KEY=a\nOPENDICT_KEY=b\nSAVE_RECORDS=1\n")
    assert load_settings(secrets={}, environ={}, dotenv_path=dotenv).save_records is True


def test_records_are_never_saved_when_deployed(tmp_path):
    # Streamlit Cloud also exports secrets as environment variables, so the flag can reach environ.
    secrets = {**SECRETS, "SAVE_RECORDS": "1"}
    settings = load_settings(secrets=secrets, environ={"SAVE_RECORDS": "1"}, dotenv_path=tmp_path / "x")
    assert settings.save_records is False

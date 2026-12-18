import socket
import sys
from pathlib import Path

import pytest

# Make the `coach` package importable when pytest is run from any directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests never call a real API."""

    def refuse(*args, **kwargs):
        raise AssertionError("A test tried to open a network connection.")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture(autouse=True)
def no_real_settings(monkeypatch):
    """The app never loads the real .env during tests; tests that need services inject fakes."""
    from coach import config

    def refuse(*args, **kwargs):
        raise config.ConfigError("Tests do not read real keys.")

    monkeypatch.setattr(config, "load_settings", refuse)


@pytest.fixture(autouse=True)
def allow_test_models(monkeypatch):
    """The real allowlist is tested in test_model.py; other tests use made-up model ids."""
    from coach.agent import model

    monkeypatch.setattr(model, "ALLOWED_MODELS", model.REAL_ALLOWED | {"vendor/model:free", "v/m:free"})

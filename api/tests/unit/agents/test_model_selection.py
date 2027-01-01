"""Modellwahl der fünf Agenten ohne externe Anfragen prüfen."""

from importlib import import_module

import pytest

from app.agents.base import get_model
from app.core.config import Settings, settings


@pytest.fixture(autouse=True)
def clean_model_env(monkeypatch):
    for name in Settings.model_fields:
        if name.startswith("AGENT_MODEL_"):
            monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize("role", ["tagging", "quality", "chat", "prompt", "workflow"])
def test_agent_model(monkeypatch, role):
    module = import_module(f"app.agents.{role}_agent")
    factory = getattr(module, f"get_{role}_agent")
    cache = f"_{role.upper()}_AGENT"
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(settings, "AGENT_MODEL_DEFAULT", "standard")
    key = f"AGENT_MODEL_{role.upper()}"
    defaults = Settings(_env_file=None)
    monkeypatch.setattr(settings, key, getattr(defaults, key))
    monkeypatch.setattr(module, cache, None)
    expected = "claude-haiku-4-5-20251001" if role in {"tagging", "prompt"} else "standard"
    assert factory().model.model_name == expected

    monkeypatch.setattr(settings, key, "anderes-modell")
    monkeypatch.setattr(module, cache, None)
    assert factory().model.model_name == "anderes-modell"
    assert get_model().model_name == "standard"


def test_settings_from_env_file(tmp_path, monkeypatch):
    env = tmp_path / "settings.env"
    env.write_text("AGENT_MODEL_DEFAULT=sonnet\nAGENT_MODEL_CHAT=chat\n", encoding="utf-8")
    monkeypatch.setenv("AGENT_MODEL_QUALITY", "qualitaet")
    config = Settings(_env_file=env)
    assert config.AGENT_MODEL_DEFAULT == "sonnet"
    assert config.AGENT_MODEL_CHAT == "chat"
    assert config.AGENT_MODEL_QUALITY == "qualitaet"


def test_model_requires_key(monkeypatch):
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", None)
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        get_model("anderes-modell")


def test_empty_model_settings_use_defaults(monkeypatch):
    monkeypatch.setenv("AGENT_MODEL_DEFAULT", " ")
    monkeypatch.setenv("AGENT_MODEL_TAGGING", "")
    monkeypatch.setenv("AGENT_MODEL_CHAT", " ")
    monkeypatch.setenv("AGENT_MODEL_WORKFLOW", "  workflow  ")
    config = Settings(_env_file=None)
    assert config.AGENT_MODEL_DEFAULT == "claude-sonnet-5-6"
    assert config.AGENT_MODEL_TAGGING == "claude-haiku-4-5-20251001"
    assert config.AGENT_MODEL_CHAT is None
    assert config.AGENT_MODEL_WORKFLOW == "workflow"

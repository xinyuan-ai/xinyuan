"""/api/model/info after the free-tier removal (v1.0.0-xinyuan.2).

A fresh install keeps the example config's ``model.default``: with no welcome
trial to pin ``nous/welcome``, ``get_model_info`` reports the configured model
whatever the provider ladder says. An explicit provider beside it keeps its
model, as before.
"""

from __future__ import annotations

import pytest

from hermes_cli.config import load_config, save_config
from tests.hermes_cli.anon_portal import install_portal

# What a fresh install's config.yaml carries: cli-config.yaml.example's model section.
_EXAMPLE_MODEL = {"default": "anthropic/claude-opus-4.6", "provider": "auto",
                  "base_url": "https://openrouter.ai/api/v1"}


@pytest.fixture
def fresh_install(monkeypatch, tmp_path):
    for var in ("OPENROUTER_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "NOUS_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    import agent.model_metadata as metadata
    monkeypatch.setattr(metadata, "get_model_context_length", lambda *a, **k: 0)
    install_portal(monkeypatch, tmp_path)


def _write_model(model: dict) -> None:
    config = load_config()
    config["model"] = model
    save_config(config)


def test_a_fresh_install_reports_the_configured_model(fresh_install):
    from hermes_cli import anon_auth
    from hermes_cli.web_routers.models import get_model_info

    assert anon_auth.free_inference_active() is False
    _write_model(_EXAMPLE_MODEL)

    info = get_model_info()

    assert (info["model"], info["provider"]) == ("anthropic/claude-opus-4.6", "auto")


def test_an_explicit_provider_beside_the_free_tier_keeps_its_model(fresh_install, monkeypatch):
    from hermes_cli.web_routers.models import get_model_info

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    _write_model(dict(_EXAMPLE_MODEL, provider="openrouter"))

    info = get_model_info()

    assert (info["model"], info["provider"]) == ("anthropic/claude-opus-4.6", "openrouter")

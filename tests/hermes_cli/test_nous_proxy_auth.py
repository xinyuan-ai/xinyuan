"""Nous proxy authentication after the removal (v1.0.0-xinyuan.2).

The Nous Portal upstream adapter is gone with the sign-in: its module cannot be
imported, the registry holds no ``nous_portal`` row, and no proxy credential is
ever resolved for Nous — so there is no profile/global auth fallback to follow
and no refresh to quarantine a dead grant with. A stored Nous login is inert:
the resolver returns ``{}`` without touching the network or the store.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hermes_cli.auth import resolve_nous_runtime_credentials
from hermes_cli.proxy.adapters import ADAPTERS, get_adapter


def test_nous_portal_adapter_is_removed():
    with pytest.raises(ModuleNotFoundError):
        import hermes_cli.proxy.adapters.nous_portal  # noqa: F401
    assert "nous_portal" not in ADAPTERS
    with pytest.raises(ValueError, match="Unknown proxy upstream provider"):
        get_adapter("nous_portal")


def _homes(tmp_path, monkeypatch):
    """A profile home and a global home, each with a stored Nous login."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    global_home = tmp_path / ".hermes"
    profile_home = global_home / "profiles" / "proxy-worker"
    profile_home.mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(profile_home))
    (profile_home / "auth.json").write_text(json.dumps({"version": 1, "providers": {
        "nous": {"access_token": "profile-access", "refresh_token": "profile-refresh"},
    }}))
    (global_home / "auth.json").write_text(json.dumps({"version": 1, "providers": {
        "nous": {"access_token": "global-access", "refresh_token": "global-refresh"},
    }}))
    return global_home, profile_home


def test_no_proxy_credential_is_resolved_for_a_stored_nous_login(tmp_path, monkeypatch):
    """Regression for #98098, inverted: proxy readiness no longer follows any
    profile/global auth fallback, because no Nous credential is ever resolved."""
    _homes(tmp_path, monkeypatch)
    assert resolve_nous_runtime_credentials() == {}


def test_a_dead_stored_grant_is_never_refreshed_or_quarantined(tmp_path, monkeypatch):
    """The old refresh loop quarantined a dead borrowed grant in the root store
    and a root sign-in landing mid-refresh had to survive it. Now nothing
    refreshes: the dead grant stays exactly as stored, and a root login written
    afterwards lands untouched."""
    global_home, profile_home = _homes(tmp_path, monkeypatch)
    (global_home / "auth.json").write_text(json.dumps({"version": 1, "providers": {
        "nous": {"access_token": "dead-access", "refresh_token": "dead-refresh"},
    }}))

    assert resolve_nous_runtime_credentials() == {}
    assert json.loads((global_home / "auth.json").read_text())["providers"]["nous"] == {
        "access_token": "dead-access", "refresh_token": "dead-refresh"}

    new_login = {"access_token": "fresh-access", "refresh_token": "fresh-refresh"}
    (global_home / "auth.json").write_text(json.dumps({"version": 1, "providers": {"nous": new_login}}))
    assert json.loads((global_home / "auth.json").read_text())["providers"]["nous"] == new_login
    assert "nous" in json.loads((profile_home / "auth.json").read_text()).get("providers", {})

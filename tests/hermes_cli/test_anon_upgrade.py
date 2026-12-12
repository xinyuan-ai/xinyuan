"""``hermes auth upgrade`` after the removal (v1.0.0-xinyuan.2).

The plain device-code sign-in is gone, so there is no upgrade: ``upgrade_guest``
returns 1, prints the failure, saves nothing and touches no network. No free
tier's apps move anywhere, and ``hermes model`` no longer offers a Nous login.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from hermes_cli import anon_auth
from hermes_cli.anon_sign_in import UPGRADE_NOT_COMPLETED
from hermes_cli.auth import _load_auth_store


def _args():
    return SimpleNamespace(no_browser=True, timeout=None)


def test_upgrade_guest_returns_1_and_prints_the_failure(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    assert anon_auth.upgrade_guest(_args()) == 1
    assert UPGRADE_NOT_COMPLETED in capsys.readouterr().out
    assert "nous" not in _load_auth_store().get("providers", {})


def test_upgrade_guest_leaves_a_seeded_guest_untouched(tmp_path, monkeypatch):
    """A guest seeded directly into the store (minting is gone, so tests seed
    instead) is not moved, claimed or cleared by a failed upgrade."""
    from hermes_cli import auth

    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    with auth._auth_store_lock():
        store = auth._load_auth_store()
        auth._store_provider_state(
            store, "nous",
            {"auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": "anon_0001",
             "account_tier": "anonymous"},
            set_active=False)
        auth._save_auth_store(store)
    assert anon_auth.upgrade_guest(_args()) == 1
    state = _load_auth_store()["providers"]["nous"]
    assert state["anon_token"] == "anon_0001" and anon_auth.is_guest_state(state)


def test_login_nous_raises_removed():
    from hermes_cli.auth import AuthError

    with pytest.raises(AuthError) as excinfo:
        from hermes_cli import auth
        auth._login_nous(None, None)
    assert excinfo.value.code == "nous_signin_removed"


def test_hermes_model_nous_flow_prints_removed_and_does_not_log_in(monkeypatch, capsys):
    from hermes_cli import model_setup_flows

    monkeypatch.setattr(model_setup_flows, "_run_login",
                        lambda *a, **kw: pytest.fail("must not attempt a Nous login"))
    model_setup_flows._model_flow_nous({})
    assert "Nous sign-in has been removed in this build" in capsys.readouterr().out


def test_no_identity_is_ever_minted_for_an_upgrade(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    assert anon_auth.ensure_portal_identity(explicit=True) is None
    assert anon_auth.guest_allowed() is False
    assert "nous" not in _load_auth_store().get("providers", {})

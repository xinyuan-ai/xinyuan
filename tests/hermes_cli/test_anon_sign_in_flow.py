"""``anon_auth.run_sign_in`` after the removal (v1.0.0-xinyuan.2).

The plain device-code sign-in is gone: :func:`run_sign_in` yields exactly one
terminal ``Failed`` state (reason ``nous_signin_removed``) and returns. Nothing
is saved, no network is touched, and every surface that renders it — CLI
``hermes auth upgrade``, the desktop poller — reports the failure.
"""

from __future__ import annotations

from types import SimpleNamespace

from hermes_cli import anon_auth
from hermes_cli.anon_sign_in import UPGRADE_NOT_COMPLETED
from hermes_cli.auth import _auth_file_path, _load_auth_store


def _auth_bytes() -> bytes:
    path = _auth_file_path()
    return path.read_bytes() if path.exists() else b""


def test_run_sign_in_yields_one_terminal_failed():
    states = list(anon_auth.run_sign_in())
    assert len(states) == 1
    (state,) = states
    assert state.kind == "failed"
    assert state.reason == "nous_signin_removed"
    assert state.terminal is True
    assert state.ok is False
    assert state.retryable is False
    assert state.copy == UPGRADE_NOT_COMPLETED
    assert state.copy_terminal == UPGRADE_NOT_COMPLETED


def test_run_sign_in_persists_nothing_and_touches_no_network():
    before = _auth_bytes()
    states = list(anon_auth.run_sign_in())
    assert [s.kind for s in states] == ["failed"]
    assert _auth_bytes() == before
    assert "nous" not in _load_auth_store().get("providers", {})


def test_run_sign_in_ignores_cancel_and_replace_flags():
    states = list(anon_auth.run_sign_in(cancelled=lambda: True, replace_account=True))
    assert len(states) == 1 and states[0].reason == "nous_signin_removed"


def test_upgrade_guest_returns_1_and_saves_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    before = _auth_bytes()
    assert anon_auth.upgrade_guest(SimpleNamespace(no_browser=True, timeout=15.0)) == 1
    assert UPGRADE_NOT_COMPLETED in capsys.readouterr().out
    assert _auth_bytes() == before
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
    assert anon_auth.upgrade_guest(SimpleNamespace(no_browser=True, timeout=15.0)) == 1
    state = _load_auth_store()["providers"]["nous"]
    assert state["anon_token"] == "anon_0001" and anon_auth.is_guest_state(state)


def test_holds_signed_in_account_is_false_without_a_state():
    assert anon_auth.holds_signed_in_account(None) is False
    assert anon_auth.holds_signed_in_account({}) is False
    assert anon_auth.holds_signed_in_account({"auth_method": anon_auth.ANON_AUTH_METHOD}) is False

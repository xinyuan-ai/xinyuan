"""Nous free tier: the connectors-only guest token after the removal (v1.0.0-xinyuan.2).

The connectors/inference token split is gone with the sign-in: ``resolve_nous_access_token``
raises ``nous_signin_removed`` for every caller, ``resolve_nous_runtime_credentials`` returns
``{}``, no token is ever minted for either purpose, and the keepalive never refreshes. What
survives is the read-only surface: a model-catalog read still falls back to the curated
manifest without waiting on a challenge, and the portal account shim reports no account.
"""

from __future__ import annotations

import pytest

from hermes_cli import anon_auth
from hermes_cli import auth as auth_mod
from hermes_cli.auth import resolve_nous_runtime_credentials

from tests.hermes_cli.anon_portal import install_portal


@pytest.fixture
def home(monkeypatch, tmp_path):
    return install_portal(monkeypatch, tmp_path)


def _seed_guest_state() -> dict:
    from hermes_cli.auth import _auth_store_lock, _load_auth_store, _save_auth_store
    with _auth_store_lock():
        store = _load_auth_store()
        store.setdefault("providers", {})["nous"] = {
            "auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": "anon_0001",
            "account_tier": "anonymous", "access_token": "held-inference",
            "connectors_token": {"access_token": "held-connectors",
                                 "expires_at": "2999-01-01T00:00:00+00:00"}}
        _save_auth_store(store)
    return store["providers"]["nous"]


class TestTokenCallers:
    def test_resolve_nous_access_token_raises_removed(self, home):
        with pytest.raises(anon_auth.AuthError) as excinfo:
            auth_mod.resolve_nous_access_token()
        assert excinfo.value.code == "nous_signin_removed"

    def test_runtime_credentials_are_empty(self, home):
        assert resolve_nous_runtime_credentials() == {}

    def test_a_seeded_guest_state_still_yields_nothing(self, home):
        _seed_guest_state()
        with pytest.raises(anon_auth.AuthError) as excinfo:
            auth_mod.resolve_nous_access_token()
        assert excinfo.value.code == "nous_signin_removed"
        assert resolve_nous_runtime_credentials() == {}

    def test_no_token_is_read_for_a_fresh_home(self, home):
        from tools.managed_tool_gateway import peek_nous_access_token, read_nous_access_token
        assert read_nous_access_token() is None
        assert peek_nous_access_token() is None


class TestNoInferenceIntent:
    """Paths that are not a free-model call never mint inference in the foreground or on a timer."""

    def test_no_guest_is_minted_for_a_connectors_caller(self, home):
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        with pytest.raises(anon_auth.AuthError):
            resolve_nous_runtime_credentials()
        assert anon_auth.current_nous_state() is None

    def test_the_keepalive_never_mints_for_a_guest(self, home):
        from hermes_cli.nous_auth_keepalive import refresh_nous_auth_keepalive_once
        assert refresh_nous_auth_keepalive_once() is False

    def test_a_model_catalog_read_never_waits_on_a_challenge(self, home):
        from hermes_cli.models import _nous_catalog, get_curated_nous_model_ids
        assert _nous_catalog("nous", False) == (get_curated_nous_model_ids() or None)

    def test_the_portal_account_shim_reports_no_account(self, home):
        from hermes_cli.nous_account import get_nous_portal_account_info
        assert get_nous_portal_account_info() is None

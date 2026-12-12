"""Token refresh and the shared Nous store after the removal (v1.0.0-xinyuan.2).

No token is ever refreshed: ``resolve_nous_access_token`` raises
``nous_signin_removed`` and ``resolve_nous_runtime_credentials`` returns ``{}``,
so a refresh can neither renew a shared-store identity nor record a move of a
guest's apps. What survives is the shared store itself — a guest seeded into
it directly is still readable and clearable — and the keepalive, which returns
False with no state to keep alive.
"""

from __future__ import annotations

import pytest

from hermes_cli import anon_auth, auth
from tests.hermes_cli import test_guest_handoff as _gh

portal = _gh.portal


def _seed_shared_guest(anon_token: str = "anon_0001") -> dict:
    """Seed a guest directly into the shared store (minting is gone, so tests
    seed instead) and return the state."""
    state = {"auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": anon_token,
             "account_tier": "anonymous", "access_token": "x", "refresh_token": "rt_1"}
    auth._write_shared_nous_state(state, renewal=False)
    return state


def _shared_anon_token():
    return (auth._read_shared_nous_state() or {}).get("anon_token")


def test_a_refresh_raises_instead_of_renewing(portal):
    with pytest.raises(auth.AuthError) as excinfo:
        auth.resolve_nous_access_token(refresh_skew_seconds=10**9)
    assert excinfo.value.code == "nous_signin_removed"
    assert auth.resolve_nous_runtime_credentials(force_refresh=True) == {}


def test_a_shared_store_guest_is_never_refreshed_away(portal, monkeypatch, tmp_path):
    anon = _seed_shared_guest()["anon_token"]
    with pytest.raises(auth.AuthError):
        auth.resolve_nous_access_token(refresh_skew_seconds=10**9)
    assert _shared_anon_token() == anon
    assert _gh._records() == {} and portal.claims == []


def test_a_seeded_shared_guest_still_round_trips_through_the_store(portal):
    state = _seed_shared_guest()
    assert _shared_anon_token() == state["anon_token"]
    auth._clear_shared_nous_state("logout")
    assert auth._read_shared_nous_state() is None


def test_a_keepalive_tick_does_not_sign_a_logged_out_profile_back_in(portal, monkeypatch, tmp_path):
    """Two profiles on one account; the first logs out and seeds a guest; the
    second's keepalive must not adopt or refresh anything."""
    from hermes_cli import nous_auth_keepalive
    first = tmp_path / "first-profile"
    second = tmp_path / "second-profile"
    for home in (first, second):
        home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(first))
    auth.logout_command(__import__("types").SimpleNamespace(provider="nous"))
    _seed_shared_guest()

    monkeypatch.setenv("HERMES_HOME", str(second))
    assert nous_auth_keepalive.refresh_nous_auth_keepalive_once(min_access_ttl_seconds=10**9) is False

    monkeypatch.setenv("HERMES_HOME", str(first))
    assert anon_auth.ensure_portal_identity(explicit=True) is None
    assert _gh._records() == {} and portal.claims == []

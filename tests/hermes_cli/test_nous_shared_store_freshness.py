"""Shared Nous store round-trip after the OAuth engine removal
(v1.0.0-xinyuan.2).

The refresh machinery that used to merge the shared store into a profile is
gone (``_merge_shared_nous_oauth_state`` now always returns False, and no
shared credential can be rehydrated), but the shared store itself still
round-trips: already-minted guest identities keep their persisted state on
disk, and the shape defaults are unchanged.
"""

from __future__ import annotations

import pytest

from hermes_cli import auth


@pytest.fixture
def homes(tmp_path, monkeypatch):
    hermes_home, shared = tmp_path / "hermes", tmp_path / "shared"
    hermes_home.mkdir()
    shared.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(hermes_home))
    monkeypatch.setenv("HERMES_SHARED_AUTH_DIR", str(shared))
    return hermes_home, shared


def _state():
    return {
        "access_token": "tok-1",
        "refresh_token": "rt-1",
        "token_type": "Bearer",
        "scope": "inference:invoke",
        "portal_base_url": "https://portal.nousresearch.com",
        "inference_base_url": "https://inference-api.nousresearch.com",
    }


def test_shared_state_round_trips_and_clears(homes):
    assert auth._read_shared_nous_state() is None

    auth._write_shared_nous_state(_state(), renewal=False)
    read = auth._read_shared_nous_state()
    assert read is not None
    assert read["access_token"] == "tok-1"
    assert read["refresh_token"] == "rt-1"

    auth._clear_shared_nous_state("logout")
    assert auth._read_shared_nous_state() is None


def test_shared_shape_defaults():
    shaped = auth._nous_shared_shape({})
    assert shaped["scope"] == "inference:invoke"
    assert shaped["token_type"] == "Bearer"
    assert shaped["client_id"] == ""
    assert shaped["portal_base_url"] == auth._ANON_PORTAL_URL
    assert shaped["inference_base_url"] == ""

    guest = auth._nous_shared_shape({"auth_method": "anonymous"})
    assert guest["inference_base_url"] == auth._ANON_WELCOME_URL


def test_merge_and_import_are_removed():
    # The freshness property this file used to pin (an older shared copy never
    # rolling a profile back) is vacuous now: nothing merges shared state
    # into a profile anymore.
    assert auth._merge_shared_nous_oauth_state(_state()) is False
    assert auth._try_import_shared_nous_state() is None

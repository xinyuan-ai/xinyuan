"""Nous Portal base-URL allowlist after the OAuth engine removal
(v1.0.0-xinyuan.2).

``_portal_base_url_for_state`` moved verbatim from ``hermes_cli.auth_nous``
into ``hermes_cli.auth``: the operator env override still wins outright, a
stored Portal URL is still allowlist-gated, and anything else falls back to
the anonymous-guest portal host. Only the dormant guest exchange still reads
it — no sign-in ever mints a new state through here.
"""

from __future__ import annotations

import pytest

from hermes_cli import auth

PROD_PORTAL = "https://portal.nousresearch.com"
STAGING_PORTAL = "https://portal.staging.example.test"


@pytest.fixture(autouse=True)
def _no_operator_override(monkeypatch):
    monkeypatch.delenv("HERMES_PORTAL_BASE_URL", raising=False)
    monkeypatch.delenv("NOUS_PORTAL_BASE_URL", raising=False)
    monkeypatch.delenv("NOUS_INFERENCE_BASE_URL", raising=False)


def test_stored_prod_portal_survives():
    assert auth._portal_base_url_for_state({"portal_base_url": PROD_PORTAL}) == PROD_PORTAL


def test_stored_unknown_portal_falls_back_to_default():
    assert (
        auth._portal_base_url_for_state({"portal_base_url": STAGING_PORTAL})
        == auth._ANON_PORTAL_URL
    )
    assert auth._portal_base_url_for_state({}) == auth._ANON_PORTAL_URL


def test_operator_override_wins_even_off_allowlist(monkeypatch):
    monkeypatch.setenv("HERMES_PORTAL_BASE_URL", STAGING_PORTAL)
    assert auth._portal_base_url_for_state({"portal_base_url": PROD_PORTAL}) == STAGING_PORTAL


def test_env_override_helpers_survive():
    # No override set: both helpers report None (fail-closed, no ambient value).
    assert auth._portal_env_override() is None
    assert auth._nous_inference_env_override() is None

"""Nous credential-pool refresh removal (v1.0.0-xinyuan.2).

The Sep 2 2026 stampede incident was about ~120 processes force-refreshing
one shared Nous OAuth pool entry. That entry cannot exist anymore: Nous
sign-in is removed, ``resolve_nous_runtime_credentials()`` always returns
``{}``, the refresh entry point (``_refresh_access_token``) is gone, and an
empty home has no Nous pool credentials to refresh — so there is nothing
left to stampede.
"""

from __future__ import annotations

from agent.credential_pool import load_pool
from hermes_cli import auth


def test_no_nous_credentials_resolve():
    assert auth.resolve_nous_runtime_credentials() == {}


def test_refresh_entry_point_is_gone():
    assert not hasattr(auth, "_refresh_access_token")


def test_empty_home_has_no_nous_pool_to_refresh():
    pool = load_pool("nous")
    assert not pool or not pool.has_credentials()

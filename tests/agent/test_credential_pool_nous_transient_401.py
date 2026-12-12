"""Nous transient-401 recovery removal (v1.0.0-xinyuan.2).

The Nov 1 2026 incident was about Nous answering 401 for still-valid agent
keys and the pool retrying the refresh. The pool path is gone with the
engine: ``resolve_nous_runtime_credentials()`` always returns ``{}``, the
refresh entry point (``_refresh_access_token``) no longer exists, and an
empty home has no Nous pool entry — so there is no credential whose 401
could be recovered.
"""

from __future__ import annotations

from agent.credential_pool import load_pool
from hermes_cli import auth


def test_no_nous_credentials_resolve():
    assert auth.resolve_nous_runtime_credentials() == {}


def test_refresh_entry_point_is_gone():
    assert not hasattr(auth, "_refresh_access_token")


def test_empty_home_has_no_nous_pool_entry():
    pool = load_pool("nous")
    assert not pool or not pool.has_credentials()

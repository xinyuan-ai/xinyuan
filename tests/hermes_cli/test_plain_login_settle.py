"""Plain Nous login settle removal (v1.0.0-xinyuan.2).

A plain device-code login used to settle the config onto the paid account
once the auth-store locks were released. There is no Nous login anymore, so
there is no settle step: the login entry point raises, the shared-import
offer and the post-login model picker are gone, and no Nous credentials
resolve at all.
"""

from __future__ import annotations

import pytest

from hermes_cli import auth
from hermes_cli.auth import AuthError


def test_login_raises_removed():
    with pytest.raises(AuthError) as excinfo:
        auth._login_nous(None, None)
    assert excinfo.value.code == "nous_signin_removed"


def test_settle_helpers_are_gone():
    assert not hasattr(auth, "_offer_shared_nous_import")
    assert not hasattr(auth, "_pick_nous_model_after_login")
    assert not hasattr(auth, "_nous_effective_routing")


def test_no_credentials_resolve_so_nothing_settles():
    assert auth.resolve_nous_runtime_credentials() == {}
    assert auth.get_nous_auth_status()["logged_in"] is False

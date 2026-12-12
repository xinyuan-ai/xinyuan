"""Billing-scope step-up removal (v1.0.0-xinyuan.2).

The Phase 2b ``billing:manage`` scope step-up (``step_up_nous_billing_scope``)
existed to widen a signed-in Nous account so the desktop could open the
Nous billing page. The billing page, the Nous sign-in and the scope constant
are all gone, so there is nothing to step up anymore.
"""

from __future__ import annotations

import pytest

from hermes_cli import auth
from hermes_cli.auth import AuthError


def test_step_up_helper_is_gone():
    assert not hasattr(auth, "step_up_nous_billing_scope")


def test_billing_scope_constant_is_gone():
    import hermes_cli.auth_constants as ac

    assert not hasattr(ac, "NOUS_BILLING_MANAGE_SCOPE")
    assert not hasattr(ac, "NOUS_CLOUD_AGENTS_MANAGE_SCOPE")


def test_device_code_login_cannot_step_up_either():
    with pytest.raises(AuthError) as excinfo:
        auth._nous_device_code_login()
    assert excinfo.value.code == "nous_signin_removed"


def test_login_raises_removed():
    with pytest.raises(AuthError) as excinfo:
        auth._login_nous(None, None)
    assert excinfo.value.code == "nous_signin_removed"
    assert auth.get_nous_auth_status()["logged_in"] is False

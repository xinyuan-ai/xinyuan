"""Nous session validity after the OAuth engine removal (v1.0.0-xinyuan.2).

No Nous session can exist anymore: sign-in is removed, so the session
validity is always the neutral ``"unknown"`` value and the status snapshot
is always logged out, whatever a stored state used to say.
"""

from __future__ import annotations

from hermes_cli import auth


def test_session_validity_is_unknown_without_state():
    assert auth.get_nous_session_validity() == "unknown"


def test_session_validity_is_unknown_with_a_stored_state():
    state = {
        "access_token": "tok",
        "refresh_token": "rt",
        "scope": "inference:invoke",
        "portal_base_url": "https://portal.nousresearch.com",
        "inference_base_url": "https://inference-api.nousresearch.com",
    }
    assert auth.get_nous_session_validity() == "unknown"
    assert auth.nous_grant_expiring(state) is False


def test_auth_status_is_logged_out_with_removed_error():
    for status in (auth.get_nous_auth_status_local(), auth.get_nous_auth_status()):
        assert status["logged_in"] is False
        assert status["provider"] == "nous"
        assert status["error_code"] == "nous_signin_removed"

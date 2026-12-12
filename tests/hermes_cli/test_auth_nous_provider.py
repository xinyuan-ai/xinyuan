"""Nous OAuth engine removal (v1.0.0-xinyuan.2).

``hermes_cli.auth_nous`` is deleted: Nous sign-in no longer exists, only the
Xinyuan relay provider remains. The Nous-specific helpers that other code
still needs (shared-store persistence for already-minted guest identities,
pure URL validation) moved verbatim into ``hermes_cli.auth``; everything
that could mint, refresh or resolve a Nous credential is now a stub that
reports the removal. This module asserts the removal surface.
"""

from __future__ import annotations

import pytest

from hermes_cli import auth
from hermes_cli.auth import AuthError

REMOVED_CONSTANTS = (
    "DEFAULT_NOUS_PORTAL_URL",
    "DEFAULT_NOUS_INFERENCE_URL",
    "DEFAULT_NOUS_WELCOME_URL",
    "DEFAULT_NOUS_CLIENT_ID",
    "DEFAULT_NOUS_SCOPE",
    "NOUS_BILLING_MANAGE_SCOPE",
    "NOUS_CLOUD_AGENTS_MANAGE_SCOPE",
    "NOUS_DEVICE_CODE_SOURCE",
    "NOUS_AUTH_PATH_INVOKE_JWT",
)

REMOVED_HELPERS = (
    "_nous_effective_routing",
    "_healed_nous_inference_url",
    "_refresh_access_token",
    "_select_nous_invoke_jwt",
    "_assert_nous_inference_jwt_usable",
    "_pick_nous_model_after_login",
    "_offer_shared_nous_import",
    "step_up_nous_billing_scope",
    "_portal_entitlement_message",
    "_compute_nous_auth_status",
    "nous_install_scope",
    "_is_terminal_nous_refresh_error",
)


def test_auth_nous_module_is_gone():
    with pytest.raises(ModuleNotFoundError):
        import hermes_cli.auth_nous  # noqa: F401


def test_nous_portal_adapter_is_gone():
    with pytest.raises(ModuleNotFoundError):
        import hermes_cli.proxy.adapters.nous_portal  # noqa: F401


def test_nous_constants_are_gone_from_auth_constants():
    import hermes_cli.auth_constants as ac

    for name in REMOVED_CONSTANTS:
        assert not hasattr(ac, name), name
    # The shared constants the file also owns survive the removal.
    assert ac.AUTH_STORE_VERSION is not None
    assert hasattr(ac, "AuthError")


def test_oauth_provider_flows_has_no_nous():
    assert "nous" not in auth.OAUTH_PROVIDER_FLOWS
    assert auth.OAUTH_PROVIDER_FLOWS, "other OAuth providers are untouched"


def test_removed_engine_helpers_are_gone_from_auth():
    for name in REMOVED_HELPERS:
        assert not hasattr(auth, name), name


def test_runtime_credentials_resolve_to_empty():
    assert auth.resolve_nous_runtime_credentials() == {}
    assert auth.resolve_nous_runtime_credentials(timeout_seconds=1) == {}


def test_auth_status_is_always_logged_out():
    for status in (auth.get_nous_auth_status_local(), auth.get_nous_auth_status()):
        assert status["logged_in"] is False
        assert status["provider"] == "nous"
        assert status["error_code"] == "nous_signin_removed"
    auth.invalidate_nous_auth_status_cache()  # no-op, must not raise


def test_session_validity_is_unknown():
    assert auth.get_nous_session_validity() == "unknown"


def test_model_catalog_is_empty():
    assert auth.fetch_nous_models() == []


def test_grant_is_never_expiring():
    assert auth.nous_grant_expiring({}) is False
    assert auth.nous_grant_expiring({"refresh_expires_at": "2000-01-01T00:00:00+00:00"}) is False


@pytest.mark.parametrize("call", [
    lambda: auth.persist_nous_credentials({"access_token": "x"}),
    lambda: auth._login_nous(None, None),
    lambda: auth._nous_device_code_login(),
    lambda: auth.resolve_nous_access_token(),
])
def test_credential_writing_paths_raise_removed(call):
    with pytest.raises(AuthError) as excinfo:
        call()
    assert excinfo.value.code == "nous_signin_removed"
    assert excinfo.value.provider == "nous"


def test_refresh_returns_state_unchanged():
    state = {"access_token": "tok", "refresh_token": "rt"}
    assert auth.refresh_nous_oauth_from_state(state) is state


def test_shared_state_merge_and_import_are_noops():
    assert auth._merge_shared_nous_oauth_state({"access_token": "tok"}) is False
    assert auth._try_import_shared_nous_state() is None
    auth._sync_nous_pool_from_auth_store()  # no-op, must not raise
    auth._migrate_stale_portal_url({})  # no-op, must not raise


def test_registry_has_xinyuan_and_no_nous():
    assert "nous" not in auth.PROVIDER_REGISTRY
    xinyuan = auth.PROVIDER_REGISTRY["xinyuan"]
    assert xinyuan.inference_base_url == "https://yuangeluyou.com/v1"
    assert xinyuan.api_key_env_vars == ("XINYUAN_API_KEY",)

"""Nous free tier core after the removal (v1.0.0-xinyuan.2).

The free tier is gone: ``guest_allowed()`` is always False, so
``ensure_portal_identity`` never mints (it returns None without touching the
network), no trial can be claimed, ``free_inference_active()`` is always
False, and no Nous credential ever resolves. The pure seams that never
needed an identity — the welcome-host routing pin, the model pin, the
credential-swap guard, the shared-store shape, the bootstrap record — are
unchanged and still asserted here.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from hermes_cli import anon_auth
from hermes_cli.auth import _load_auth_store, resolve_provider
from tests.hermes_cli.anon_portal import PORTAL, WELCOME, install_portal


@pytest.fixture
def portal(monkeypatch, tmp_path):
    return install_portal(monkeypatch, tmp_path)


def _write_config(monkeypatch, **nous):
    home = Path(os.environ["HERMES_HOME"])
    (home / "config.yaml").write_text("nous:\n" + "".join(f"  {k}: {str(v).lower()}\n" for k, v in nous.items()))
    from hermes_cli import config as cfg_mod
    for attr in ("_config_cache", "_cached_config"):
        if hasattr(cfg_mod, attr):
            monkeypatch.setattr(cfg_mod, attr, None, raising=False)


def _shared_store(tmp_path) -> dict:
    p = tmp_path / "shared-store" / "nous_auth.json"
    return json.loads(p.read_text()) if p.exists() else {}


class TestIdentityLifecycle:
    def test_ensure_never_mints_and_touches_no_network(self, portal):
        """``ensure_portal_identity(explicit=True)`` is now a pure no-op: the
        free tier is removed, so no guest is ever minted and the portal is
        never called."""
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert anon_auth.guest_allowed() is False
        assert anon_auth.free_inference_active() is False
        assert anon_auth.has_guest() is False
        assert portal.calls == []
        assert portal.minted == 0
        assert "nous" not in _load_auth_store().get("providers", {})

    def test_second_profile_adopts_nothing_either(self, portal, tmp_path, monkeypatch):
        other_home = tmp_path / "profiles" / "two"
        other_home.mkdir(parents=True)
        monkeypatch.setenv("HERMES_HOME", str(other_home))
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert portal.calls == []

    def test_gate_closed_persists_nothing(self, portal):
        """The gate can no longer refuse a mint, because there is no mint:
        the call returns None either way and persists nothing."""
        portal.gate_closed = True
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert "nous" not in _load_auth_store().get("providers", {})
        assert [p for _, p in portal.calls].count("/api/anonymous/create") == 0

    def test_opt_out_bool_disables_everything(self, portal, monkeypatch):
        _write_config(monkeypatch, guest=False)
        # A developer machine's ~/.aws would answer the Bedrock rung and hide the AuthError.
        monkeypatch.setattr("agent.bedrock_adapter.has_aws_credentials", lambda *_a, **_kw: False)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert portal.calls == []
        with pytest.raises(anon_auth.AuthError):
            resolve_provider("auto")

    def test_no_trial_means_no_free_inference_on_any_surface(self, portal, monkeypatch):
        from hermes_cli import welcome_trial

        assert welcome_trial.claim_desktop_free_tier() is None
        assert anon_auth.free_inference_active() is False
        with pytest.raises(anon_auth.AuthError):
            resolve_provider("auto")


class TestExplicitProvision:
    """``ensure_portal_identity(explicit=True)`` used to be the creator under
    both the welcome-trial claim and the connectors path. Nothing creates an
    identity anymore."""

    def test_provision_mints_nothing_and_resolves_nothing(self, portal, monkeypatch, tmp_path):
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert portal.minted == 0
        with pytest.raises(anon_auth.AuthError):
            resolve_provider("auto")
        sibling = tmp_path / "sibling-profile"
        sibling.mkdir()
        monkeypatch.setenv("HERMES_HOME", str(sibling))
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert portal.minted == 0

    def test_guest_off_beats_an_explicit_provision(self, portal, monkeypatch):
        _write_config(monkeypatch, guest=False)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert portal.minted == 0

    @pytest.mark.parametrize("raw, body", [
        ("true", {"preview_full_connectors": True}),
        ("1", {"preview_full_connectors": True}),
        ("false", {"preview_full_connectors": False}),
        ("0", {"preview_full_connectors": False}),
        (None, {}),
        ("yes", {}),
    ])
    def test_preview_full_connectors_reaches_no_create_call(self, portal, monkeypatch, raw, body):
        """The cohort flag used to ride the one call that created the account.
        No account is created anymore, so the service is never called at all."""
        if raw is None:
            monkeypatch.delenv(anon_auth.PREVIEW_FULL_CONNECTORS_ENV, raising=False)
        else:
            monkeypatch.setenv(anon_auth.PREVIEW_FULL_CONNECTORS_ENV, raw)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert portal.create_requests == []


class TestResolverIsUnchanged:
    def test_no_guest_means_no_nous_fallback_and_explicit_key_wins(self, portal, monkeypatch):
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        with pytest.raises(anon_auth.AuthError):
            resolve_provider("auto")
        monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
        assert resolve_provider("auto") == "openrouter"

    def test_runtime_has_no_nous_route_without_a_key(self, portal, monkeypatch):
        assert anon_auth.free_inference_active() is False
        with pytest.raises(anon_auth.AuthError):
            resolve_provider("auto")


class TestRouteFallback:
    """A guest never falls back to the paid host: the gateway cross-refuses an anonymous JWT there.
    With no guest at all, the shape defaults are what keep a stored guest on the welcome host."""

    def test_guest_shape_still_defaults_to_the_welcome_host(self, portal):
        from hermes_cli.auth import _nous_shared_shape
        shape = _nous_shared_shape({"auth_method": "anonymous", "anon_token": "anon_x"})
        assert shape["inference_base_url"].rstrip("/") == WELCOME

    def test_account_shape_without_a_stored_url_defaults_to_empty(self, portal):
        """No stored URL and no guest: nothing implies the paid host anymore
        (the routing that healed a stored URL to production is gone with the
        OAuth engine)."""
        from hermes_cli.auth import _nous_shared_shape
        shape = _nous_shared_shape({"refresh_token": "r"})
        assert shape["inference_base_url"] == ""

    def test_shared_store_shape_keeps_a_guest_on_the_welcome_host(self, portal):
        from hermes_cli.auth import _nous_shared_shape
        shape = _nous_shared_shape({"auth_method": "anonymous", "anon_token": "anon_x"})
        assert shape["inference_base_url"].rstrip("/") == WELCOME


class TestTokenAcquisitionSeam:
    def test_no_credentials_resolve_so_nothing_is_exchanged(self, portal, monkeypatch):
        from hermes_cli.auth import resolve_nous_runtime_credentials

        assert resolve_nous_runtime_credentials() == {}
        assert resolve_nous_runtime_credentials(force_refresh=True) == {}
        assert portal.calls == []

    def test_access_token_resolution_raises_removed(self, portal, monkeypatch):
        from hermes_cli.auth import AuthError, resolve_nous_access_token

        with pytest.raises(AuthError) as excinfo:
            resolve_nous_access_token()
        assert excinfo.value.code == "nous_signin_removed"


class TestModelPin:
    """The pin is a property of the selected ROUTE (welcome host), never of profile state: a paid
    pool credential routed to the portal host keeps its model even beside a guest singleton."""

    def test_pin_keys_on_the_welcome_host_not_on_guest_state(self, portal):
        anon_auth.ensure_portal_identity(explicit=True)  # now a no-op; the pin is route-keyed
        assert anon_auth.route_is_welcome_host(WELCOME)
        assert not anon_auth.route_is_welcome_host("https://inference-api.nousresearch.com/v1")
        assert not anon_auth.route_is_welcome_host("")

    def test_agent_init_pins_only_on_welcome_route(self, portal):
        anon_auth.ensure_portal_identity(explicit=True)
        from run_agent import AIAgent
        welcome = AIAgent(provider="nous", base_url=WELCOME, api_key="k", model="openai/gpt-5",
                          quiet_mode=True, skip_context_files=True, skip_memory=True)
        paid = AIAgent(provider="nous", base_url="https://inference-api.nousresearch.com/v1", api_key="k",
                       model="nous/paid-model", quiet_mode=True, skip_memory=True)
        assert welcome.model == anon_auth.GUEST_MODEL
        assert paid.model == "nous/paid-model"


class TestLogout:
    def test_logout_with_no_identity_is_a_noop(self, portal):
        from types import SimpleNamespace
        from hermes_cli.auth import logout_command

        assert anon_auth.ensure_portal_identity(explicit=True) is None
        logout_command(SimpleNamespace(provider=None))  # "No provider is currently logged in."
        assert "nous" not in _load_auth_store().get("providers", {})

    def test_logout_of_nous_is_unknown_provider(self, portal):
        from types import SimpleNamespace
        from hermes_cli.auth import logout_command

        with pytest.raises(SystemExit):
            logout_command(SimpleNamespace(provider="nous"))

    def test_persisting_an_account_is_removed(self, portal, tmp_path):
        from hermes_cli.auth import AuthError, persist_nous_credentials

        with pytest.raises(AuthError) as excinfo:
            persist_nous_credentials({"access_token": "tok", "refresh_token": "rt-1"})
        assert excinfo.value.code == "nous_signin_removed"
        assert _shared_store(tmp_path) == {}


class TestModelSwitchCopy:
    def test_switching_away_from_welcome_names_the_account_path_not_another_provider(self, portal, monkeypatch):
        anon_auth.ensure_portal_identity(explicit=True)
        from hermes_cli import model_switch
        monkeypatch.setattr(model_switch, "list_provider_models", lambda *a, **k: [], raising=False)
        result = model_switch.switch_model("gpt-5", "nous", anon_auth.GUEST_MODEL, WELCOME)
        assert not result.success


class TestRotationNeverRewritesTheConversationModel:
    """A credential rotation adopts an entry only if its route can serve the conversation's model.
    The model is never changed by a swap; an ineligible entry is refused (swap returns False)."""

    def _agent(self, api_mode="chat_completions", model="nous/paid-model"):
        from types import SimpleNamespace
        return SimpleNamespace(provider="nous", api_mode=api_mode, base_url="https://inference-api.nousresearch.com/v1",
                               api_key="k", model=model, _client_kwargs={}, _credential_pool_entry_id="p",
                               _reapply_route_client_config=lambda **kw: None, _replace_primary_openai_client=lambda **kw: None,
                               _anthropic_client=SimpleNamespace(close=lambda: None),
                               _build_direct_anthropic_client=lambda key, url: object(), _anthropic_oauth_flag=lambda key: False)

    def test_paid_conversation_refuses_a_welcome_route_on_every_wire_mode(self, portal):
        from types import SimpleNamespace
        from agent.client_lifecycle import ClientLifecycleMixin
        for mode, model in (("chat_completions", "nous/paid-model"), ("anthropic_messages", "anthropic/claude-sonnet")):
            agent = self._agent(mode, model)
            ok = ClientLifecycleMixin._swap_credential(agent, SimpleNamespace(id="g", runtime_api_key="jwt", runtime_base_url=WELCOME))
            assert ok is False
            assert agent.model == model and agent.api_key == "k" and agent._credential_pool_entry_id == "p"

    def test_welcome_conversation_may_move_to_the_portal_host(self, portal):
        from types import SimpleNamespace
        from agent.client_lifecycle import ClientLifecycleMixin
        agent = self._agent(model=anon_auth.GUEST_MODEL); agent.base_url = WELCOME
        ok = ClientLifecycleMixin._swap_credential(agent, SimpleNamespace(id="p2", runtime_api_key="key", runtime_base_url="https://inference-api.nousresearch.com/v1"))
        assert ok is True and agent.model == anon_auth.GUEST_MODEL


class TestBootstrapNeverCreates:
    """``free_tier_bootstrap.run_bootstrap`` only records who carries inference: it never mints.
    The welcome-trial claim and the connectors path are the creators; every other site is a read."""

    def _fresh(self):
        from hermes_cli import free_tier_bootstrap as fb
        fb.reset_for_tests()
        return fb

    def test_bootstrap_on_a_fresh_machine_mints_nothing(self, portal, monkeypatch):
        monkeypatch.setattr("agent.bedrock_adapter.has_aws_credentials", lambda *_a, **_kw: False)
        from tests.hermes_cli.anon_portal import as_local_desktop_backend
        as_local_desktop_backend(monkeypatch)              # the trial is claimable here; boot still never claims it
        record = self._fresh().run_bootstrap(announce=False)
        assert record.has_identity is False and record.free_tier_account is False
        assert portal.calls == [], "boot never reaches the portal"

    def test_bootstrap_never_records_a_trial(self, portal, monkeypatch):
        from hermes_cli import welcome_trial

        assert welcome_trial.claim_desktop_free_tier() is None
        fb = self._fresh()
        record = fb.run_bootstrap(announce=False)
        assert record.free_tier_account is False and record.has_identity is False
        assert record.inference_provider != "nous"
        again = fb.run_bootstrap(announce=False)
        assert again is record and portal.minted == 0

    def test_own_key_keeps_inference_without_any_nous_identity(self, portal, monkeypatch):
        anon_auth.ensure_portal_identity(explicit=True)
        monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-own-key")
        record = self._fresh().run_bootstrap(announce=False)
        assert record.other_providers is True and record.has_identity is False
        assert record.free_tier_account is False, "no guest exists to carry inference"
        assert record.inference_provider == "openrouter"
        assert _load_auth_store().get("active_provider") != "nous"
        assert portal.minted == 0

    def test_reads_never_mint(self, portal, monkeypatch):
        """status, provider resolution and the connector bearer are reads: with no identity they
        answer 'nothing' and touch no network."""
        monkeypatch.setattr("agent.bedrock_adapter.has_aws_credentials", lambda *_a, **_kw: False)
        from tools.managed_tool_gateway import read_nous_access_token
        assert read_nous_access_token() is None
        with pytest.raises(anon_auth.AuthError):
            resolve_provider("auto")
        from hermes_cli.main import _has_any_provider_configured
        _has_any_provider_configured()
        assert not anon_auth.has_guest()
        assert portal.calls == [], "no read path may reach the portal"
        with pytest.raises(ValueError):
            anon_auth.ensure_portal_identity(explicit=False)


class TestIdentityOfRecordIsTheSharedStore:
    def test_shared_account_is_never_adopted_anymore(self, portal, tmp_path):
        """A sibling profile's sign-in used to be adopted from the shared
        store; adoption is gone with the engine, so the shared state just
        sits there and this profile still has no identity."""
        from hermes_cli.auth import _write_shared_nous_state

        _write_shared_nous_state({"access_token": "tok", "refresh_token": "rt-sibling",
                                  "expires_at": "2030-01-01T00:00:00+00:00",
                                  "auth_method": "oauth_device_code"}, renewal=False)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert "nous" not in _load_auth_store().get("providers", {})
        assert _shared_store(tmp_path)["refresh_token"] == "rt-sibling"

    def test_shared_guest_never_replaces_anything(self, portal, tmp_path):
        from hermes_cli.auth import _write_shared_nous_state

        _write_shared_nous_state({"auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": "anon_sibling",
                                  "account_tier": "anonymous"}, renewal=False)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert "nous" not in _load_auth_store().get("providers", {})
        assert _shared_store(tmp_path)["anon_token"] == "anon_sibling"

    def test_relogin_flag_survives_without_any_identity(self, portal, tmp_path):
        from hermes_cli.auth import _auth_store_lock, _save_auth_store
        from hermes_cli.auth import _write_shared_nous_state
        _write_shared_nous_state({"auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": "anon_sibling",
                                  "account_tier": "anonymous"}, renewal=False)
        with _auth_store_lock():
            store = _load_auth_store()
            store.setdefault("providers", {})["nous"] = {
                "auth_method": "oauth_device_code", "portal_base_url": PORTAL,
                "last_auth_error": {"relogin_required": True, "code": "nous_refresh_failed", "provider": "nous"}}
            _save_auth_store(store)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert _load_auth_store()["providers"]["nous"]["last_auth_error"]["relogin_required"] is True

    def test_clearing_a_dead_guest_leaves_a_sibling_identity_alone(self, portal, tmp_path):
        from hermes_cli.auth import _write_shared_nous_state
        _write_shared_nous_state({"access_token": "tok", "refresh_token": "rt-sibling",
                                  "expires_at": "2030-01-01T00:00:00+00:00", "auth_method": "oauth_device_code"},
                                 renewal=False)
        anon_auth.clear_dead_guest("test")
        assert "nous" not in _load_auth_store().get("providers", {})
        assert _shared_store(tmp_path)["refresh_token"] == "rt-sibling"

    def test_lock_order_is_profile_then_shared(self, portal, monkeypatch):
        order = []
        from hermes_cli import auth as auth_mod
        real_profile, real_shared = auth_mod._auth_store_lock, auth_mod._nous_shared_store_lock
        from contextlib import contextmanager

        @contextmanager
        def profile(*a, **k):
            order.append("profile")
            with real_profile(*a, **k):
                yield

        @contextmanager
        def shared(*a, **k):
            order.append("shared")
            with real_shared(*a, **k):
                yield
        monkeypatch.setattr(auth_mod, "_auth_store_lock", profile)
        monkeypatch.setattr(auth_mod, "_nous_shared_store_lock", shared)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert order == [], "no mint means no locks are taken at all"


class TestConnectorTokenPath:
    def test_no_guest_means_no_connector_token(self, portal, monkeypatch):
        anon_auth.ensure_portal_identity(explicit=True)
        from tools import managed_tool_gateway as mtg
        assert mtg.read_nous_access_token() is None
        assert mtg.peek_nous_access_token() is None

    def test_opt_out_hides_the_free_tier_from_connectors(self, portal, monkeypatch):
        _write_config(monkeypatch, guest=False)
        from tools import managed_tool_gateway as mtg
        assert mtg.peek_nous_access_token() is None
        assert mtg.read_nous_access_token() is None

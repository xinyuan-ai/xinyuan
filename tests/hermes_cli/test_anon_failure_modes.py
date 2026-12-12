"""Nous free tier failure modes after the removal (v1.0.0-xinyuan.2).

There is no mint anymore, so the service cannot refuse one: ``ensure_portal_identity``
returns None without touching the network, no mint failure is ever recorded, and
no cooldown memo is ever written. The boot record carries no failure block. What
survives is the sign-in failure surface (``_failed_from_exception`` keeps a
service verdict's code, wait and copy) and the route predicate.
"""

from __future__ import annotations

import httpx
import pytest

from hermes_cli import anon_auth, anon_sign_in, free_tier_bootstrap
from hermes_cli.auth import _load_auth_store

from tests.hermes_cli.anon_portal import PORTAL, WELCOME, as_local_desktop_backend, install_portal


@pytest.fixture
def nas(monkeypatch, tmp_path):
    return install_portal(monkeypatch, tmp_path)


# --- No mint: nothing to refuse -------------------------------------------------------------------


class TestNoMintAtAll:
    def test_ensure_returns_none_without_touching_the_network(self, nas):
        nas.raise_transport = httpx.ConnectTimeout("no route")
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert nas.creates() == 0

    def test_no_mint_failure_is_ever_recorded(self, nas):
        nas.create_response = httpx.Response(429, json={"error": "temporarily_unavailable"},
                                             headers={"Retry-After": "42"})
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert anon_auth.last_mint_failure() is None
        assert anon_auth._mint_failure_for_profile() is None

    def test_no_cooldown_memo_is_written(self, nas, monkeypatch):
        nas.raise_transport = httpx.ConnectTimeout("no route")
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert anon_auth.ensure_portal_identity(explicit=True, force=True) is None
        assert anon_auth._mint_failure_for_profile() is None
        assert nas.creates() == 0


# --- The boot record ----------------------------------------------------------------------------


class TestBootstrapRecord:
    def test_the_record_carries_no_failure_block(self, nas, monkeypatch):
        from hermes_cli import welcome_trial
        as_local_desktop_backend(monkeypatch)
        assert welcome_trial.claim_desktop_free_tier() is None
        record = free_tier_bootstrap.run_bootstrap(announce=False)
        assert record.has_identity is False and record.free_tier_account is False
        assert record.failure_fields() == {}
        assert nas.creates() == 0, "the boot record never retries the mint"

    def test_a_refresh_re_inventories_so_a_provider_connected_meanwhile_keeps_inference(self, nas, monkeypatch):
        from hermes_cli import welcome_trial
        as_local_desktop_backend(monkeypatch)
        assert welcome_trial.claim_desktop_free_tier() is None
        free_tier_bootstrap.run_bootstrap(announce=False)
        # The user connected their own provider during the cooldown.
        monkeypatch.setattr(free_tier_bootstrap, "_inventory_other_providers", lambda: True)
        record = free_tier_bootstrap.refresh_record(announce=False)
        assert record.other_providers is True and record.provider_configured is True
        assert _load_auth_store().get("active_provider") != "nous"

    def test_the_desktop_retry_still_claims_nothing(self, nas, monkeypatch):
        from hermes_cli import welcome_trial
        as_local_desktop_backend(monkeypatch)
        assert welcome_trial.claim_desktop_free_tier() is None
        free_tier_bootstrap.run_bootstrap(announce=False)
        assert welcome_trial.claim_desktop_free_tier(force=True) is None   # the user's retry
        record = free_tier_bootstrap.refresh_record(announce=False)
        assert record.free_tier_account is False and record.failure_fields() == {}
        assert free_tier_bootstrap.current_record() is record


# --- Signing in while the service misbehaves ------------------------------------------------------


class TestSignInFailures:
    @pytest.mark.parametrize("code,retry_after,retryable,needle", [
        (anon_auth.ANON_RATE_LIMITED, 45, True, "busy"),
        (anon_auth.ANON_GATE_PAUSED, 0, True, "busy"),
        (anon_auth.ANON_UNREACHABLE, 0, True, "internet connection"),
        (anon_auth.ANON_GATE_CLOSED, 0, False, "Nous account"),
        (anon_auth.ANON_POW_REQUIRED, 0, False, "proof of work"),
    ])
    def test_a_service_verdict_keeps_its_code_wait_and_copy(self, code, retry_after, retryable, needle):
        state = anon_sign_in._failed_from_exception(
            anon_auth._anon_err("x", code, retry_after=retry_after or None))
        assert state.kind == "failed" and state.reason == code
        assert state.retryable is retryable
        assert state.retry_after == retry_after
        assert needle in state.copy
        assert "Hermes " not in state.copy and "http" not in state.copy

    def test_the_wire_failing_reads_as_unreachable(self):
        state = anon_sign_in._failed_from_exception(httpx.ReadTimeout("slow"))
        assert state.reason == anon_auth.ANON_UNREACHABLE and state.retryable is True

    def test_an_unnamed_local_failure_keeps_the_generic_copy_and_its_terminal_detail(self):
        state = anon_sign_in._failed_from_exception(RuntimeError("bad CA bundle"))
        assert state.reason == "" and state.copy == anon_sign_in.UPGRADE_NOT_COMPLETED
        assert "bad CA bundle" in state.copy_terminal


# --- The dev-only host override ------------------------------------------------------------------


def test_extra_welcome_hosts_make_a_local_stand_in_the_welcome_host(monkeypatch):
    """``HERMES_EXTRA_WELCOME_HOSTS`` (env-only) extends the ROUTE predicate so a rehearsal against a
    local stand-in gets the free tier's rules — including the route-keyed dark-tier 403."""
    monkeypatch.delenv("HERMES_EXTRA_WELCOME_HOSTS", raising=False)
    assert anon_auth.route_is_welcome_host("http://127.0.0.1:8765/v1") is False
    monkeypatch.setenv("HERMES_EXTRA_WELCOME_HOSTS", "127.0.0.1, localhost")
    assert anon_auth.route_is_welcome_host("http://127.0.0.1:8765/v1") is True
    assert anon_auth.route_is_welcome_host("http://localhost:9/v1") is True
    assert anon_auth.welcome_route_refusal(403, "You tried to access something", "http://127.0.0.1:8765/v1") == "tier_disabled"
    assert anon_auth.route_is_welcome_host("https://inference-api.nousresearch.com/v1") is False


# --- The spoken wait -----------------------------------------------------------------------------


def test_retry_after_is_the_whole_wait_not_the_wait_plus_float_dust(monkeypatch):
    """``(now + 60) - now`` is 60.000000000000455 for this ``now``; the payload must still say 60."""
    now = 4080.78551427515
    monkeypatch.setattr(anon_auth.time, "monotonic", lambda: now)
    failure = anon_auth.MintFailure(code=anon_auth.ANON_SERVER_ERROR, message="x", retryable=True,
                                    retry_after=60.0, not_before=now + 60.0)
    assert failure.as_payload()["retry_after"] == 60

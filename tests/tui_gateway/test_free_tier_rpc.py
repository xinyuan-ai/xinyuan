"""The free-tier RPC surface is removed (v1.0.0-xinyuan.2).

``tui_gateway/methods_free_tier.py`` is deleted, its five method
declarations are removed from ``tui_gateway/contracts/config_free_tier_control.py``
and the ``free_tier.challenge`` event from ``tui_gateway/contracts/events.py``.
The desktop can no longer poll, provision, ack, nudge or answer a challenge
for the free tier: there is no free tier anymore. The offer/boot-record
machinery underneath (``hermes_cli/free_tier_offer.py``,
``free_tier_bootstrap.py``) is deliberately left in place — it still arms
connector offers — so this module asserts only the RPC surface.
"""

from __future__ import annotations

import pytest

import tui_gateway.server as srv
from tui_gateway.contracts import registry

REMOVED_METHODS = (
    "free_tier.status",
    "free_tier.provision",
    "free_tier.ack_notice",
    "free_tier.claim_nudge",
    "free_tier.challenge_result",
)

REMOVED_CONTRACT_TYPES = (
    "FreeTierChallengePayload",
    "FreeTierStatusResult",
    "FreeTierChallengeResultParams",
    "FreeTierChallengeResult",
    "FreeTierProvisionResult",
    "FreeTierAckNoticeResult",
    "FreeTierClaimNudgeParams",
    "FreeTierClaimNudgeResult",
)


def test_free_tier_handlers_are_unregistered():
    for method in REMOVED_METHODS:
        assert method not in srv._methods, method


def test_free_tier_methods_have_no_contract():
    for method in REMOVED_METHODS:
        assert method not in registry.METHODS, method


def test_free_tier_challenge_event_is_gone():
    assert "free_tier.challenge" not in registry.EVENTS


def test_free_tier_calls_answer_unknown_method():
    for method in REMOVED_METHODS:
        response = srv.handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": {}})
        assert response["error"]["code"] == -32601, (method, response)
        assert method in response["error"]["message"]


def test_free_tier_handler_module_is_gone():
    with pytest.raises(ModuleNotFoundError):
        import tui_gateway.methods_free_tier  # noqa: F401


def test_free_tier_contract_types_are_gone():
    from tui_gateway.contracts import config_free_tier_control as contracts

    for name in REMOVED_CONTRACT_TYPES:
        assert not hasattr(contracts, name), name

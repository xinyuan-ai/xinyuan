"""Nous Portal inference_base_url host-allowlist validation, after the OAuth
engine removal (v1.0.0-xinyuan.2).

The validator moved verbatim from ``hermes_cli.auth_nous`` into
``hermes_cli.auth``: a Portal-returned inference URL is still checked
against the host allowlist before any bearer token is sent there. What is
gone is the refresh machinery around it (``_select_nous_invoke_jwt`` /
``_assert_nous_inference_jwt_usable``); the pure JWT-status helper survives.
"""

from __future__ import annotations

import base64
import json
import time

import pytest

from hermes_cli import auth

PROD_INFERENCE = "https://inference-api.nousresearch.com/v1"
WELCOME_INFERENCE = "https://welcome-api.nousresearch.com/v1"
ENV_INFERENCE = "https://inference.example-env.nousresearch.com/v1"


def _jwt(*, scope: str, exp_in: int = 3600) -> str:
    def b64(d):
        return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()

    claims = {"sub": "user-1", "scope": scope, "exp": int(time.time()) + exp_in}
    return ".".join([b64({"alg": "none"}), b64(claims), "sig"])


@pytest.mark.parametrize("url,expected", [
    (PROD_INFERENCE, PROD_INFERENCE),
    (WELCOME_INFERENCE, WELCOME_INFERENCE),
    (PROD_INFERENCE + "/", PROD_INFERENCE),  # trailing slash stripped
    ("http://inference-api.nousresearch.com/v1", None),  # non-https refused
    ("https://inference.example.com/v1", None),  # unknown host refused
    ("https://portal.nousresearch.com/v1", None),  # Nous-owned, not an inference gateway
    ("", None),
    (None, None),
])
def test_validate_nous_inference_url_from_network(url, expected):
    assert auth._validate_nous_inference_url_from_network(url) == expected


def test_operator_override_admits_its_named_host(monkeypatch):
    monkeypatch.setenv("NOUS_INFERENCE_BASE_URL", ENV_INFERENCE)
    assert auth._validate_nous_inference_url_from_network(ENV_INFERENCE) == ENV_INFERENCE


def test_operator_override_absent_refuses_the_env_host(monkeypatch):
    monkeypatch.delenv("NOUS_INFERENCE_BASE_URL", raising=False)
    assert auth._validate_nous_inference_url_from_network(ENV_INFERENCE) is None


def test_invoke_jwt_status_helper_survives_as_a_pure_function():
    assert auth._nous_invoke_jwt_status(_jwt(scope="inference:invoke")) is None
    assert (
        auth._nous_invoke_jwt_status(_jwt(scope="something:else"))
        == "missing_inference_invoke_scope"
    )
    assert auth._nous_invoke_jwt_status("not-a-jwt") == "access_token_not_jwt"


def test_refresh_side_helpers_are_gone():
    assert not hasattr(auth, "_select_nous_invoke_jwt")
    assert not hasattr(auth, "_assert_nous_inference_jwt_usable")
    assert not hasattr(auth, "_refresh_access_token")

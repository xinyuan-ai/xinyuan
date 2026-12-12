"""Desktop (dashboard API) Nous sign-in after the removal (v1.0.0-xinyuan.2).

The Nous OAuth catalog entry is gone, so ``POST /api/providers/oauth/nous/start``
answers ``400 Unknown provider nous``; there is no device code, no poller, no
handoff. ``GET /api/portal`` and the providers list report no free tier and no
Nous login.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from hermes_cli.web_server import _SESSION_TOKEN, app

client = TestClient(app)
HEADERS = {"X-Hermes-Session-Token": _SESSION_TOKEN}


def test_nous_start_is_unknown_provider():
    resp = client.post("/api/providers/oauth/nous/start", headers=HEADERS)
    assert resp.status_code == 400, resp.text
    assert "Unknown provider nous" in resp.json()["detail"]


def test_poll_of_an_unknown_session_is_404():
    resp = client.get("/api/providers/oauth/nous/poll/does-not-exist", headers=HEADERS)
    assert resp.status_code == 404, resp.text


def test_portal_status_reports_no_free_tier_and_no_login():
    status = client.get("/api/portal", headers=HEADERS).json()
    assert status["logged_in"] is False
    assert status["free_tier"] is False
    assert status["account_tier"] is None


def test_providers_list_has_no_nous_row():
    providers = client.get("/api/providers/oauth", headers=HEADERS).json()["providers"]
    assert "nous" not in [p["id"] for p in providers]

"""The desktop's sign-in and handoff reads after the removal (v1.0.0-xinyuan.2).

The Nous sign-in is gone, so no session can ever start: the start route answers
``400 Unknown provider nous``, polling an unknown session answers 404, and the
``/handoff`` route is gone entirely. The handoff helpers themselves survive as
pure reads over an (always empty) record set.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from hermes_cli import guest_handoff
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


def test_handoff_route_is_gone():
    resp = client.get("/api/providers/oauth/nous/handoff", headers=HEADERS)
    assert resp.status_code == 404, resp.text


def test_handoff_helpers_report_idle_with_no_record(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    assert guest_handoff.handoff_status() == {"state": "idle"}
    assert guest_handoff.result_lines({"state": "idle"}) == []
    assert guest_handoff.status_lines({"state": "idle"}) == []

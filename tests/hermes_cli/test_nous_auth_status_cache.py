"""``get_nous_auth_status()`` after the OAuth engine removal (v1.0.0-xinyuan.2).

The process-level cache is gone with the engine: there is no credential to
re-validate, so the status snapshot is a fresh constant dict on every call —
always logged out, with the removal error. Callers cannot mutate shared state
through it (each call returns a new dict), and invalidating the (nonexistent)
cache is a no-op.
"""

from __future__ import annotations

import json

from hermes_cli import auth as auth_mod


def _seed_auth_file(tmp_path):
    """Drop a placeholder auth.json into the test HERMES_HOME.

    The exact content doesn't matter — the snapshot no longer reads it.
    """
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"providers": {}}), encoding="utf-8")
    return auth


def test_get_nous_auth_status_is_always_logged_out(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    _seed_auth_file(tmp_path)

    status = auth_mod.get_nous_auth_status()
    assert status["logged_in"] is False
    assert status["provider"] == "nous"
    assert status["error_code"] == "nous_signin_removed"


def test_consecutive_calls_return_equal_fresh_dicts(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    _seed_auth_file(tmp_path)

    first = auth_mod.get_nous_auth_status()
    second = auth_mod.get_nous_auth_status()
    assert first == second
    assert first is not second, "each call returns a fresh dict"
    first["mutated"] = True
    assert "mutated" not in auth_mod.get_nous_auth_status()


def test_invalidate_cache_is_a_noop(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    _seed_auth_file(tmp_path)

    auth_mod.invalidate_nous_auth_status_cache()  # must not raise
    assert auth_mod.get_nous_auth_status()["logged_in"] is False


def test_status_cache_helper_is_gone():
    assert not hasattr(auth_mod, "_compute_nous_auth_status")

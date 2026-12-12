"""The one-time free-tier notice flag after the removal (v1.0.0-xinyuan.2).

No guest can exist anymore, so there is never a notice pending: the flag is
only ever relevant for a stored guest state, and none can be minted. The
account-seeded case is unchanged — a signed-in account is never told about
the free tier.
"""

import base64
import json
import time

from hermes_cli import anon_auth
from hermes_cli.auth import _auth_store_lock, _load_auth_store, _save_auth_store


def _jwt(**claims) -> str:
    def seg(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()
    payload = {"sub": "nas_user:1", "client_id": "nas-anonymous", "account_tier": "anonymous",
               "scope": "inference:invoke", "exp": int(time.time()) + 900, **claims}
    return f"{seg({'alg': 'RS256'})}.{seg(payload)}.sig"


def test_no_guest_means_no_notice_pending(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    assert anon_auth.ensure_portal_identity(explicit=True) is None
    assert anon_auth.has_guest() is False
    assert anon_auth.guest_notice_pending() is False
    assert anon_auth.mark_guest_notice_shown() is False


def test_signed_in_account_is_never_told_about_the_free_tier(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    with _auth_store_lock():
        store = _load_auth_store()
        store.setdefault("providers", {})["nous"] = {
            "auth_method": "oauth", "access_token": _jwt(client_id="hermes-cli", account_tier="pro"),
            "refresh_token": "rt", "expires_at": "2999-01-01T00:00:00+00:00"}
        _save_auth_store(store)

    assert not anon_auth.guest_notice_pending()
    assert anon_auth.mark_guest_notice_shown() is False
    assert anon_auth.GUEST_NOTICE_FLAG not in _load_auth_store()["providers"]["nous"]

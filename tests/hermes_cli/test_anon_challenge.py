"""The browser challenge in front of a token exchange after the removal (v1.0.0-xinyuan.2).

No exchange ever happens, so no challenge is ever required, presented to the
desktop, or polled: ``resolve_nous_runtime_credentials`` returns ``{}`` and
``resolve_nous_access_token`` raises before any network. What survives is the
pure presentation/parsing/record machinery — and ``_announce`` now always
returns False, so ``present`` falls through to the terminal for every surface.
"""

from __future__ import annotations

import pytest

from hermes_cli import anon_auth, anon_challenge

from tests.hermes_cli.anon_portal import PORTAL, install_portal


@pytest.fixture
def nas(monkeypatch, tmp_path):
    return install_portal(monkeypatch, tmp_path)


@pytest.fixture
def presented(monkeypatch):
    seen: list[anon_challenge.BrowserChallenge] = []
    monkeypatch.setattr(anon_challenge, "present", seen.append)
    return seen


def _desktop_backend(monkeypatch):
    """The backend Desktop spawned: the inherited flag plus the per-spawn credential."""
    monkeypatch.setenv("HERMES_DESKTOP", "1")
    monkeypatch.setenv("HERMES_DASHBOARD_SESSION_TOKEN", "spawn-token")


def _resolve():
    """A free-model call: no guest, no exchange, no challenge."""
    from hermes_cli.auth import resolve_nous_runtime_credentials
    assert anon_auth.ensure_portal_identity(explicit=True) is None
    return resolve_nous_runtime_credentials()


def _connectors_token():
    """A connectors / managed-tool token read: the sign-in is removed."""
    from hermes_cli.auth import resolve_nous_access_token
    with pytest.raises(anon_auth.AuthError) as excinfo:
        resolve_nous_access_token()
    assert excinfo.value.code == "nous_signin_removed"
    return None


class TestWhatTheClientSends:
    def test_no_exchange_is_ever_sent(self, nas):
        _connectors_token()
        assert nas.token_requests == []
        assert nas.calls == []


class TestRequiredChallenge:
    def test_a_free_model_call_never_reaches_a_challenge(self, nas, monkeypatch):
        assert _resolve() == {}
        assert [p for _, p in nas.calls].count("/api/anonymous/token") == 0
        assert [p for _, p in nas.calls].count("/api/anonymous/challenge/status") == 0
        assert anon_challenge.pending_challenge() is None

    def test_no_challenge_is_presented_for_any_nas_verdict(self, nas, presented, monkeypatch):
        import httpx
        nas.challenge_required = True
        nas.challenge_never_clears = True
        assert _resolve() == {}
        assert presented == []
        assert anon_challenge.pending_challenge() is None


class TestWhoWaits:
    def test_a_background_caller_never_prints_or_opens_a_browser(self, monkeypatch, capsys):
        import webbrowser
        monkeypatch.setattr(webbrowser, "open", lambda _url: pytest.fail("opened a browser in the background"))
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", True, 600, 2, "A quick check.")
        with anon_challenge.background_caller():
            anon_challenge.present(challenge)
        assert capsys.readouterr().err == ""

    def test_the_keepalive_and_the_status_paint_are_background_callers(self, nas, presented):
        from hermes_cli import auth
        from hermes_cli.nous_auth_keepalive import refresh_nous_auth_keepalive_once
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert refresh_nous_auth_keepalive_once() is False
        assert auth.get_nous_auth_status()["logged_in"] is False
        assert "/api/anonymous/challenge/status" not in [p for _, p in nas.calls]
        assert presented == []

    def test_an_inherited_desktop_flag_still_prints_the_link_in_the_terminal(self, nas, monkeypatch, capsys):
        """A ``hermes`` run in the desktop's terminal pane inherits HERMES_DESKTOP but not the spawn
        credential: it reports ``cli`` to the service and prints the link where its user is."""
        import webbrowser
        monkeypatch.setenv("HERMES_DESKTOP", "1")
        monkeypatch.delenv("HERMES_DASHBOARD_SESSION_TOKEN", raising=False)
        monkeypatch.setenv("SSH_TTY", "/dev/pts/0")
        monkeypatch.setattr(webbrowser, "open", lambda _url: False)
        _connectors_token()
        anon_challenge.present(anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", True, 600, 2, "m"))
        assert f"{PORTAL}/challenge?code=t" in capsys.readouterr().err


class TestOtherEndpointsAreUnchanged:
    @pytest.mark.parametrize("status,body", [
        (428, {"error": "challenge_required", "challenges": []}),
        (400, {"error": "pow_invalid"}),
        (403, {"error": "access_denied"}),
    ])
    def test_no_sign_up_is_ever_attempted(self, nas, status, body):
        import httpx
        nas.create_response = httpx.Response(status, json=body)
        assert anon_auth.ensure_portal_identity(explicit=True) is None
        assert anon_auth.last_mint_failure() is None
        assert nas.creates() == 0


class TestWhatIsNeverOpened:
    @pytest.mark.parametrize("url", [
        "javascript:alert(1)", "file:///etc/passwd", f"{PORTAL}.evil.example/challenge",
        PORTAL.replace("https://", "http://") + "/challenge", "", None])
    def test_same_origin_means_scheme_and_host(self, url):
        payload = {"challenges": [{"type": "browser", "url": url}]}
        assert anon_challenge.parse_browser_challenge(payload, PORTAL) is None

    def test_network_numbers_are_kept_finite_and_sane(self):
        def parsed(expires_in):
            return anon_challenge.parse_browser_challenge(
                {"challenges": [{"type": "browser", "url": f"{PORTAL}/challenge?code=t",
                                 "expires_in": expires_in}]}, PORTAL)
        assert parsed(float("inf")).expires_in == 600
        assert parsed(10 ** 12).expires_in == 900
        assert parsed(0).expires_in == 30
        assert parsed(True).expires_in == 600
        assert parsed(float("inf")).as_payload()["expires_in"] == 600

    def test_control_characters_never_reach_the_terminal(self):
        assert anon_challenge.server_message("Check\x1b[2J this") == "Check [2J this"
        payload = {"challenges": [{"type": "browser", "url": f"{PORTAL}/challenge?code=\x1b]0;x"}]}
        assert anon_challenge.parse_browser_challenge(payload, PORTAL) is None

class TestOptionalChallenge:
    def test_announce_is_always_false_so_present_falls_through_to_the_terminal(self, monkeypatch, capsys):
        """The free-tier challenge event is removed: there is no desktop surface
        to broadcast to, whatever the surface."""
        _desktop_backend(monkeypatch)
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", False, 600, 2, "m")
        assert anon_challenge._announce(challenge) is False
        anon_challenge.present(challenge)
        assert f"{PORTAL}/challenge?code=t" in capsys.readouterr().err

    def test_replayed_offers_keep_the_original_expiry_and_old_results_cannot_end_a_retry(self, nas, monkeypatch):
        clock = [100.0]
        monkeypatch.setattr(anon_challenge.time, "monotonic", lambda: clock[0])
        challenge = anon_challenge.BrowserChallenge(nas.challenge_url, False, 60, 2, "check")
        anon_challenge._record(challenge, new_attempt=False)
        clock[0] += 20
        anon_challenge._record(challenge, new_attempt=False)
        assert anon_challenge.pending_challenge()["expires_in"] == 40
        retry = anon_challenge._record(challenge, new_attempt=True)
        assert not anon_challenge.record_host_outcome(challenge.url, 0, "done")
        assert anon_challenge.pending_challenge()["attempt"] == retry.attempt
        clock[0] += 41
        assert anon_challenge.pending_challenge() is None


class TestPresenting:
    def test_the_desktop_backend_falls_through_to_the_terminal(self, monkeypatch):
        opened = []
        _desktop_backend(monkeypatch)
        monkeypatch.setattr(anon_challenge, "_present_in_terminal", opened.append)
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", True, 600, 2, "m")
        anon_challenge.present(challenge)
        assert anon_challenge._announce(challenge) is False
        assert opened == [challenge]

    def test_the_stdio_tui_gateway_falls_through_to_the_terminal(self, monkeypatch, capsys):
        """The TUI keeps its gateway's stderr as a log the user never sees — but with
        no challenge event to broadcast, the link goes to the terminal instead."""
        sent = []
        from tui_gateway import server
        monkeypatch.setattr(server, "_stdio_is_rpc_channel", True)
        monkeypatch.setattr(server, "_broadcast_global_event", lambda event, payload: sent.append((event, payload)))
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", True, 600, 2, "m")
        with anon_challenge.background_caller():
            anon_challenge.present(challenge)
        assert sent == []                                  # a keepalive tick never pops a browser
        anon_challenge.present(challenge)
        assert sent == []
        assert f"{PORTAL}/challenge?code=t" in capsys.readouterr().err

    def test_a_stdio_write_failure_falls_back_to_the_terminal(self, monkeypatch):
        """The stdio channel re-raises host I/O errors; the link must still reach the user."""
        from tui_gateway import server
        opened = []
        monkeypatch.setattr(server, "_stdio_is_rpc_channel", True)
        monkeypatch.setattr(server, "_broadcast_global_event", lambda *_: (_ for _ in ()).throw(OSError(28, "ENOSPC")))
        monkeypatch.setattr(anon_challenge, "_present_in_terminal", opened.append)
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", True, 600, 2, "m")
        anon_challenge.present(challenge)
        assert opened == [challenge]

    def test_a_terminal_opens_one_tab_per_ticket_however_many_attempts_resume_it(self, monkeypatch, capsys):
        import webbrowser
        from hermes_cli import auth_device_flow
        opened = []
        monkeypatch.setattr(auth_device_flow, "_is_remote_session", lambda: False)
        monkeypatch.setattr(auth_device_flow, "_can_open_graphical_browser", lambda: True)
        monkeypatch.setattr(webbrowser, "open", lambda url: opened.append(url) or True)
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=once", True, 600, 2, "m")
        anon_challenge.present(challenge)
        anon_challenge.present(challenge)
        assert opened == [challenge.url]
        assert capsys.readouterr().err.count(challenge.url) == 2     # the link is always shown

    def test_a_terminal_prints_the_link_and_skips_the_browser_over_ssh(self, monkeypatch, capsys):
        import webbrowser
        monkeypatch.setenv("SSH_TTY", "/dev/pts/0")
        monkeypatch.setattr(webbrowser, "open", lambda _url: pytest.fail("opened a browser over SSH"))
        challenge = anon_challenge.BrowserChallenge(f"{PORTAL}/challenge?code=t", True, 600, 2, "A quick check.")
        anon_challenge.present(challenge)
        err = capsys.readouterr().err
        assert "A quick check." in err and f"{PORTAL}/challenge?code=t" in err

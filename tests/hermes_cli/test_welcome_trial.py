"""The desktop's welcome trial after the removal (v1.0.0-xinyuan.2).

The trial is gone: ``claim_blocker()`` always blocks ("guests are switched
off"), so ``claim_desktop_free_tier()`` always returns None, no guest is ever
minted, and ``free_inference_active()`` is always False. What remains is the
blocker itself, the boot record, the onboarding-due bookkeeping, and the
provider ladder — none of which may offer the free tier.
"""

import contextlib

import pytest

from hermes_cli import anon_auth, install_state, welcome_trial
from tests.hermes_cli.anon_portal import as_local_desktop_backend, install_portal, off_local_desktop


@pytest.fixture
def portal(monkeypatch, tmp_path):
    return install_portal(monkeypatch, tmp_path)


def test_a_first_install_on_the_local_desktop_backend_claims_nothing(portal, monkeypatch):
    assert welcome_trial.claim_blocker() == "guests are switched off"
    assert welcome_trial.claim_desktop_free_tier() is None
    assert not anon_auth.free_inference_active()
    assert portal.creates() == 0


def test_the_claim_is_never_attempted_even_when_the_marker_write_would_fail(portal, monkeypatch):
    def lost_second_write(_flag):
        raise OSError("disk full")
    monkeypatch.setattr(anon_auth, "set_guest_flag", lost_second_write)
    as_local_desktop_backend(monkeypatch)

    assert welcome_trial.claim_desktop_free_tier() is None
    assert not anon_auth.free_inference_active()
    assert portal.creates() == 0


BLOCKED = {
    "the CLI": lambda mp, home: None,
    "an SSH backend": lambda mp, home: (mp.setenv("HERMES_DESKTOP", "1"), mp.delenv("HERMES_DASHBOARD_SESSION_TOKEN", raising=False)),
    "guests switched off": lambda mp, home: (as_local_desktop_backend(mp),
                                              (home / "config.yaml").write_text("nous:\n  guest: false\n", encoding="utf-8")),
    "a provider key": lambda mp, home: (as_local_desktop_backend(mp), mp.setenv("OPENROUTER_API_KEY", "sk-or-test")),
    "a used machine": lambda mp, home: (as_local_desktop_backend(mp), install_state.mark_machine_used()),
}


@pytest.mark.parametrize("case", list(BLOCKED))
def test_the_trial_is_never_claimed_outside_a_first_desktop_install(portal, monkeypatch, case):
    from hermes_constants import get_hermes_home

    BLOCKED[case](monkeypatch, get_hermes_home())

    assert welcome_trial.claim_desktop_free_tier() is None
    assert portal.creates() == 0
    assert not anon_auth.free_inference_active()


def _person_at_terminal(mp):
    """A person answering ``hermes setup``: a TTY stdin, no container, no CI, not spawned."""
    import io
    import sys

    tty = io.StringIO()
    tty.isatty = lambda: True
    mp.setattr(sys, "stdin", tty)
    mp.setattr("hermes_constants.is_container", lambda: False)
    mp.delenv("CI", raising=False)
    mp.delenv("HERMES_NONINTERACTIVE", raising=False)


CLI_BLOCKED = {
    "a container": lambda mp: mp.setattr("hermes_constants.is_container", lambda: True),
    "CI": lambda mp: mp.setenv("CI", "true"),
    "piped stdin": lambda mp: mp.setattr("hermes_cli.setup.is_interactive_stdin", lambda: False),
    "a dashboard-spawned run": lambda mp: mp.setenv("HERMES_NONINTERACTIVE", "1"),
}


@pytest.mark.parametrize("case", [None, *CLI_BLOCKED])
def test_cli_setup_claims_nothing_for_anyone(portal, monkeypatch, case):
    """First-run ``hermes setup`` never claims the trial anymore: the blocker is
    the removal itself, whatever the terminal looks like."""
    _person_at_terminal(monkeypatch)
    if case:
        CLI_BLOCKED[case](monkeypatch)
    assert welcome_trial.claim_desktop_free_tier(surface="cli_setup") is None
    assert welcome_trial.claim_blocker(surface="cli_setup") == "guests are switched off"
    assert portal.creates() == 0


def test_a_connector_guest_neither_claims_nor_carries_inference(portal, monkeypatch):
    from hermes_cli.auth import resolve_nous_access_token
    from hermes_cli.auth_constants import AuthError

    as_local_desktop_backend(monkeypatch)
    assert anon_auth.ensure_portal_identity(explicit=True) is None  # no guest is ever minted

    assert welcome_trial.claim_desktop_free_tier() is None
    assert not anon_auth.free_inference_active()
    with pytest.raises(AuthError) as excinfo:
        resolve_nous_access_token()
    assert excinfo.value.code == "nous_signin_removed"
    assert portal.token_requests == []


def test_no_trial_carries_inference_outside_the_desktop_either(portal, monkeypatch):
    off_local_desktop(monkeypatch)  # the same home, read by a CLI process

    assert not anon_auth.free_inference_active()
    assert welcome_trial.claim_desktop_free_tier() is None


def _chat(db_path, model: str) -> None:
    from persistence_assembly import open_persistence, profile_scope
    from tests.fixtures.storage_seed import seed_messages, seed_session

    with open_persistence(profile_scope(home=db_path.parent)) as db:
        seed_session(db, "s1", "desktop", model=model)
        seed_messages(db, "s1", {"role": "user", "content": "hi"})


def test_a_reaped_guest_is_still_not_replaced(portal, monkeypatch):
    anon_auth.clear_dead_guest("anon_credential_dead")

    assert welcome_trial.claim_desktop_free_tier() is None
    assert portal.creates() == 0


def test_no_guest_is_adopted_from_the_shared_store(portal, monkeypatch):
    from hermes_cli import auth

    as_local_desktop_backend(monkeypatch)
    # A guest seeded directly into the shared store (minting is gone, so tests
    # seed instead): no profile adopts it, because no guest is ever minted.
    with auth._auth_store_lock():
        auth._write_shared_nous_state(
            {"auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": "anon_0001",
             "account_tier": "anonymous", "access_token": "x",
             anon_auth.WELCOME_CLAIM_FLAG: False}, renewal=False)

    assert anon_auth.ensure_portal_identity(explicit=True) is None
    assert not anon_auth.free_inference_active()
    assert portal.creates() == 0


LOSSES = ["reaped", "replaced_by_connector"]


@pytest.mark.parametrize("loss", LOSSES)
def test_a_lost_trial_is_never_claimed_again_after_a_relaunch(portal, monkeypatch, loss):
    from hermes_cli import free_tier_bootstrap
    from hermes_cli.auth import resolve_provider
    from hermes_cli.auth_constants import AuthError
    from hermes_constants import get_hermes_home

    _chat(get_hermes_home() / "state.db", anon_auth.GUEST_MODEL)
    install_state.probe.cache_clear()  # the relaunch
    free_tier_bootstrap.reset_for_tests()
    free_tier_bootstrap.run_bootstrap(announce=False)

    assert welcome_trial.claim_desktop_free_tier() is None
    assert portal.creates() == 0
    assert not anon_auth.free_inference_active()
    with pytest.raises(AuthError):
        resolve_provider("auto")
    record = free_tier_bootstrap.current_record()
    assert (record.provider_configured, record.free_tier_account) == (False, False)
    assert record.failure_fields() == {}


def test_a_leftover_guest_pool_row_is_not_reported_as_a_nous_login(portal, monkeypatch):
    from hermes_cli.auth import get_nous_auth_status_local, write_credential_pool

    # The trial ran, so the pool holds the guest's exchanged token; the claim
    # is lost and only the pool row is left.
    write_credential_pool("nous", [{"id": "device_code:anon_0001", "source": "device_code",
                                    "access_token": "x", "refresh_token": "y"}])

    # Provider setup would otherwise tag Nous Portal "Connected" for a credential that runs nothing.
    assert get_nous_auth_status_local()["logged_in"] is False


@pytest.mark.parametrize("desktop", [True, False], ids=["local_desktop_backend", "elsewhere"])
def test_no_connector_guest_gets_an_inference_token(portal, monkeypatch, desktop):
    from hermes_cli.auth_constants import AuthError
    from hermes_cli.runtime_provider import resolve_runtime_provider
    from hermes_constants import get_hermes_home

    if desktop:
        as_local_desktop_backend(monkeypatch)
    assert anon_auth.ensure_portal_identity(explicit=True) is None
    (get_hermes_home() / "config.yaml").write_text("model:\n  provider: nous\n  default: nous/welcome\n",
                                                   encoding="utf-8")
    with contextlib.suppress(AuthError):
        resolve_runtime_provider(requested="nous")

    assert [r["body"].get("purpose") for r in portal.token_requests if r["body"].get("purpose") != "connectors"] == []


def test_the_token_seam_refuses_an_inference_token_to_a_guest_without_the_trial(portal, monkeypatch):
    import httpx

    from hermes_cli.auth_constants import AuthError

    as_local_desktop_backend(monkeypatch)
    # A guest seeded directly (minting is gone): no trial, so no inference token.
    state = {"auth_method": anon_auth.ANON_AUTH_METHOD, "anon_token": "anon_0001",
             "account_tier": "anonymous", "access_token": "x", "refresh_token": "y"}
    with httpx.Client() as client, pytest.raises(AuthError):
        anon_auth.refresh_guest_state(state, client, purpose="inference")

    assert not [r for r in portal.token_requests if r["body"].get("purpose") != "connectors"]


def _root_run():
    from hermes_cli.config_effective import load_user_config_effective
    from hermes_constants import get_default_hermes_root

    section = load_user_config_effective(get_default_hermes_root() / "config.yaml").get("onboarding") or {}
    return section.get("run")


def _relaunch():
    from hermes_cli import free_tier_bootstrap

    install_state.probe.cache_clear()
    free_tier_bootstrap.reset_for_tests()
    free_tier_bootstrap.run_bootstrap(announce=False)


@pytest.mark.parametrize("used", [False, True], ids=["fresh", "used"])
def test_the_first_desktop_boot_records_that_onboarding_is_due(portal, monkeypatch, used):
    from hermes_cli.onboarding_run import set_run

    as_local_desktop_backend(monkeypatch)
    if used:
        install_state.mark_machine_used()
    _relaunch()
    assert _root_run() is (None if used else True)

    if not used:  # once: a run that ended is not made due again by a later boot
        set_run(False)
        _relaunch()
        assert _root_run() is False


def test_a_missed_first_launch_stays_due_but_keeps_no_trial(portal, monkeypatch):
    from hermes_cli.onboarding_run import should_run
    from hermes_constants import get_hermes_home

    as_local_desktop_backend(monkeypatch)
    _relaunch()                                         # first boot; the app never opened onboarding
    _chat(get_hermes_home() / "state.db", "anthropic/claude")   # then the user chatted
    install_state.probe.cache_clear()

    assert install_state.probe().existing
    assert should_run() is True
    assert welcome_trial.claim_blocker() == "guests are switched off"
    assert welcome_trial.claim_desktop_free_tier() is None


def test_a_claim_cut_off_before_its_marker_write_never_claims(portal, monkeypatch):
    as_local_desktop_backend(monkeypatch)
    _relaunch()                                         # first boot: due, the trial reserved
    mark = install_state.mark_machine_used

    def die():
        raise RuntimeError("the process died here")
    monkeypatch.setattr(install_state, "mark_machine_used", die)  # nothing reaches the marker write
    assert welcome_trial.claim_desktop_free_tier() is None
    monkeypatch.setattr(install_state, "mark_machine_used", mark)
    _relaunch()
    anon_auth.clear_dead_guest("anon_credential_dead")

    assert welcome_trial.claim_desktop_free_tier() is None
    assert portal.creates() == 0


def test_two_installs_claiming_at_once_mint_no_trial(portal, monkeypatch, tmp_path):
    """Stable and canary started together: two data roots, one OS user, one
    marker. Neither claims — the blocker is the removal, not the lock."""
    from hermes_cli import auth
    from hermes_constants import get_hermes_home, reset_hermes_home_override, set_hermes_home_override

    as_local_desktop_backend(monkeypatch)
    _relaunch()
    monkeypatch.setattr(auth, "_nous_shared_auth_dir", lambda: get_hermes_home() / "shared-nous")
    canary_root = tmp_path / "hermes-canary"
    canary_root.mkdir()
    token = set_hermes_home_override(canary_root)
    try:
        canary_state = welcome_trial.claim_desktop_free_tier()
    finally:
        reset_hermes_home_override(token)

    assert welcome_trial.claim_desktop_free_tier() is None
    assert canary_state is None
    assert portal.creates() == 0


def test_one_due_answer_walks_the_provider_ladder_once(portal, monkeypatch):
    from hermes_cli import auth

    as_local_desktop_backend(monkeypatch)
    real, calls = auth.resolve_provider, []
    monkeypatch.setattr(auth, "resolve_provider", lambda *a, **kw: (calls.append(kw), real(*a, **kw))[1])

    assert welcome_trial.inference_available() is False  # fresh: no trial, no provider
    assert len(calls) == 1


def _cron_model() -> str:
    from cron.scheduler import _load_cron_job_config

    return _load_cron_job_config({"id": "j", "name": "j", "prompt": "x"}, "j", "j").model


def _kanban_worker_model(monkeypatch, tmp_path) -> str:
    from dataclasses import asdict
    from types import SimpleNamespace
    from contextlib import closing
    from hermes_cli import kanban_db as kb
    from hermes_cli.config import load_config
    from hermes_cli.kanban_db_connect import connect
    from hermes_constants import get_hermes_home
    from gateway.session_contract import SessionActor
    from gateway.session_kanban import build_kanban_policy
    from gateway.session_policy import restore_policy

    home = str(get_hermes_home())
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(tmp_path / "kanban"))
    monkeypatch.delenv("HERMES_KANBAN_DB", raising=False)
    monkeypatch.setattr("hermes_cli.profiles.resolve_profile_env", lambda name: home)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    kb.create_board("trial")
    with closing(connect(board="trial")) as conn:
        task_id = kb.create_task(conn, title="t", assignee="default", workspace_kind="dir", workspace_path=str(workspace))
        kb.recompute_ready(conn)
        task = kb.claim_task(conn, task_id)
    connection = SimpleNamespace(authority=SimpleNamespace(profile_id=home), native_owner=True,
                                 actor=SessionActor("owner", home, frozenset({"session:create"}), "transport"))
    params = dict(board="trial", task_id=task.id, run_id=task.current_run_id, claim_lock=task.claim_lock)
    policy, _ = build_kanban_policy(connection, params, load_config())
    return restore_policy(asdict(policy)).model


@pytest.fixture
def unconfigured_trial(portal, monkeypatch):
    """A fresh install with no model configured anywhere, read by the scheduler
    or the Kanban dispatcher (not Desktop work). No trial is claimed."""
    monkeypatch.delenv("HERMES_MODEL", raising=False)
    off_local_desktop(monkeypatch)
    yield
    from hermes_cli.config import load_config
    assert not (load_config().get("model") or {}).get("default")  # never persisted: a later provider wins


def test_no_trial_runs_a_default_cron_job_when_no_model_is_configured(unconfigured_trial):
    assert _cron_model() != anon_auth.GUEST_MODEL


def test_no_trial_runs_a_kanban_worker_when_no_model_is_configured(unconfigured_trial, monkeypatch, tmp_path):
    assert _kanban_worker_model(monkeypatch, tmp_path) != anon_auth.GUEST_MODEL


def test_a_configured_model_beats_anything_for_cron_jobs_and_kanban_workers(portal, monkeypatch, tmp_path):
    from hermes_constants import get_hermes_home

    monkeypatch.delenv("HERMES_MODEL", raising=False)
    off_local_desktop(monkeypatch)
    (get_hermes_home() / "config.yaml").write_text(
        "model:\n  provider: openrouter\n  default: anthropic/claude-sonnet-4\n", encoding="utf-8")

    assert _cron_model() == "anthropic/claude-sonnet-4"
    assert _kanban_worker_model(monkeypatch, tmp_path) == "anthropic/claude-sonnet-4"


def test_a_claimed_cli_trial_counts_as_no_configured_provider(portal, monkeypatch):
    """After "Free, start now", nothing is claimed, so ``hermes`` still sends
    the user back to setup — no provider is configured."""
    from hermes_cli.main import _has_any_provider_configured

    _person_at_terminal(monkeypatch)
    assert not _has_any_provider_configured()
    assert welcome_trial.claim_desktop_free_tier(surface="cli_setup") is None
    assert not _has_any_provider_configured()


def test_a_named_profile_never_looks_ready_on_the_default_profiles_trial(portal, monkeypatch, tmp_path):
    """The Desktop asks per named profile (``strict_profile_scope``): with no
    trial anywhere, no profile looks ready."""
    import os
    from hermes_cli.main import _has_any_provider_configured

    _person_at_terminal(monkeypatch)
    assert welcome_trial.claim_desktop_free_tier(surface="cli_setup") is None
    root = os.environ["HERMES_HOME"]
    named = tmp_path / "named"
    (named / "profiles").mkdir(parents=True)
    monkeypatch.setattr("hermes_constants.get_default_hermes_root", lambda **_kw: __import__("pathlib").Path(root))
    monkeypatch.setenv("HERMES_HOME", str(named))

    assert not anon_auth.free_inference_active()
    assert not _has_any_provider_configured(strict_profile_scope=True)


def test_first_run_on_the_free_tier_names_the_configured_model(portal, monkeypatch, capsys):
    """With no free tier, the setup summary names the seeded config's model —
    never the guest model, and never "(free)"."""
    from hermes_cli import setup_quick

    _person_at_terminal(monkeypatch)
    assert welcome_trial.claim_desktop_free_tier(surface="cli_setup") is None
    setup_quick._print_first_run_primer({"model": {"default": "anthropic/claude-opus-4.6"}})

    out = capsys.readouterr().out
    assert "Model: anthropic/claude-opus-4.6" in out
    assert "(free)" not in out

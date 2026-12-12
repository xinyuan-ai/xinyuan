"""Credential-pool guest rows after the free-tier removal (v1.0.0-xinyuan.2).

A guest that claimed the welcome trial used to leave a ``device_code`` row in
``credential_pool.nous``. No guest can be minted or claimed anymore, and the
resolver returns no credentials, so the pool never gains a Nous row — on the
desktop's local backend or anywhere else.
"""

from agent.credential_pool import load_pool
from hermes_cli import anon_auth
from hermes_cli.auth import resolve_nous_runtime_credentials
from tests.hermes_cli.anon_portal import as_local_desktop_backend, install_portal, off_local_desktop


def test_no_claimed_guest_leaves_a_pool_row(monkeypatch, tmp_path):
    install_portal(monkeypatch, tmp_path)
    as_local_desktop_backend(monkeypatch)

    assert anon_auth.ensure_portal_identity(explicit=True) is None
    assert resolve_nous_runtime_credentials() == {}
    assert not any(e.source == "device_code" for e in load_pool("nous").entries())

    off_local_desktop(monkeypatch)  # cron, the CLI, a side agent: not the Desktop

    assert resolve_nous_runtime_credentials() == {}
    assert not any(e.source == "device_code" for e in load_pool("nous").entries())

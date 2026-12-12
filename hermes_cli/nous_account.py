"""Nous portal account — REMOVED in v1.0.0-xinyuan.2.

The Nous account/plan/billing surface is gone: no portal account is ever
fetched, and no portal URL is ever produced. This module is a fail-open shim
preserving the names its (display-only) callers import; every read reports
"no Nous account" so those callers take their existing logged-out path.
No network call to any Nous host is made from here.
"""

from __future__ import annotations

from typing import Any

# Callers read this cache directly (plan_snapshot_sync); it stays empty.
# Shape matches the original: None (a (key, timestamp, info) tuple when filled).
_account_info_cache = None


def get_nous_portal_account_info(*args: Any, **kwargs: Any) -> None:
    """Was: fetch the portal account. Now: no Nous account exists."""
    return None


def cached_nous_portal_account_info(*args: Any, **kwargs: Any) -> None:
    """Was: the cached portal account snapshot. Now: none."""
    return None


def stored_token_account_info(*args: Any, **kwargs: Any) -> None:
    """Was: the account behind the stored token. Now: none."""
    return None


def nous_portal_topup_url(*args: Any, **kwargs: Any) -> None:
    """Was: the portal top-up URL. Now: no portal to top up on."""
    return None


def nous_portal_billing_url(*args: Any, **kwargs: Any) -> None:
    """Was: the portal billing URL. Now: no portal billing page."""
    return None


def resolve_nous_portal_base_url(*args: Any, **kwargs: Any) -> str:
    """Was: the portal base URL. Now: empty (the portal connector has no base)."""
    return ""


def format_nous_portal_entitlement_message(*args: Any, **kwargs: Any) -> str:
    """Was: the entitlement message for a Nous account. Now: empty."""
    return ""


def format_usage_window_block_guidance(*args: Any, **kwargs: Any) -> None:
    """Was: usage-window block guidance for a Nous account. Now: none."""
    return None


def nous_policy_notice(*args: Any, **kwargs: Any) -> str:
    """Was: the Nous policy notice. Now: empty."""
    return ""


def nous_policy_present(*args: Any, **kwargs: Any) -> bool:
    """Was: is a Nous policy present? Now: no."""
    return False

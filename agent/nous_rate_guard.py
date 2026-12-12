"""Nous rate guard — REMOVED in v1.0.0-xinyuan.2.

The Nous account/plan/billing surface is gone, so there is no Nous rate-limit
state left to guard on. This module is a fail-open shim: every guard reports
"no limit" and every record/clear is a no-op, so turn flow proceeds directly
(no cooldown, no cross-session breaker, no welcome-tier refusal synthesis).
Callers were intentionally left importing these names so the turn, recovery,
classifier and auxiliary-client paths keep working unchanged.
"""

from __future__ import annotations

from typing import Any


def clear_nous_rate_limit(*, anonymous: bool = False) -> None:
    """Was: clear the recorded Nous 429 state. Now: nothing to clear."""
    return None


def clear_upgraded_free_plan_limit(*args: Any, **kwargs: Any) -> None:
    """Was: clear the free-plan limit flag after an upgrade. Now: no-op."""
    return None


def active_nous_cooldown(*, anonymous: bool = False) -> None:
    """Was: the active Nous cooldown, if any. Now: never any cooldown."""
    return None


def format_remaining(seconds: Any) -> str:
    """Was: humanised remaining cooldown. Now: no cooldown to describe."""
    try:
        total = max(0, int(float(seconds or 0)))
    except (TypeError, ValueError):
        total = 0
    return f"{total}s"


def nous_rate_limit_remaining(*, anonymous: bool = False) -> None:
    """Was: seconds until the Nous rate limit resets. Now: no limit."""
    return None


def welcome_refusal_from_headers(headers: Any, body_wait: Any = None) -> dict[str, Any]:
    """Was: synthesise a welcome-tier refusal from 429 headers. Now: a neutral
    rate-limit refusal with no upgrade path (no free tier, no portal)."""
    retry_after = 0
    try:
        retry_after = int(body_wait or 0)
    except (TypeError, ValueError):
        retry_after = 0
    return {"reason": "rate_limited", "retry_after": retry_after, "alternates": [], "upgrade_url": ""}


def is_genuine_nous_rate_limit(*args: Any, **kwargs: Any) -> bool:
    """Was: is this 429 an exhausted Nous bucket? Now: never (no Nous breaker)."""
    return False


def is_long_welcome_rate_limit(*args: Any, **kwargs: Any) -> bool:
    """Was: is this a long welcome-tier allowance reset? Now: never."""
    return False


def record_turn_rate_limit(*args: Any, **kwargs: Any) -> None:
    """Was: record a turn's Nous 429 to the cross-session breaker. Now: no-op."""
    return None

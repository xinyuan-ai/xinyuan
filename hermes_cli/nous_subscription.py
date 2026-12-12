"""Nous subscription managed-tool capabilities — REMOVED in v1.0.0-xinyuan.2.

The Nous subscription (and the free tool pool behind it) is gone, so there is no
managed Tool Gateway entitlement left to report. This module is a fail-closed
shim preserving the names its callers import (``hermes_cli.tools_config``,
``hermes_cli.status_auth``, ``hermes_cli.web_routers.tools``,
``hermes_cli.web_routers.status``, ``hermes_cli.tools_config_providers``,
``hermes_cli.web_server_config``, ``gateway.platforms.api_server``,
``hermes_cli.model_setup_flows``): every feature reports unavailable and
not-managed, no defaults are ever applied, and the gateway offer is never
shown. Direct-provider tools (the user's own API keys) are unaffected — they
are probed by their own code paths, not here. No network call to any Nous
host is made from here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Optional

# Feature keys in the order the old module listed them.
_FEATURE_ORDER: tuple[str, ...] = ("web", "image_gen", "video_gen", "tts", "stt", "browser", "modal")

_FEATURE_LABELS: dict[str, str] = {
    "web": "Web tools",
    "image_gen": "Image generation",
    "video_gen": "Video generation",
    "tts": "OpenAI TTS",
    "stt": "Speech-to-text",
    "browser": "Browser automation",
    "modal": "Modal execution",
}

# Coverage category per managed feature (was built from the feature table).
MANAGED_FEATURE_COVERAGE_CATEGORY: dict[str, str] = {}

MANAGED_IMAGE_DEFAULT_KREA_MODEL = "krea-3"


@dataclass(frozen=True)
class NousFeatureState:
    key: str
    label: str
    included_by_default: bool
    available: bool
    active: bool
    managed_by_nous: bool
    direct_override: bool
    toolset_enabled: bool
    current_provider: str = ""
    explicit_configured: bool = False


def _off_state(key: str) -> NousFeatureState:
    """One feature with no Nous subscription behind it: never managed, never available."""
    return NousFeatureState(
        key=key, label=_FEATURE_LABELS.get(key, key), included_by_default=False,
        available=False, active=False, managed_by_nous=False,
        direct_override=False, toolset_enabled=False)


@dataclass(frozen=True)
class NousSubscriptionFeatures:
    subscribed: bool
    nous_auth_present: bool
    provider_is_nous: bool
    features: dict[str, NousFeatureState]
    account_info: Optional[Any] = None

    def __getattr__(self, name: str) -> NousFeatureState:  # ``features.web`` -> per-key state
        if name in _FEATURE_ORDER:
            return self.features[name]
        raise AttributeError(name)

    def items(self) -> Iterable[NousFeatureState]:
        return (self.features[key] for key in _FEATURE_ORDER)


def get_nous_subscription_features(
    config: Optional[dict[str, Any]] = None, *, force_fresh: bool = False,
) -> NousSubscriptionFeatures:
    """No Nous subscription exists: every managed feature is off, no account."""
    return NousSubscriptionFeatures(
        subscribed=False, nous_auth_present=False, provider_is_nous=False,
        features={key: _off_state(key) for key in _FEATURE_ORDER}, account_info=None)


def get_gateway_eligible_tools(
    config: Optional[dict[str, Any]] = None, *, force_fresh: bool = False,
) -> tuple[list[str], list[str], list[str], list[str]]:
    """(unconfigured, has_direct, explicit_configured, already_managed): nothing is ever offered."""
    return ([], [], [], [])


def apply_nous_managed_defaults(
    config: dict[str, Any], *, enabled_toolsets: Optional[Iterable[str]] = None,
    force_fresh: bool = False,
) -> set[str]:
    """No managed defaults to apply without a Nous subscription: nothing changed."""
    return set()


def prompt_enable_tool_gateway(
    config: dict[str, Any], *, force_fresh: bool = True,
) -> set[str]:
    """Never offer the Tool Gateway: no entitlement exists to route tools through."""
    return set()


def ensure_nous_portal_access(
    *, capability: str = "the Nous Tool Gateway", coverage_category: Optional[str] = None,
) -> bool:
    """No Nous entitlement exists, so access can never be ensured."""
    return False


def managed_image_partner(config: dict[str, Any]) -> Optional[str]:
    """No managed image partner without a Nous subscription."""
    return None

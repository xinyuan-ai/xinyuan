"""Xinyuan relay provider profile: the default provider in this build.

API-key provider on https://yuangeluyou.com/v1 (OpenAI-compatible). Models are
discovered live from the relay's /v1/models endpoint — no hard-coded model names.
"""

from providers import register_provider
from providers.base import ProviderProfile


xinyuan = ProviderProfile(
    name="xinyuan", env_vars=("XINYUAN_API_KEY",), display_name="Xinyuan",
    description="Xinyuan (yuangeluyou.com/v1 — your API key)",
    signup_url="https://yuangeluyou.com/v1",
    base_url="https://yuangeluyou.com/v1", base_url_env_var="XINYUAN_BASE_URL",
    aggregator=True,
)

register_provider(xinyuan)

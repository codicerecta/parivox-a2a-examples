"""Environment-driven configuration for the Harbor Parts Supply agent.

Everything comes from environment variables: no shared config source, no
private package. The agent needs no model key - its catalog is fixed data.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_PORT = 8080
# How long the agent pauses before each progress step. A real supplier's system
# takes a while to answer; pausing makes the progress visible to a person
# watching, which is what the example is for. Set it to 0 for tests and the TCK.
DEFAULT_STEP_DELAY_SECONDS = 4.0
# Progress steps in a typical quote (see catalog.plan_quote).
TYPICAL_STEPS = 5


class ConfigurationError(RuntimeError):
    """Raised at startup when the environment is not safe to serve from."""


@dataclass(frozen=True)
class Settings:
    api_key: str | None
    allow_anonymous: bool
    port: int
    public_url: str
    step_delay_seconds: float
    # Declared on the Agent Card, derived from the delay so it stays true.
    typical_duration_seconds: float

    @property
    def auth_enabled(self) -> bool:
        return not self.allow_anonymous


_TRUTHY = {"1", "true", "yes", "on"}


def load_settings(env: dict[str, str] | None = None) -> Settings:
    """Read settings, refusing to serve unauthenticated unless asked to."""
    source = dict(os.environ if env is None else env)

    api_key = (source.get("A2A_API_KEY") or "").strip() or None
    allow_anonymous = source.get("A2A_ALLOW_ANONYMOUS", "").strip().lower() in _TRUTHY
    if not api_key and not allow_anonymous:
        raise ConfigurationError(
            "Refusing to start: set A2A_API_KEY, or set A2A_ALLOW_ANONYMOUS=1 to "
            "serve without authentication (local development and CI only)."
        )

    try:
        port = int(source.get("PORT", DEFAULT_PORT))
    except ValueError as exc:
        raise ConfigurationError(f"PORT is not an integer: {source.get('PORT')!r}") from exc

    try:
        step_delay = float(source.get("STEP_DELAY_SECONDS", DEFAULT_STEP_DELAY_SECONDS))
    except ValueError as exc:
        raise ConfigurationError("STEP_DELAY_SECONDS is not a number") from exc
    if step_delay < 0:
        raise ConfigurationError("STEP_DELAY_SECONDS must not be negative")

    return Settings(
        api_key=api_key,
        allow_anonymous=allow_anonymous,
        port=port,
        public_url=(source.get("PUBLIC_URL") or "").strip()
        or f"http://localhost:{source.get('PORT', DEFAULT_PORT)}/",
        step_delay_seconds=step_delay,
        typical_duration_seconds=max(2.0, TYPICAL_STEPS * step_delay + 1.0),
    )


__all__ = ["ConfigurationError", "Settings", "load_settings"]

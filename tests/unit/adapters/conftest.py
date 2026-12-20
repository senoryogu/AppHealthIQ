"""Shared pytest fixtures for adapter unit tests."""

from __future__ import annotations

from typing import Optional

import pytest

from apphealthiq.adapters import SimulatedDataProvider

# Default profile mapping that exercises all five profiles via distinct instance IDs
_DEFAULT_PROFILE_MAPPING = {
    "steady-instance": "steady_state",
    "degrading-instance": "gradual_degradation",
    "spike-instance": "spike",
    "gaps-instance": "intermittent_gaps",
    "outage-instance": "full_outage",
}


@pytest.fixture
def simulated_provider():
    """Factory fixture that creates :class:`SimulatedDataProvider` instances.

    Returns a callable with the same signature as SimulatedDataProvider's
    constructor but with sensible defaults pre-filled (seed=42 and the
    standard five-profile mapping).  Any keyword argument can be overridden.

    Example::

        def test_something(simulated_provider):
            provider = simulated_provider()          # uses defaults
            custom  = simulated_provider(seed=99)   # override seed only
    """

    def factory(
        profile_mapping: Optional[dict[str, str]] = None,
        default_profile: str = "steady_state",
        seed: Optional[int] = 42,
        stale_minutes: Optional[int] = None,
    ) -> SimulatedDataProvider:
        mapping = (
            profile_mapping if profile_mapping is not None else _DEFAULT_PROFILE_MAPPING
        )
        return SimulatedDataProvider(
            profile_mapping=mapping,
            default_profile=default_profile,
            seed=seed,
            stale_minutes=stale_minutes,
        )

    return factory

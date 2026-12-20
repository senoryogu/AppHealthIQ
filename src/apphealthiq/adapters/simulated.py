"""SimulatedDataProvider: realistic metric simulation for the POC phase.

This adapter generates CPU, memory, and DB-connection utilisation metrics
without any dependency on a production observability platform.  It supports
five simulation profiles that can be assigned per instance_id:

* ``steady_state``        – Gaussian noise around healthy baseline values.
* ``gradual_degradation`` – Monotonically increasing utilisation over time.
* ``spike``               – Alternates between normal and 100 % utilisation.
* ``intermittent_gaps``   – Randomly raises MetricUnavailableError (~25 % rate).
* ``full_outage``         – Always raises MetricUnavailableError.

Usage example::

    from apphealthiq.adapters import SimulatedDataProvider

    provider = SimulatedDataProvider(
        profile_mapping={
            "web-01": "steady_state",
            "db-02":  "gradual_degradation",
            "api-03": "spike",
        },
        seed=42,
    )
    snapshot = await provider.get_metrics("web-01")
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from apphealthiq.adapters.base import MetricSnapshot
from apphealthiq.adapters.exceptions import MetricUnavailableError

# Mapping from profile name to internal method name
_SUPPORTED_PROFILES = frozenset(
    {"steady_state", "gradual_degradation", "spike", "intermittent_gaps", "full_outage"}
)

# Probability of raising MetricUnavailableError in the intermittent_gaps profile
_INTERMITTENT_GAP_PROBABILITY = 0.25


class SimulatedDataProvider:
    """Generates realistic metric snapshots for POC-phase testing.

    Parameters
    ----------
    profile_mapping:
        Maps instance_id strings to profile names.  Any instance not found
        in this mapping falls back to ``default_profile``.
    default_profile:
        Profile to use when an instance_id has no explicit mapping.
        Defaults to ``'steady_state'``.
    seed:
        Optional integer seed for the internal RNG, enabling fully
        deterministic test assertions.
    stale_minutes:
        When set, the returned ``MetricSnapshot.timestamp`` is offset
        this many minutes into the past to simulate stale data.
    """

    def __init__(
        self,
        profile_mapping: Optional[dict[str, str]] = None,
        default_profile: str = "steady_state",
        seed: Optional[int] = None,
        stale_minutes: Optional[int] = None,
    ) -> None:
        self._profile_mapping: dict[str, str] = (
            profile_mapping if profile_mapping is not None else {}
        )
        self._default_profile = default_profile
        self._stale_minutes = stale_minutes

        # Seeded RNG – shared across all profile methods within a single instance
        self._rng = random.Random(seed)

        # Per-instance counters used by stateful profiles
        self._spike_counters: dict[str, int] = {}
        self._degradation_counters: dict[str, int] = {}

    # ------------------------------------------------------------------
    # Public API (MetricsProvider Protocol)
    # ------------------------------------------------------------------

    async def get_metrics(self, instance_id: str) -> MetricSnapshot:
        """Return a MetricSnapshot for *instance_id*.

        The profile is resolved from ``profile_mapping`` with a fallback to
        ``default_profile``.  Values are clamped to ``[0.0, 100.0]``.

        Raises:
            MetricUnavailableError: For ``intermittent_gaps`` and
                ``full_outage`` profiles when simulated data is unavailable.
        """
        profile_name = self._profile_mapping.get(instance_id, self._default_profile)
        if profile_name not in _SUPPORTED_PROFILES:
            profile_name = self._default_profile

        dispatch = {
            "steady_state": self._steady_state,
            "gradual_degradation": self._gradual_degradation,
            "spike": self._spike,
            "intermittent_gaps": self._intermittent_gaps,
            "full_outage": self._full_outage,
        }
        profile_method = dispatch[profile_name]

        # May raise MetricUnavailableError for gap/outage profiles
        cpu, memory, db = profile_method(instance_id)

        # Clamp all values to the valid utilisation range
        cpu = max(0.0, min(100.0, cpu))
        memory = max(0.0, min(100.0, memory))
        db = max(0.0, min(100.0, db))

        # Build the timestamp (optionally shifted into the past)
        now = datetime.now(timezone.utc)
        if self._stale_minutes is not None:
            timestamp = now - timedelta(minutes=self._stale_minutes)
        else:
            timestamp = now

        return MetricSnapshot(
            cpu_percent=cpu,
            memory_percent=memory,
            db_connections_percent=db,
            timestamp=timestamp,
            source="simulated",
        )

    # ------------------------------------------------------------------
    # Private profile methods
    # Each method returns (cpu, memory, db) floats OR raises
    # MetricUnavailableError.  Clamping is applied by get_metrics().
    # ------------------------------------------------------------------

    def _steady_state(self, instance_id: str) -> tuple[float, float, float]:
        """Gaussian noise around healthy baseline values.

        Nominal values: CPU mean=40 std=10, MEM mean=50 std=10, DB mean=30 std=8.
        """
        cpu = self._rng.gauss(40.0, 10.0)
        memory = self._rng.gauss(50.0, 10.0)
        db = self._rng.gauss(30.0, 8.0)
        return cpu, memory, db

    def _gradual_degradation(self, instance_id: str) -> tuple[float, float, float]:
        """Monotonically increasing utilisation driven by an internal counter.

        Each successive call for the same instance_id increments all three
        metrics by a fixed step, simulating a gradual resource saturation.
        """
        counter = self._degradation_counters.get(instance_id, 0) + 1
        self._degradation_counters[instance_id] = counter
        step = counter * 3.0  # 3 percentage points per step
        cpu = 20.0 + step
        memory = 25.0 + step * 0.8
        db = 15.0 + step * 0.6
        return cpu, memory, db

    def _spike(self, instance_id: str) -> tuple[float, float, float]:
        """Alternates between maximum (100 %) and baseline utilisation.

        Odd-numbered calls are spikes (all metrics = 100.0); even-numbered
        calls return Gaussian values around low-to-moderate utilisation.
        This guarantees at least one exact 100.0 value within any two
        consecutive calls (AC-4 requirement).
        """
        counter = self._spike_counters.get(instance_id, 0) + 1
        self._spike_counters[instance_id] = counter

        if counter % 2 == 1:
            # Spike: return maximum utilisation
            return 100.0, 100.0, 100.0
        else:
            # Normal interval between spikes
            cpu = self._rng.gauss(30.0, 8.0)
            memory = self._rng.gauss(40.0, 8.0)
            db = self._rng.gauss(20.0, 5.0)
            return cpu, memory, db

    def _intermittent_gaps(self, instance_id: str) -> tuple[float, float, float]:
        """Raises MetricUnavailableError with ~25 % probability.

        When data is available, returns Gaussian noise with slightly higher
        variance to reflect an unstable source.
        """
        if self._rng.random() < _INTERMITTENT_GAP_PROBABILITY:
            raise MetricUnavailableError(
                instance_id=instance_id,
                reason="simulated_intermittent_gap",
            )
        cpu = self._rng.gauss(40.0, 15.0)
        memory = self._rng.gauss(50.0, 15.0)
        db = self._rng.gauss(30.0, 10.0)
        return cpu, memory, db

    def _full_outage(self, instance_id: str) -> tuple[float, float, float]:
        """Always raises MetricUnavailableError to simulate a complete outage."""
        raise MetricUnavailableError(
            instance_id=instance_id,
            reason="simulated_outage",
        )

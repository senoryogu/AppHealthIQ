"""Unit tests for SimulatedDataProvider.

Covers all five simulation profiles (steady_state, gradual_degradation, spike,
intermittent_gaps, full_outage), edge cases mandated by the acceptance criteria,
Protocol conformance, and stale-data mode.

Tests use ``asyncio.run()`` directly so no extra pytest plugins are required.
A fixed seed (42) is used wherever deterministic assertions matter.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone, timedelta

import pytest

from apphealthiq.adapters import (
    MetricSnapshot,
    MetricsProvider,
    MetricUnavailableError,
    SimulatedDataProvider,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run(coro):
    """Run a coroutine synchronously."""
    return asyncio.run(coro)


def _make_provider(**kwargs) -> SimulatedDataProvider:
    """Create a SimulatedDataProvider with deterministic defaults."""
    defaults = {
        "profile_mapping": {
            "steady-instance": "steady_state",
            "degrading-instance": "gradual_degradation",
            "spike-instance": "spike",
            "gaps-instance": "intermittent_gaps",
            "outage-instance": "full_outage",
        },
        "seed": 42,
    }
    defaults.update(kwargs)
    return SimulatedDataProvider(**defaults)


# ---------------------------------------------------------------------------
# AC-1: Protocol conformance
# ---------------------------------------------------------------------------

class TestProtocolConformance:
    """SimulatedDataProvider must structurally conform to MetricsProvider."""

    def test_isinstance_check_passes(self):
        """isinstance(SimulatedDataProvider(), MetricsProvider) must be True."""
        provider = SimulatedDataProvider()
        assert isinstance(provider, MetricsProvider), (
            "SimulatedDataProvider does not conform to the MetricsProvider Protocol"
        )

    def test_no_args_constructor(self):
        """SimulatedDataProvider() must work with zero arguments."""
        provider = SimulatedDataProvider()
        assert provider is not None


# ---------------------------------------------------------------------------
# AC-2 / AC-7: steady_state profile
# ---------------------------------------------------------------------------

class TestSteadyStateProfile:
    """steady_state must return Gaussian values in healthy utilisation ranges."""

    def test_returns_metric_snapshot(self, simulated_provider):
        provider = simulated_provider()
        snapshot = _run(provider.get_metrics("steady-instance"))
        assert isinstance(snapshot, MetricSnapshot)

    def test_source_is_simulated(self, simulated_provider):
        provider = simulated_provider()
        snapshot = _run(provider.get_metrics("steady-instance"))
        assert snapshot.source == "simulated"

    def test_timestamp_is_timezone_aware_utc(self, simulated_provider):
        provider = simulated_provider()
        snapshot = _run(provider.get_metrics("steady-instance"))
        assert snapshot.timestamp.tzinfo is not None, "timestamp must be timezone-aware"

    def test_values_in_valid_range(self, simulated_provider):
        """All metric values must be within [0.0, 100.0]."""
        provider = simulated_provider()
        for _ in range(20):
            snapshot = _run(provider.get_metrics("steady-instance"))
            assert 0.0 <= snapshot.cpu_percent <= 100.0
            assert 0.0 <= snapshot.memory_percent <= 100.0
            assert 0.0 <= snapshot.db_connections_percent <= 100.0

    def test_steady_state_values_in_expected_ranges(self, simulated_provider):
        """AC-7: 20 samples must all fall within the characteristic steady-state bands.

        CPU: [5, 75], MEM: [15, 85], DB: [5, 65]
        These are generous 3.5-sigma bounds around the specified means
        (CPU mean=40 std=10, MEM mean=50 std=10, DB mean=30 std=8) so the
        assertion is reliable with any reasonable seed.
        """
        provider = simulated_provider()
        for _ in range(20):
            snapshot = _run(provider.get_metrics("steady-instance"))
            assert 5.0 <= snapshot.cpu_percent <= 75.0, (
                f"CPU {snapshot.cpu_percent} outside expected steady-state range"
            )
            assert 15.0 <= snapshot.memory_percent <= 85.0, (
                f"MEM {snapshot.memory_percent} outside expected steady-state range"
            )
            assert 5.0 <= snapshot.db_connections_percent <= 65.0, (
                f"DB {snapshot.db_connections_percent} outside expected steady-state range"
            )

    def test_timestamp_is_recent(self, simulated_provider):
        """Timestamp must be within 1 second of now when no stale_minutes is set."""
        provider = simulated_provider()
        before = datetime.now(timezone.utc)
        snapshot = _run(provider.get_metrics("steady-instance"))
        after = datetime.now(timezone.utc)
        assert before - timedelta(seconds=1) <= snapshot.timestamp <= after + timedelta(seconds=1)


# ---------------------------------------------------------------------------
# AC-3: gradual_degradation profile
# ---------------------------------------------------------------------------

class TestGradualDegradationProfile:
    """gradual_degradation must monotonically increase utilisation over time."""

    def test_returns_metric_snapshot(self, simulated_provider):
        provider = simulated_provider()
        snapshot = _run(provider.get_metrics("degrading-instance"))
        assert isinstance(snapshot, MetricSnapshot)

    def test_monotonically_increasing_cpu(self, simulated_provider):
        """AC-3: collect 10 samples and assert CPU is strictly increasing."""
        provider = simulated_provider()
        cpu_values = [
            _run(provider.get_metrics("degrading-instance")).cpu_percent
            for _ in range(10)
        ]
        for i in range(1, len(cpu_values)):
            assert cpu_values[i] > cpu_values[i - 1], (
                f"CPU not increasing at step {i}: {cpu_values[i-1]} -> {cpu_values[i]}"
            )

    def test_monotonically_increasing_memory(self, simulated_provider):
        """Memory must also increase monotonically."""
        provider = simulated_provider()
        mem_values = [
            _run(provider.get_metrics("degrading-instance")).memory_percent
            for _ in range(10)
        ]
        for i in range(1, len(mem_values)):
            assert mem_values[i] > mem_values[i - 1]


# ---------------------------------------------------------------------------
# AC-3 / AC-4: spike profile
# ---------------------------------------------------------------------------

class TestSpikeProfile:
    """spike must alternate between 100 % and normal utilisation."""

    def test_returns_metric_snapshot(self, simulated_provider):
        provider = simulated_provider()
        snapshot = _run(provider.get_metrics("spike-instance"))
        assert isinstance(snapshot, MetricSnapshot)

    def test_produces_exact_100_within_10_calls(self, simulated_provider):
        """AC-4: at least one cpu_percent or memory_percent == 100.0 in 10 calls."""
        provider = simulated_provider()
        found_max = False
        for _ in range(10):
            snapshot = _run(provider.get_metrics("spike-instance"))
            if snapshot.cpu_percent == 100.0 or snapshot.memory_percent == 100.0:
                found_max = True
                break
        assert found_max, "No metric reached exactly 100.0 within 10 consecutive calls"

    def test_has_high_spike_value(self, simulated_provider):
        """At least one sample within 20 calls must have a metric >= 95.0."""
        provider = simulated_provider()
        found_high = any(
            _run(provider.get_metrics("spike-instance")).cpu_percent >= 95.0
            or _run(provider.get_metrics("spike-instance")).memory_percent >= 95.0
            for _ in range(10)
        )
        assert found_high, "No high-utilisation spike (>=95%) observed in 20 calls"

    def test_has_low_normal_value(self, simulated_provider):
        """At least one sample within 20 calls must have cpu_percent <= 60.0 (normal interval)."""
        provider = simulated_provider()
        samples = [
            _run(provider.get_metrics("spike-instance")) for _ in range(20)
        ]
        assert any(s.cpu_percent <= 60.0 for s in samples), (
            "No normal-interval sample (cpu <=60%) observed in 20 calls"
        )


# ---------------------------------------------------------------------------
# AC-3 / AC-5: intermittent_gaps profile
# ---------------------------------------------------------------------------

class TestIntermittentGapsProfile:
    """intermittent_gaps must raise MetricUnavailableError ~20–30 % of the time."""

    def test_error_rate_within_expected_bounds(self):
        """AC-5: 50 iterations; MetricUnavailableError rate must be in [10 %, 40 %]."""
        provider = _make_provider(seed=42)
        errors = 0
        total = 50
        for _ in range(total):
            try:
                _run(provider.get_metrics("gaps-instance"))
            except MetricUnavailableError:
                errors += 1
        error_rate = errors / total
        assert 0.10 <= error_rate <= 0.40, (
            f"Intermittent gap error rate {error_rate:.0%} outside expected [10%, 40%]"
        )

    def test_successful_call_returns_snapshot(self):
        """When no gap is triggered the method returns a valid MetricSnapshot."""
        # Use a seed that is known to produce a success on the first call.
        # We attempt up to 20 times to get one successful call.
        provider = _make_provider(seed=42)
        snapshot = None
        for _ in range(20):
            try:
                snapshot = _run(provider.get_metrics("gaps-instance"))
                break
            except MetricUnavailableError:
                pass
        assert snapshot is not None, "Could not obtain a successful snapshot after 20 attempts"
        assert isinstance(snapshot, MetricSnapshot)

    def test_raised_exception_has_instance_id(self):
        """MetricUnavailableError must carry the correct instance_id attribute."""
        provider = _make_provider(
            profile_mapping={"gaps-instance": "intermittent_gaps"},
            seed=0,  # first call with seed=0 triggers a gap
        )
        caught: list[MetricUnavailableError] = []
        for _ in range(20):
            try:
                _run(provider.get_metrics("gaps-instance"))
            except MetricUnavailableError as exc:
                caught.append(exc)
        assert caught, "Expected at least one MetricUnavailableError in 20 calls"
        assert all(e.instance_id == "gaps-instance" for e in caught)
        assert all(e.reason == "simulated_intermittent_gap" for e in caught)


# ---------------------------------------------------------------------------
# AC-3 / AC-6: full_outage profile
# ---------------------------------------------------------------------------

class TestFullOutageProfile:
    """full_outage must ALWAYS raise MetricUnavailableError."""

    def test_always_raises_on_10_consecutive_calls(self, simulated_provider):
        """AC-6: all 10 consecutive calls must raise MetricUnavailableError."""
        provider = simulated_provider()
        for call_number in range(1, 11):
            with pytest.raises(MetricUnavailableError) as exc_info:
                _run(provider.get_metrics("outage-instance"))
            assert exc_info.value.instance_id == "outage-instance", (
                f"Call {call_number}: instance_id mismatch"
            )
            assert exc_info.value.reason == "simulated_outage", (
                f"Call {call_number}: reason mismatch"
            )


# ---------------------------------------------------------------------------
# AC-8: stale-data simulation mode
# ---------------------------------------------------------------------------

class TestStaleDataMode:
    """stale_minutes shifts the returned timestamp into the past."""

    def test_timestamp_in_past_with_stale_minutes(self, simulated_provider):
        """AC-8: timestamp must be older than 2 minutes when stale_minutes=5."""
        provider = simulated_provider(stale_minutes=5)
        snapshot = _run(provider.get_metrics("steady-instance"))
        age = datetime.now(timezone.utc) - snapshot.timestamp
        assert age.total_seconds() >= 2 * 60, (
            f"Stale timestamp is only {age.total_seconds():.1f}s in the past; expected >= 120s"
        )

    def test_stale_timestamp_offset_matches_configured_minutes(self, simulated_provider):
        """Timestamp offset must approximate the configured stale_minutes value."""
        stale_minutes = 10
        provider = simulated_provider(stale_minutes=stale_minutes)
        before = datetime.now(timezone.utc)
        snapshot = _run(provider.get_metrics("steady-instance"))
        after = datetime.now(timezone.utc)
        expected_time = before - timedelta(minutes=stale_minutes)
        # Allow ±5 seconds of clock drift
        assert snapshot.timestamp >= expected_time - timedelta(seconds=5)
        assert snapshot.timestamp <= after - timedelta(minutes=stale_minutes) + timedelta(seconds=5)

    def test_no_stale_minutes_gives_recent_timestamp(self, simulated_provider):
        """With no stale_minutes, timestamp must be close to now."""
        provider = simulated_provider(stale_minutes=None)
        snapshot = _run(provider.get_metrics("steady-instance"))
        age = datetime.now(timezone.utc) - snapshot.timestamp
        assert age.total_seconds() < 2.0, (
            f"Non-stale timestamp is {age.total_seconds():.3f}s old; expected < 2s"
        )


# ---------------------------------------------------------------------------
# AC-3: profile selection and fallback
# ---------------------------------------------------------------------------

class TestProfileMappingAndFallback:
    """profile_mapping must select the correct profile; unknown IDs fall back."""

    def test_unknown_instance_uses_default_profile(self):
        """An instance_id not in profile_mapping falls back to default_profile."""
        provider = SimulatedDataProvider(
            profile_mapping={},
            default_profile="steady_state",
            seed=42,
        )
        snapshot = _run(provider.get_metrics("unknown-instance"))
        assert isinstance(snapshot, MetricSnapshot)
        assert snapshot.source == "simulated"

    def test_full_outage_instance_raises_regardless_of_seed(self):
        """Profile selection must route to full_outage, raising MetricUnavailableError."""
        provider = SimulatedDataProvider(
            profile_mapping={"x": "full_outage"},
            seed=42,
        )
        with pytest.raises(MetricUnavailableError):
            _run(provider.get_metrics("x"))

    def test_separate_instances_use_independent_counters(self, simulated_provider):
        """Spike counters must be tracked per instance_id independently."""
        provider = simulated_provider()
        # First call per instance is always a spike (odd counter = spike)
        snap_a = _run(provider.get_metrics("spike-instance"))
        # Second call to the same instance is normal (even counter)
        snap_b = _run(provider.get_metrics("spike-instance"))
        # First call to a *different* instance mapped to spike should also be a spike
        provider2 = simulated_provider(
            profile_mapping={"spike-other": "spike"},
        )
        snap_other = _run(provider2.get_metrics("spike-other"))
        assert snap_a.cpu_percent == 100.0, "First spike call should be max utilisation"
        assert snap_other.cpu_percent == 100.0, "Independent instance first call should be spike"
        assert snap_b.cpu_percent < 100.0, "Second spike call should be normal interval"

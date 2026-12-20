"""Unit tests for MetricSnapshot dataclass."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from apphealthiq.adapters.models import MetricSnapshot


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _valid_kwargs(**overrides: Any) -> dict[str, Any]:
    defaults: dict[str, Any] = {
        "cpu_percent": 50.0,
        "memory_percent": 50.0,
        "db_connections_percent": 50.0,
        "timestamp": datetime(2024, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
        "instance_id": "my-instance",
        "source": "simulated",
    }
    return {**defaults, **overrides}


# ---------------------------------------------------------------------------
# Valid construction
# ---------------------------------------------------------------------------

class TestValidConstruction:
    def test_all_fields_stored(self):
        ts = datetime(2024, 6, 15, 10, 30, 0, tzinfo=timezone.utc)
        snap = MetricSnapshot(
            cpu_percent=25.0,
            memory_percent=60.0,
            db_connections_percent=10.5,
            timestamp=ts,
            instance_id="app-1",
            source="simulated",
        )
        assert snap.cpu_percent == 25.0
        assert snap.memory_percent == 60.0
        assert snap.db_connections_percent == 10.5
        assert snap.timestamp == ts
        assert snap.instance_id == "app-1"
        assert snap.source == "simulated"

    def test_make_metric_snapshot_fixture(self, make_metric_snapshot):
        snap = make_metric_snapshot()
        assert isinstance(snap, MetricSnapshot)

    def test_fixture_override(self, make_metric_snapshot):
        snap = make_metric_snapshot(cpu_percent=99.0)
        assert snap.cpu_percent == 99.0


# ---------------------------------------------------------------------------
# Frozen immutability
# ---------------------------------------------------------------------------

class TestFrozenImmutability:
    def test_cpu_assignment_raises(self, make_metric_snapshot):
        snap = make_metric_snapshot()
        with pytest.raises(AttributeError):
            snap.cpu_percent = 10.0  # type: ignore[misc]

    def test_memory_assignment_raises(self, make_metric_snapshot):
        snap = make_metric_snapshot()
        with pytest.raises(AttributeError):
            snap.memory_percent = 10.0  # type: ignore[misc]

    def test_instance_id_assignment_raises(self, make_metric_snapshot):
        snap = make_metric_snapshot()
        with pytest.raises(AttributeError):
            snap.instance_id = "other"  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Boundary values — must succeed
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "field,value",
    [
        ("cpu_percent", 0.0),
        ("cpu_percent", 100.0),
        ("memory_percent", 0.0),
        ("memory_percent", 100.0),
        ("db_connections_percent", 0.0),
        ("db_connections_percent", 100.0),
    ],
)
def test_boundary_values_succeed(field: str, value: float):
    snap = MetricSnapshot(**_valid_kwargs(**{field: value}))
    assert getattr(snap, field) == value


# ---------------------------------------------------------------------------
# Invalid percentage values — must raise ValueError
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "field,value",
    [
        ("cpu_percent", -0.01),
        ("cpu_percent", 100.01),
        ("cpu_percent", -1.0),
        ("cpu_percent", 101.0),
        ("memory_percent", -0.01),
        ("memory_percent", 100.01),
        ("db_connections_percent", -0.01),
        ("db_connections_percent", 100.01),
    ],
)
def test_invalid_percentage_raises_value_error(field: str, value: float):
    with pytest.raises(ValueError, match=field):
        MetricSnapshot(**_valid_kwargs(**{field: value}))


# ---------------------------------------------------------------------------
# Naive datetime — must raise ValueError
# ---------------------------------------------------------------------------

def test_naive_datetime_raises():
    naive_ts = datetime(2024, 1, 1, 0, 0, 0)  # no tzinfo
    with pytest.raises(ValueError, match="timezone-aware"):
        MetricSnapshot(**_valid_kwargs(timestamp=naive_ts))


# ---------------------------------------------------------------------------
# Empty instance_id — must raise ValueError
# ---------------------------------------------------------------------------

def test_empty_instance_id_raises():
    with pytest.raises(ValueError, match="instance_id"):
        MetricSnapshot(**_valid_kwargs(instance_id=""))

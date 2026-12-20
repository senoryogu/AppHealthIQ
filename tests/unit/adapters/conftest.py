"""Shared pytest fixtures for the adapters unit-test suite."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from apphealthiq.adapters.models import MetricSnapshot

_DEFAULTS: dict[str, Any] = {
    "cpu_percent": 42.5,
    "memory_percent": 55.0,
    "db_connections_percent": 30.0,
    "timestamp": datetime(2024, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
    "instance_id": "test-instance-1",
    "source": "simulated",
}


@pytest.fixture
def make_metric_snapshot():
    """Factory fixture that generates valid MetricSnapshot instances.

    Usage::

        def test_something(make_metric_snapshot):
            snapshot = make_metric_snapshot(cpu_percent=99.0)
    """

    def _factory(**overrides: Any) -> MetricSnapshot:
        kwargs = {**_DEFAULTS, **overrides}
        return MetricSnapshot(**kwargs)

    return _factory

"""Unit tests for MetricsProvider Protocol runtime-checkable conformance."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from apphealthiq.adapters.models import MetricSnapshot
from apphealthiq.adapters.protocols import MetricsProvider


# ---------------------------------------------------------------------------
# A minimal conforming adapter (implements the required async method)
# ---------------------------------------------------------------------------

class _ConformingAdapter:
    """Minimal class that satisfies the MetricsProvider Protocol."""

    async def get_metrics(self, instance_id: str) -> MetricSnapshot:
        return MetricSnapshot(
            cpu_percent=0.0,
            memory_percent=0.0,
            db_connections_percent=0.0,
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
            instance_id=instance_id,
            source="test",
        )


# ---------------------------------------------------------------------------
# A non-conforming class (missing the required method)
# ---------------------------------------------------------------------------

class _NonConformingAdapter:
    """Class that does NOT implement get_metrics — should fail isinstance check."""

    def fetch_data(self) -> None:  # wrong method name
        pass


# ---------------------------------------------------------------------------
# A class with the wrong method signature (sync instead of async)
# ---------------------------------------------------------------------------

class _SyncAdapter:
    """Sync implementation — Python's Protocol structural check passes on name alone
    (not coroutine-ness), but we document the expectation here."""

    def get_metrics(self, instance_id: str) -> MetricSnapshot:  # type: ignore[override]
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestMetricsProviderProtocol:
    def test_conforming_class_passes_isinstance(self):
        adapter = _ConformingAdapter()
        assert isinstance(adapter, MetricsProvider)

    def test_non_conforming_class_fails_isinstance(self):
        adapter = _NonConformingAdapter()
        assert not isinstance(adapter, MetricsProvider)

    def test_protocol_is_runtime_checkable(self):
        """Verify that isinstance() can be used at runtime (requires @runtime_checkable)."""
        # If the Protocol were not @runtime_checkable, this would raise TypeError.
        try:
            result = isinstance(_ConformingAdapter(), MetricsProvider)
        except TypeError as exc:
            pytest.fail(f"MetricsProvider is not runtime_checkable: {exc}")
        assert result is True

    def test_class_with_get_metrics_passes(self):
        """Any class that declares get_metrics satisfies the structural check."""
        adapter = _SyncAdapter()
        assert isinstance(adapter, MetricsProvider)

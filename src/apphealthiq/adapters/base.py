"""Base types for the adapters module: MetricSnapshot and MetricsProvider Protocol."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable


@dataclass
class MetricSnapshot:
    """Normalized snapshot of application health metrics from any provider."""

    cpu_percent: float
    memory_percent: float
    db_connections_percent: float
    timestamp: datetime
    source: str


@runtime_checkable
class MetricsProvider(Protocol):
    """Protocol that all metrics adapters must satisfy.

    Any class implementing an async ``get_metrics`` method with the correct
    signature structurally conforms to this Protocol.  It is decorated with
    ``@runtime_checkable`` so ``isinstance`` checks work at test time (see AC-1).
    """

    async def get_metrics(self, instance_id: str) -> MetricSnapshot:
        """Retrieve current metrics for the given application instance.

        Args:
            instance_id: Unique identifier for the application instance.

        Returns:
            A :class:`MetricSnapshot` populated with current utilization values.

        Raises:
            MetricUnavailableError: When metrics cannot be obtained for the
                instance (e.g. simulated outage or intermittent gap).
        """
        ...

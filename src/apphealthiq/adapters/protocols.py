"""MetricsProvider Protocol — the interface contract every observability adapter must satisfy."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from apphealthiq.adapters.models import MetricSnapshot


@runtime_checkable
class MetricsProvider(Protocol):
    """Abstract interface for observability platform adapters.

    Every adapter (Dynatrace, Prometheus, Simulated, …) must implement
    this Protocol so that the scoring engine remains source-agnostic.
    Decorated with ``@runtime_checkable`` to allow ``isinstance`` checks
    at test time and in dependency-injection validation code.
    """

    async def get_metrics(self, instance_id: str) -> MetricSnapshot:
        """Retrieve current metrics for the specified application instance.

        Args:
            instance_id: The identifier of the target application instance.

        Returns:
            A fully-populated :class:`~apphealthiq.adapters.models.MetricSnapshot`
            with a timezone-aware timestamp.

        Raises:
            Exception: Concrete adapter implementations may raise adapter-specific
                exceptions when the upstream observability platform is unreachable
                or returns unexpected data.
        """
        ...

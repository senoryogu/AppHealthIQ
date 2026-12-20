"""Adapters package for AppHealthIQ metric providers.

Exports:
    MetricSnapshot     – Normalised snapshot dataclass consumed by the scoring engine.
    MetricsProvider    – Runtime-checkable Protocol all adapters must satisfy.
    MetricUnavailableError – Exception raised when metrics cannot be obtained.
    SimulatedDataProvider  – POC adapter that generates synthetic metric patterns.
"""

from apphealthiq.adapters.base import MetricSnapshot, MetricsProvider
from apphealthiq.adapters.exceptions import MetricUnavailableError
from apphealthiq.adapters.simulated import SimulatedDataProvider

__all__ = [
    "MetricSnapshot",
    "MetricsProvider",
    "MetricUnavailableError",
    "SimulatedDataProvider",
]

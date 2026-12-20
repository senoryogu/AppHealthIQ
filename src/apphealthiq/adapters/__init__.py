"""Public API for the adapters package.

Re-exports the two symbols that form the data contract between the
ingestion pipeline and the scoring engine.
"""

from apphealthiq.adapters.models import MetricSnapshot
from apphealthiq.adapters.protocols import MetricsProvider

__all__ = [
    "MetricSnapshot",
    "MetricsProvider",
]

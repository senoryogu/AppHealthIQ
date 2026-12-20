"""Exceptions raised by metrics adapters."""

from __future__ import annotations


class MetricUnavailableError(Exception):
    """Raised when metrics cannot be retrieved for an application instance.

    Attributes:
        instance_id: The identifier of the instance whose metrics are unavailable.
        reason: A short reason code describing why metrics are unavailable,
                e.g. ``'simulated_outage'`` or ``'simulated_intermittent_gap'``.
    """

    def __init__(self, instance_id: str, reason: str) -> None:
        self.instance_id = instance_id
        self.reason = reason
        super().__init__(
            f"Metrics unavailable for instance '{instance_id}': {reason}"
        )

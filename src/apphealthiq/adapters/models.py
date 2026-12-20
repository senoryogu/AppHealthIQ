"""MetricSnapshot dataclass — canonical data transfer object between ingestion pipeline and scoring engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class MetricSnapshot:
    """Immutable snapshot of resource-utilisation metrics for a single application instance.

    All three percentage fields must be in the closed interval [0.0, 100.0].
    The timestamp must be timezone-aware (tzinfo must be set).
    The instance_id must be a non-empty string.
    """

    cpu_percent: float
    memory_percent: float
    db_connections_percent: float
    timestamp: datetime
    instance_id: str
    source: str

    def __post_init__(self) -> None:
        # Validate percentage fields
        for field_name, value in (
            ("cpu_percent", self.cpu_percent),
            ("memory_percent", self.memory_percent),
            ("db_connections_percent", self.db_connections_percent),
        ):
            if not (0.0 <= value <= 100.0):
                raise ValueError(
                    f"{field_name} must be in [0.0, 100.0], got {value!r}"
                )

        # Validate instance_id is non-empty
        if not self.instance_id:
            raise ValueError("instance_id must be a non-empty string")

        # Validate timestamp is timezone-aware
        if self.timestamp is None:
            raise ValueError("timestamp must not be None")
        if self.timestamp.tzinfo is None:
            raise ValueError(
                "timestamp must be timezone-aware (tzinfo must be set); "
                "use datetime.now(tz=timezone.utc) or datetime.fromisoformat with offset"
            )

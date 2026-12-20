"""Health score calculator for AppHealthIQ."""

from apphealthiq.config.settings import ScoringProfile


class HealthScoreCalculator:
    """Computes a composite health score from utilization metrics.

    Uses the weighted linear formula:
        Score = 100 - (CPU_util * cpu_weight + MEM_util * memory_weight + DB_util * db_weight)

    The score is bounded to [0.0, 100.0] and rounded to 2 decimal places.
    """

    def __init__(self, weights: ScoringProfile) -> None:
        """Initialize calculator with a scoring profile.

        Args:
            weights: ScoringProfile instance containing validated weight configuration.
                     Weights must sum to 1.0 (within tolerance of 0.001).
        """
        self.weights = weights

    def calculate_score(
        self, cpu_util: float, mem_util: float, db_util: float
    ) -> float:
        """Calculate composite health score from utilization metrics.

        Args:
            cpu_util: CPU utilization percentage in [0.0, 100.0].
            mem_util: Memory utilization percentage in [0.0, 100.0].
            db_util: Database connection utilization percentage in [0.0, 100.0].

        Returns:
            Composite health score in [0.0, 100.0], rounded to 2 decimal places.
            Higher score means healthier system.

        Raises:
            ValueError: If any utilization value is outside the [0.0, 100.0] range.
        """
        self._validate_utilization(cpu_util, "cpu_util")
        self._validate_utilization(mem_util, "mem_util")
        self._validate_utilization(db_util, "db_util")

        raw_weighted_sum = (
            cpu_util * self.weights.cpu_weight
            + mem_util * self.weights.memory_weight
            + db_util * self.weights.db_connection_weight
        )

        score = round(max(0.0, min(100.0, 100.0 - raw_weighted_sum)), 2)
        return score

    @staticmethod
    def _validate_utilization(value: float, name: str) -> None:
        """Validate that a utilization value is within [0.0, 100.0].

        Args:
            value: The utilization value to validate.
            name: The parameter name, used in error messages.

        Raises:
            ValueError: If value is outside [0.0, 100.0].
        """
        if value < 0.0 or value > 100.0:
            raise ValueError(
                f"{name} must be in [0.0, 100.0], got {value}"
            )

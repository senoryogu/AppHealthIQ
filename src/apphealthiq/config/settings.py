"""Configuration settings for AppHealthIQ."""

from pydantic import BaseModel, model_validator


class ScoringProfile(BaseModel):
    """Weight configuration for the health score calculator.

    Weights represent the contribution of each metric to the overall health score.
    All weights must sum to exactly 1.0 (within a tolerance of 0.001).
    """

    cpu_weight: float = 0.35
    memory_weight: float = 0.35
    db_connection_weight: float = 0.30

    @model_validator(mode="after")
    def weights_must_sum_to_one(self) -> "ScoringProfile":
        """Validate that all weights sum to 1.0 within tolerance."""
        total = self.cpu_weight + self.memory_weight + self.db_connection_weight
        if abs(total - 1.0) >= 0.001:
            raise ValueError(
                f"Weights must sum to 1.0 (got {total:.6f}). "
                f"cpu_weight={self.cpu_weight}, memory_weight={self.memory_weight}, "
                f"db_connection_weight={self.db_connection_weight}"
            )
        return self

"""Centralized configuration module for AppHealthIQ.

All settings are overridable via environment variables with the APPHEALTHIQ_ prefix.
Nested settings use __ as the delimiter, e.g. APPHEALTHIQ_SCORING__CPU_WEIGHT=0.50.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ScoringProfile(BaseModel):
    """Weighted scoring parameters for health score calculation.

    Weights must sum to 1.0 (within float tolerance of 0.001).
    """

    cpu_weight: float = Field(default=0.35, ge=0.0, le=1.0)
    memory_weight: float = Field(default=0.35, ge=0.0, le=1.0)
    db_connection_weight: float = Field(default=0.30, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def weights_must_sum_to_one(self) -> "ScoringProfile":
        total = self.cpu_weight + self.memory_weight + self.db_connection_weight
        if abs(total - 1.0) >= 0.001:
            raise ValueError(
                f"Scoring weights must sum to 1.0, got {total:.4f} "
                f"(cpu={self.cpu_weight}, memory={self.memory_weight}, "
                f"db_connection={self.db_connection_weight})"
            )
        return self


class ClassificationConfig(BaseModel):
    """Four-tier health classification thresholds.

    Thresholds must satisfy: healthy_threshold > degraded_threshold > at_risk_threshold.
    """

    healthy_threshold: int = 80
    degraded_threshold: int = 60
    at_risk_threshold: int = 40

    @model_validator(mode="after")
    def thresholds_must_be_ordered(self) -> "ClassificationConfig":
        if not (self.healthy_threshold > self.degraded_threshold > self.at_risk_threshold):
            raise ValueError(
                f"Thresholds must satisfy healthy > degraded > at_risk, got "
                f"healthy={self.healthy_threshold}, degraded={self.degraded_threshold}, "
                f"at_risk={self.at_risk_threshold}"
            )
        return self


class CriticalOverrideConfig(BaseModel):
    """Critical resource threshold overrides (percentage-based).

    critical_percent must be greater than warning_percent.
    """

    warning_percent: float = 85.0
    critical_percent: float = 95.0

    @model_validator(mode="after")
    def critical_must_exceed_warning(self) -> "CriticalOverrideConfig":
        if self.critical_percent <= self.warning_percent:
            raise ValueError(
                f"critical_percent ({self.critical_percent}) must be greater than "
                f"warning_percent ({self.warning_percent})"
            )
        return self


class CollectionConfig(BaseModel):
    """Telemetry collection configuration."""

    interval_seconds: Literal[30, 60, 120] = 60
    staleness_threshold_seconds: int = Field(default=120, gt=0)


class CacheConfig(BaseModel):
    """Cache TTL configuration for metric and authorization caches."""

    metric_cache_ttl_seconds: int = Field(default=60, gt=0)
    auth_cache_ttl_seconds: int = Field(default=60, gt=0)


class RateLimitConfig(BaseModel):
    """Per-caller API rate limit configuration."""

    requests_per_minute: int = Field(default=100, gt=0)


class Settings(BaseSettings):
    """Top-level application settings for AppHealthIQ.

    All settings can be overridden via environment variables with the
    APPHEALTHIQ_ prefix. Nested settings use __ as the delimiter.

    Examples:
        APPHEALTHIQ_SCORING__CPU_WEIGHT=0.50
        APPHEALTHIQ_ADAPTER_TYPE=prometheus
        APPHEALTHIQ_LOG_LEVEL=DEBUG
    """

    model_config = SettingsConfigDict(
        env_prefix="APPHEALTHIQ_",
        env_nested_delimiter="__",
    )

    # Nested configuration models
    scoring: ScoringProfile = Field(default_factory=ScoringProfile)
    classification: ClassificationConfig = Field(default_factory=ClassificationConfig)
    critical_overrides: CriticalOverrideConfig = Field(default_factory=CriticalOverrideConfig)
    collection: CollectionConfig = Field(default_factory=CollectionConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    rate_limit: RateLimitConfig = Field(default_factory=RateLimitConfig)

    # Adapter selection
    adapter_type: Literal["dynatrace", "prometheus", "simulated"] = "simulated"

    # Secret fields (SecretStr prevents accidental logging — OWASP A04)
    dynatrace_api_token: SecretStr = SecretStr("")
    prometheus_url: SecretStr = SecretStr("http://localhost:9090")

    # General settings
    app_name: str = "AppHealthIQ"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings singleton.

    Decorated with @lru_cache so the same instance is returned for every
    call — suitable for use as a FastAPI Depends() injectable.

    To reset the cache in tests, call get_settings.cache_clear().
    """
    return Settings()

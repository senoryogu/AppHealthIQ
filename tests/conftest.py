"""Shared pytest fixtures for AppHealthIQ test suite."""
import pytest
from pydantic import SecretStr

from apphealthiq.config.settings import (
    CacheConfig,
    ClassificationConfig,
    CollectionConfig,
    CriticalOverrideConfig,
    RateLimitConfig,
    ScoringProfile,
    Settings,
)


@pytest.fixture
def test_settings() -> Settings:
    """Return a Settings instance with deterministic test values.

    Uses model construction (not environment variable resolution) so tests
    are hermetic and independent of the execution environment.

    Downstream module tests can import this fixture by declaring it as a
    function parameter — pytest discovers it via conftest.py automatically.
    """
    return Settings(
        scoring=ScoringProfile(
            cpu_weight=0.35,
            memory_weight=0.35,
            db_connection_weight=0.30,
        ),
        classification=ClassificationConfig(
            healthy_threshold=80,
            degraded_threshold=60,
            at_risk_threshold=40,
        ),
        critical_overrides=CriticalOverrideConfig(
            warning_percent=85.0,
            critical_percent=95.0,
        ),
        collection=CollectionConfig(
            interval_seconds=60,
            staleness_threshold_seconds=120,
        ),
        cache=CacheConfig(
            metric_cache_ttl_seconds=60,
            auth_cache_ttl_seconds=60,
        ),
        rate_limit=RateLimitConfig(requests_per_minute=100),
        adapter_type="simulated",
        prometheus_url=SecretStr("http://localhost:9090"),
        app_name="AppHealthIQ",
        log_level="INFO",
    )

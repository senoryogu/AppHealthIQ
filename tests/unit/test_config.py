"""Unit tests for the AppHealthIQ config module.

Tests cover:
- Default values match architecture specification
- Environment variable overrides for each field group
- Validation failure cases (bad weights, bad thresholds)
- SecretStr protection prevents token values from appearing in repr/str
- Literal constraints enforced for adapter_type and collection interval
"""
from __future__ import annotations

import pytest

from pydantic import SecretStr, ValidationError

from apphealthiq.config.settings import (
    CacheConfig,
    ClassificationConfig,
    CollectionConfig,
    CriticalOverrideConfig,
    RateLimitConfig,
    ScoringProfile,
    Settings,
    get_settings,
)


# ---------------------------------------------------------------------------
# Default value tests
# ---------------------------------------------------------------------------


class TestDefaultValues:
    """Verify that default values match the architecture specification."""

    def test_scoring_defaults(self):
        profile = ScoringProfile()
        assert profile.cpu_weight == pytest.approx(0.35)
        assert profile.memory_weight == pytest.approx(0.35)
        assert profile.db_connection_weight == pytest.approx(0.30)

    def test_classification_defaults(self):
        config = ClassificationConfig()
        assert config.healthy_threshold == 80
        assert config.degraded_threshold == 60
        assert config.at_risk_threshold == 40

    def test_critical_override_defaults(self):
        config = CriticalOverrideConfig()
        assert config.warning_percent == pytest.approx(85.0)
        assert config.critical_percent == pytest.approx(95.0)

    def test_collection_defaults(self):
        config = CollectionConfig()
        assert config.interval_seconds == 60
        assert config.staleness_threshold_seconds == 120

    def test_cache_defaults(self):
        config = CacheConfig()
        assert config.metric_cache_ttl_seconds == 60
        assert config.auth_cache_ttl_seconds == 60

    def test_rate_limit_defaults(self):
        config = RateLimitConfig()
        assert config.requests_per_minute == 100

    def test_settings_defaults(self):
        settings = Settings()
        assert settings.adapter_type == "simulated"
        assert settings.prometheus_url.get_secret_value() == "http://localhost:9090"
        assert settings.app_name == "AppHealthIQ"
        assert settings.log_level == "INFO"

    def test_settings_nested_defaults(self):
        settings = Settings()
        assert settings.scoring.cpu_weight == pytest.approx(0.35)
        assert settings.classification.healthy_threshold == 80
        assert settings.critical_overrides.warning_percent == pytest.approx(85.0)
        assert settings.collection.interval_seconds == 60
        assert settings.cache.metric_cache_ttl_seconds == 60
        assert settings.rate_limit.requests_per_minute == 100


# ---------------------------------------------------------------------------
# Environment variable override tests
# ---------------------------------------------------------------------------


class TestEnvVarOverrides:
    """Verify that environment variable overrides work for all field groups."""

    def test_scoring_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_SCORING__CPU_WEIGHT", "0.50")
        monkeypatch.setenv("APPHEALTHIQ_SCORING__MEMORY_WEIGHT", "0.30")
        monkeypatch.setenv("APPHEALTHIQ_SCORING__DB_CONNECTION_WEIGHT", "0.20")
        settings = Settings()
        assert settings.scoring.cpu_weight == pytest.approx(0.50)
        assert settings.scoring.memory_weight == pytest.approx(0.30)
        assert settings.scoring.db_connection_weight == pytest.approx(0.20)

    def test_classification_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_CLASSIFICATION__HEALTHY_THRESHOLD", "90")
        monkeypatch.setenv("APPHEALTHIQ_CLASSIFICATION__DEGRADED_THRESHOLD", "70")
        monkeypatch.setenv("APPHEALTHIQ_CLASSIFICATION__AT_RISK_THRESHOLD", "50")
        settings = Settings()
        assert settings.classification.healthy_threshold == 90
        assert settings.classification.degraded_threshold == 70
        assert settings.classification.at_risk_threshold == 50

    def test_critical_overrides_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_CRITICAL_OVERRIDES__WARNING_PERCENT", "80.0")
        monkeypatch.setenv("APPHEALTHIQ_CRITICAL_OVERRIDES__CRITICAL_PERCENT", "90.0")
        settings = Settings()
        assert settings.critical_overrides.warning_percent == pytest.approx(80.0)
        assert settings.critical_overrides.critical_percent == pytest.approx(90.0)

    def test_collection_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_COLLECTION__INTERVAL_SECONDS", "30")
        monkeypatch.setenv("APPHEALTHIQ_COLLECTION__STALENESS_THRESHOLD_SECONDS", "180")
        settings = Settings()
        assert settings.collection.interval_seconds == 30
        assert settings.collection.staleness_threshold_seconds == 180

    def test_cache_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_CACHE__METRIC_CACHE_TTL_SECONDS", "120")
        monkeypatch.setenv("APPHEALTHIQ_CACHE__AUTH_CACHE_TTL_SECONDS", "300")
        settings = Settings()
        assert settings.cache.metric_cache_ttl_seconds == 120
        assert settings.cache.auth_cache_ttl_seconds == 300

    def test_rate_limit_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_RATE_LIMIT__REQUESTS_PER_MINUTE", "200")
        settings = Settings()
        assert settings.rate_limit.requests_per_minute == 200

    def test_adapter_type_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_ADAPTER_TYPE", "prometheus")
        settings = Settings()
        assert settings.adapter_type == "prometheus"

    def test_log_level_env_override(self, monkeypatch):
        monkeypatch.setenv("APPHEALTHIQ_LOG_LEVEL", "DEBUG")
        settings = Settings()
        assert settings.log_level == "DEBUG"


# ---------------------------------------------------------------------------
# Validation failure tests
# ---------------------------------------------------------------------------


class TestValidationFailures:
    """Verify that invalid configurations are rejected with helpful errors."""

    @pytest.mark.parametrize(
        "cpu, memory, db",
        [
            (0.40, 0.35, 0.30),  # sum = 1.05
            (0.30, 0.30, 0.30),  # sum = 0.90
            (0.50, 0.50, 0.10),  # sum = 1.10
            (0.00, 0.00, 0.00),  # sum = 0.00
        ],
    )
    def test_scoring_weight_sum_validation_failure(self, cpu, memory, db):
        with pytest.raises(ValidationError) as exc_info:
            ScoringProfile(cpu_weight=cpu, memory_weight=memory, db_connection_weight=db)
        error_msg = str(exc_info.value)
        assert "sum" in error_msg.lower() or "1.0" in error_msg

    def test_scoring_weight_sum_success(self):
        # Exact boundary: sum exactly 1.0
        profile = ScoringProfile(cpu_weight=0.50, memory_weight=0.30, db_connection_weight=0.20)
        assert profile.cpu_weight == pytest.approx(0.50)

    def test_threshold_ordering_equal_healthy_degraded(self):
        with pytest.raises(ValidationError) as exc_info:
            ClassificationConfig(healthy_threshold=60, degraded_threshold=60, at_risk_threshold=40)
        error_msg = str(exc_info.value)
        assert "threshold" in error_msg.lower() or "healthy" in error_msg.lower()

    def test_threshold_ordering_degraded_less_than_at_risk(self):
        with pytest.raises(ValidationError):
            ClassificationConfig(healthy_threshold=80, degraded_threshold=40, at_risk_threshold=60)

    def test_threshold_ordering_inverted(self):
        with pytest.raises(ValidationError):
            ClassificationConfig(healthy_threshold=40, degraded_threshold=60, at_risk_threshold=80)

    def test_critical_override_warning_exceeds_critical(self):
        with pytest.raises(ValidationError):
            CriticalOverrideConfig(warning_percent=95.0, critical_percent=85.0)

    def test_critical_override_equal_values(self):
        with pytest.raises(ValidationError):
            CriticalOverrideConfig(warning_percent=90.0, critical_percent=90.0)

    def test_collection_invalid_interval(self):
        with pytest.raises(ValidationError):
            CollectionConfig(interval_seconds=45)  # not in Literal[30, 60, 120]

    def test_collection_negative_staleness_threshold(self):
        with pytest.raises(ValidationError):
            CollectionConfig(staleness_threshold_seconds=-1)

    def test_collection_zero_staleness_threshold(self):
        with pytest.raises(ValidationError):
            CollectionConfig(staleness_threshold_seconds=0)

    def test_cache_ttl_zero_rejected(self):
        with pytest.raises(ValidationError):
            CacheConfig(metric_cache_ttl_seconds=0)

    def test_rate_limit_zero_rejected(self):
        with pytest.raises(ValidationError):
            RateLimitConfig(requests_per_minute=0)

    def test_adapter_type_invalid(self):
        with pytest.raises(ValidationError):
            Settings(adapter_type="datadog")  # not in Literal


# ---------------------------------------------------------------------------
# SecretStr protection tests
# ---------------------------------------------------------------------------


class TestSecretStrProtection:
    """Verify that secret fields do not leak values in str/repr output."""

    def test_dynatrace_token_not_in_str(self):
        settings = Settings(dynatrace_api_token=SecretStr("super-secret-token-12345"))
        assert "super-secret-token-12345" not in str(settings)

    def test_dynatrace_token_not_in_repr(self):
        settings = Settings(dynatrace_api_token=SecretStr("super-secret-token-12345"))
        assert "super-secret-token-12345" not in repr(settings)

    def test_secret_str_repr_shows_masked(self):
        token = SecretStr("my-token-value")
        # Pydantic SecretStr shows '**********' in repr, never the actual value
        assert "my-token-value" not in repr(token)
        assert "my-token-value" not in str(token)

    def test_secret_str_get_secret_value(self):
        settings = Settings(dynatrace_api_token=SecretStr("actual-token"))
        assert settings.dynatrace_api_token.get_secret_value() == "actual-token"

    def test_prometheus_url_is_secret_str(self):
        settings = Settings()
        assert isinstance(settings.prometheus_url, SecretStr)

    def test_prometheus_url_not_in_repr(self):
        settings = Settings(prometheus_url=SecretStr("http://secret-prometheus:9090"))
        assert "http://secret-prometheus:9090" not in repr(settings)
        assert "http://secret-prometheus:9090" not in str(settings)


# ---------------------------------------------------------------------------
# get_settings lru_cache tests
# ---------------------------------------------------------------------------


class TestGetSettings:
    """Verify that get_settings returns a cached singleton."""

    def test_get_settings_returns_settings_instance(self):
        get_settings.cache_clear()
        settings = get_settings()
        assert isinstance(settings, Settings)

    def test_get_settings_is_cached(self):
        get_settings.cache_clear()
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def teardown_method(self, method):
        # Always clear cache after each test to avoid cross-test contamination
        get_settings.cache_clear()


# ---------------------------------------------------------------------------
# Fixture smoke test
# ---------------------------------------------------------------------------


def test_test_settings_fixture(test_settings):
    """Verify the shared conftest fixture returns a valid Settings instance."""
    assert isinstance(test_settings, Settings)
    assert test_settings.adapter_type == "simulated"
    assert test_settings.scoring.cpu_weight == pytest.approx(0.35)
    assert test_settings.classification.healthy_threshold == 80

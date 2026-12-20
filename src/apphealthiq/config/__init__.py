"""AppHealthIQ configuration module.

Provides centralized, environment-variable-bound settings using Pydantic BaseSettings.

Usage:
    from apphealthiq.config import get_settings, Settings

    settings = get_settings()  # cached singleton
"""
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

__all__ = [
    "CacheConfig",
    "ClassificationConfig",
    "CollectionConfig",
    "CriticalOverrideConfig",
    "RateLimitConfig",
    "ScoringProfile",
    "Settings",
    "get_settings",
]

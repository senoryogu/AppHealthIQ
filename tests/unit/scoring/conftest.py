"""Pytest fixtures for scoring module tests."""

import pytest
from pydantic import ValidationError

from apphealthiq.config.settings import ScoringProfile


@pytest.fixture
def default_weights() -> ScoringProfile:
    """Default ScoringProfile with cpu=0.35, memory=0.35, db=0.30."""
    return ScoringProfile(cpu_weight=0.35, memory_weight=0.35, db_connection_weight=0.30)


@pytest.fixture
def zero_db_weights() -> ScoringProfile:
    """ScoringProfile with zero db_connection_weight (cpu=0.50, memory=0.50, db=0.00)."""
    return ScoringProfile(cpu_weight=0.50, memory_weight=0.50, db_connection_weight=0.00)


@pytest.fixture
def single_metric_weights() -> ScoringProfile:
    """ScoringProfile with all weight on cpu (cpu=1.0, memory=0.0, db=0.0)."""
    return ScoringProfile(cpu_weight=1.0, memory_weight=0.0, db_connection_weight=0.0)


@pytest.fixture
def invalid_weights_data() -> dict:
    """Raw dict for invalid weights that do NOT sum to 1.0 (cpu=0.50, memory=0.50, db=0.50)."""
    return {"cpu_weight": 0.50, "memory_weight": 0.50, "db_connection_weight": 0.50}

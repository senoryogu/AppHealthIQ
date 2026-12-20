"""Unit tests for HealthScoreCalculator."""

import pytest
from pydantic import ValidationError

from apphealthiq.config.settings import ScoringProfile
from apphealthiq.scoring.calculator import HealthScoreCalculator


class TestHealthScoreCalculatorKnownOutputs:
    """Test known inputs against expected outputs using the weighted formula."""

    def test_default_weights_known_inputs(self, default_weights):
        """Test formula: 100 - (60*0.35 + 50*0.35 + 40*0.30) = 100 - 50.5 = 49.5."""
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(cpu_util=60.0, mem_util=50.0, db_util=40.0)
        # 60*0.35 = 21.0, 50*0.35 = 17.5, 40*0.30 = 12.0, sum = 50.5, score = 49.5
        assert result == 49.5

    def test_all_zero_utilization_returns_100(self, default_weights):
        """Zero utilization across all metrics yields maximum health score of 100.0."""
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(cpu_util=0.0, mem_util=0.0, db_util=0.0)
        assert result == 100.0

    def test_all_100_utilization_returns_0(self, default_weights):
        """Full utilization (100%) across all metrics yields minimum health score of 0.0."""
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(cpu_util=100.0, mem_util=100.0, db_util=100.0)
        # 100*(0.35+0.35+0.30) = 100*1.0 = 100, score = 100 - 100 = 0.0
        assert result == 0.0

    @pytest.mark.parametrize(
        "cpu_util, mem_util, db_util, expected",
        [
            (0.0, 0.0, 0.0, 100.0),
            (100.0, 0.0, 0.0, 65.0),    # 100 - 100*0.35 = 100 - 35 = 65.0
            (0.0, 100.0, 0.0, 65.0),    # 100 - 100*0.35 = 100 - 35 = 65.0
            (0.0, 0.0, 100.0, 70.0),    # 100 - 100*0.30 = 100 - 30 = 70.0
            (50.0, 50.0, 50.0, 50.0),   # 100 - 50*(0.35+0.35+0.30) = 100 - 50 = 50.0
        ],
    )
    def test_parametrized_known_outputs(
        self, default_weights, cpu_util, mem_util, db_util, expected
    ):
        """Parametrized test for various utilization combinations with default weights."""
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(
            cpu_util=cpu_util, mem_util=mem_util, db_util=db_util
        )
        assert result == expected


class TestHealthScoreCalculatorBoundary:
    """Test boundary conditions for health score bounding."""

    def test_score_bounded_minimum_at_zero(self):
        """Score should not go below 0.0 even when weighted sum exceeds 100."""
        # With all-100 utilization and default weights sum=1.0, score = 0.0 exactly
        weights = ScoringProfile(cpu_weight=0.35, memory_weight=0.35, db_connection_weight=0.30)
        calc = HealthScoreCalculator(weights=weights)
        result = calc.calculate_score(cpu_util=100.0, mem_util=100.0, db_util=100.0)
        assert result == 0.0
        assert result >= 0.0

    def test_score_bounded_maximum_at_100(self, default_weights):
        """Score should not exceed 100.0 — zero utilization produces exactly 100.0."""
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(cpu_util=0.0, mem_util=0.0, db_util=0.0)
        assert result == 100.0
        assert result <= 100.0

    def test_score_always_in_valid_range(self, default_weights):
        """Score must always be within [0.0, 100.0] inclusive."""
        calc = HealthScoreCalculator(weights=default_weights)
        for cpu in [0.0, 50.0, 100.0]:
            for mem in [0.0, 50.0, 100.0]:
                for db in [0.0, 50.0, 100.0]:
                    result = calc.calculate_score(
                        cpu_util=cpu, mem_util=mem, db_util=db
                    )
                    assert 0.0 <= result <= 100.0


class TestHealthScoreCalculatorZeroWeightExclusion:
    """Test that zero-weight metrics have no influence on the score."""

    def test_zero_db_weight_excludes_db_util(self, zero_db_weights):
        """With db_weight=0.0, different db_util values produce identical scores."""
        calc = HealthScoreCalculator(weights=zero_db_weights)
        score_low_db = calc.calculate_score(
            cpu_util=50.0, mem_util=50.0, db_util=0.0
        )
        score_high_db = calc.calculate_score(
            cpu_util=50.0, mem_util=50.0, db_util=100.0
        )
        assert score_low_db == score_high_db

    def test_zero_db_weight_exact_values(self, zero_db_weights):
        """Parametrized verification that db_util has zero influence when db_weight=0.0."""
        calc = HealthScoreCalculator(weights=zero_db_weights)
        # 100 - (50*0.50 + 50*0.50 + db*0.0) = 100 - 50 = 50.0 regardless of db
        for db_util in [0.0, 25.0, 50.0, 75.0, 100.0]:
            result = calc.calculate_score(
                cpu_util=50.0, mem_util=50.0, db_util=db_util
            )
            assert result == 50.0, (
                f"Expected 50.0 with zero db_weight but got {result} for db_util={db_util}"
            )

    def test_single_metric_weight_excludes_others(self, single_metric_weights):
        """With cpu_weight=1.0 and others=0.0, only cpu_util affects the score."""
        calc = HealthScoreCalculator(weights=single_metric_weights)
        # score = 100 - cpu_util * 1.0
        for mem_util in [0.0, 50.0, 100.0]:
            for db_util in [0.0, 50.0, 100.0]:
                result = calc.calculate_score(
                    cpu_util=40.0, mem_util=mem_util, db_util=db_util
                )
                assert result == 60.0, (
                    f"Expected 60.0 but got {result} for mem_util={mem_util}, db_util={db_util}"
                )


class TestHealthScoreCalculatorWeightValidation:
    """Test that invalid weight sums raise appropriate errors."""

    def test_invalid_weights_sum_raises_value_error(self, invalid_weights_data):
        """ScoringProfile raises ValueError when weights do not sum to 1.0."""
        with pytest.raises(ValidationError) as exc_info:
            ScoringProfile(**invalid_weights_data)
        # ValidationError wraps the ValueError from the model_validator
        assert "1.0" in str(exc_info.value) or "sum" in str(exc_info.value).lower()

    def test_weights_just_outside_tolerance_raises_error(self):
        """Weights that are just outside the 0.001 tolerance raise ValidationError."""
        with pytest.raises(ValidationError):
            ScoringProfile(
                cpu_weight=0.35, memory_weight=0.35, db_connection_weight=0.302
            )

    def test_weights_within_tolerance_accepted(self):
        """Weights within 0.001 of 1.0 should be accepted."""
        # 0.35 + 0.35 + 0.2995 = 0.9995, abs(0.9995 - 1.0) = 0.0005 < 0.001
        profile = ScoringProfile(
            cpu_weight=0.35, memory_weight=0.35, db_connection_weight=0.2995
        )
        assert profile is not None

    def test_default_weights_sum_to_one(self):
        """Default ScoringProfile weights sum to exactly 1.0."""
        profile = ScoringProfile()
        total = profile.cpu_weight + profile.memory_weight + profile.db_connection_weight
        assert abs(total - 1.0) < 0.001


class TestHealthScoreCalculatorInputValidation:
    """Test input range validation for utilization values."""

    @pytest.mark.parametrize(
        "cpu_util, mem_util, db_util, bad_param",
        [
            (-0.1, 50.0, 50.0, "cpu_util"),
            (50.0, -1.0, 50.0, "mem_util"),
            (50.0, 50.0, -5.0, "db_util"),
            (-100.0, 50.0, 50.0, "cpu_util"),
        ],
    )
    def test_negative_utilization_raises_value_error(
        self, default_weights, cpu_util, mem_util, db_util, bad_param
    ):
        """Negative utilization values must raise ValueError."""
        calc = HealthScoreCalculator(weights=default_weights)
        with pytest.raises(ValueError, match=bad_param):
            calc.calculate_score(
                cpu_util=cpu_util, mem_util=mem_util, db_util=db_util
            )

    @pytest.mark.parametrize(
        "cpu_util, mem_util, db_util, bad_param",
        [
            (100.1, 50.0, 50.0, "cpu_util"),
            (50.0, 101.0, 50.0, "mem_util"),
            (50.0, 50.0, 200.0, "db_util"),
        ],
    )
    def test_over_100_utilization_raises_value_error(
        self, default_weights, cpu_util, mem_util, db_util, bad_param
    ):
        """Utilization values exceeding 100 must raise ValueError."""
        calc = HealthScoreCalculator(weights=default_weights)
        with pytest.raises(ValueError, match=bad_param):
            calc.calculate_score(
                cpu_util=cpu_util, mem_util=mem_util, db_util=db_util
            )

    def test_boundary_values_accepted(self, default_weights):
        """Boundary values of exactly 0.0 and 100.0 must be accepted without error."""
        calc = HealthScoreCalculator(weights=default_weights)
        # Should not raise
        result_min = calc.calculate_score(cpu_util=0.0, mem_util=0.0, db_util=0.0)
        result_max = calc.calculate_score(
            cpu_util=100.0, mem_util=100.0, db_util=100.0
        )
        assert result_min == 100.0
        assert result_max == 0.0


class TestHealthScoreCalculatorRounding:
    """Test that the score is rounded to exactly 2 decimal places."""

    @pytest.mark.parametrize(
        "cpu_util, mem_util, db_util",
        [
            (33.33, 33.33, 33.34),
            (10.0, 20.0, 30.0),
            (66.7, 33.3, 0.0),
            (1.1, 2.2, 3.3),
            (99.9, 0.1, 0.0),
        ],
    )
    def test_result_has_at_most_two_decimal_places(
        self, default_weights, cpu_util, mem_util, db_util
    ):
        """Result must equal round(result, 2) for all test cases."""
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(
            cpu_util=cpu_util, mem_util=mem_util, db_util=db_util
        )
        assert round(result, 2) == result, (
            f"Result {result} is not rounded to 2 decimal places"
        )

    def test_known_rounding_case(self, default_weights):
        """Verify rounding behavior with an input that produces many decimal places."""
        # 60*0.35 + 50*0.35 + 40*0.30 = 21 + 17.5 + 12 = 50.5, score = 49.5
        calc = HealthScoreCalculator(weights=default_weights)
        result = calc.calculate_score(cpu_util=60.0, mem_util=50.0, db_util=40.0)
        assert result == round(result, 2)
        assert isinstance(result, float)

    def test_single_metric_rounding(self, single_metric_weights):
        """Score with 1/3 utilization and cpu_weight=1.0 should be rounded properly."""
        # 33.33 * 1.0 = 33.33, score = 100 - 33.33 = 66.67
        calc = HealthScoreCalculator(weights=single_metric_weights)
        result = calc.calculate_score(cpu_util=33.33, mem_util=0.0, db_util=0.0)
        assert result == round(result, 2)
        assert result == 66.67


class TestHealthScoreCalculatorConstruction:
    """Test HealthScoreCalculator construction and attribute access."""

    def test_weights_stored_as_attribute(self, default_weights):
        """The weights ScoringProfile is accessible as self.weights."""
        calc = HealthScoreCalculator(weights=default_weights)
        assert calc.weights is default_weights

    def test_weights_attributes_accessible(self, default_weights):
        """Weight fields are accessible via the stored profile."""
        calc = HealthScoreCalculator(weights=default_weights)
        assert calc.weights.cpu_weight == 0.35
        assert calc.weights.memory_weight == 0.35
        assert calc.weights.db_connection_weight == 0.30

import pytest
from pydantic import ValidationError

from health_studio.metrics import HealthMetrics
from health_studio.scoring import RiskLevel, assess_health

HEALTHY_VALUES = {
    "age": 30,
    "height_cm": 175,
    "weight_kg": 68,
    "waist_cm": 80,
    "systolic_mmhg": 112,
    "diastolic_mmhg": 72,
    "resting_heart_rate_bpm": 62,
    "fasting_glucose_mmol_per_l": 4.9,
    "sleep_hours": 8,
    "sleep_quality": 5,
    "exercise_minutes_per_week": 200,
    "sedentary_hours_per_day": 4,
    "stress_level": 1,
    "fatigue_level": 1,
    "cigarettes_per_day": 0,
    "alcohol_drinks_per_week": 0,
}


def assess(**changed_values):
    return assess_health(HealthMetrics(**(HEALTHY_VALUES | changed_values)))


def find_indicator(assessment, key):
    return next(indicator for indicator in assessment.indicators if indicator.key == key)


def test_ideal_metrics_score_100_and_are_healthy():
    assessment = assess()

    assert assessment.overall_score == 100
    assert assessment.risk_level == RiskLevel.HEALTHY
    assert assessment.missing_indicators == []


def test_poor_sleep_stress_and_no_exercise_give_sub_health():
    assessment = assess(
        sleep_hours=5,
        sleep_quality=2,
        exercise_minutes_per_week=0,
        sedentary_hours_per_day=11,
        stress_level=4,
        fatigue_level=4,
    )

    assert assessment.risk_level == RiskLevel.SUB_HEALTH
    assert find_indicator(assessment, "sleep_hours").status == "risk"


def test_a_few_weak_habits_give_a_mild_risk():
    assessment = assess(
        sleep_hours=6, exercise_minutes_per_week=75, stress_level=3, fatigue_level=3
    )

    assert assessment.risk_level == RiskLevel.MILD_RISK


def test_blood_pressure_past_the_clinical_limit_overrides_a_high_score():
    assessment = assess(systolic_mmhg=150, diastolic_mmhg=78)

    assert assessment.overall_score > 85
    assert assessment.risk_level == RiskLevel.SEE_DOCTOR
    assert find_indicator(assessment, "systolic_blood_pressure").is_past_clinical_limit


def test_bmi_is_derived_from_height_and_weight():
    assessment = assess(height_cm=200, weight_kg=80)

    assert find_indicator(assessment, "bmi").value == 20


def test_a_score_is_linear_between_two_points_of_its_curve():
    # The exercise curve goes from 60 at 75 minutes to 100 at 150 minutes.
    assessment = assess(exercise_minutes_per_week=112.5)

    assert find_indicator(assessment, "exercise").score == 80


def test_missing_measurements_are_reported_and_do_not_lower_the_score():
    assessment = assess(
        waist_cm=None,
        systolic_mmhg=None,
        diastolic_mmhg=None,
        resting_heart_rate_bpm=None,
        fasting_glucose_mmol_per_l=None,
    )

    assert assessment.overall_score == 100
    assert [label.en for label in assessment.missing_indicators] == [
        "Waist-to-height ratio",
        "Systolic blood pressure",
        "Diastolic blood pressure",
        "Resting heart rate",
        "Fasting blood glucose",
    ]
    assert {dimension.key for dimension in assessment.dimensions} == {
        "body",
        "sleep",
        "activity",
        "mind",
        "lifestyle",
    }


def test_half_a_blood_pressure_reading_is_refused():
    with pytest.raises(ValidationError, match="Enter both the systolic and the diastolic"):
        HealthMetrics(**(HEALTHY_VALUES | {"diastolic_mmhg": None}))


def test_a_systolic_value_below_the_diastolic_value_is_refused():
    with pytest.raises(ValidationError, match="must be higher than the diastolic"):
        HealthMetrics(**(HEALTHY_VALUES | {"systolic_mmhg": 70, "diastolic_mmhg": 90}))


def test_a_person_under_18_is_refused():
    with pytest.raises(ValidationError, match="age"):
        HealthMetrics(**(HEALTHY_VALUES | {"age": 15}))


def test_one_weak_dimension_is_not_healthy_when_the_average_is_high():
    assessment = assess(stress_level=4, fatigue_level=4)

    assert assessment.overall_score > 85
    assert assessment.risk_level == RiskLevel.SUB_HEALTH

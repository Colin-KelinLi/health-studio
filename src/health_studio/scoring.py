"""Score a set of health metrics and report the sub-health risk.

`assess_health` is the one entry point. It reads each indicator from the
metrics, scores it from 0 to 100 on a piecewise-linear curve, averages the
indicators of each dimension, and combines the dimensions with fixed weights.

The result is a wellness screening, not a medical diagnosis. The curves and
the clinical limits come from the public guidelines that
`.claude/rules/health-scoring.md` lists.
"""

import logging
from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel

from health_studio.metrics import HealthMetrics

logger = logging.getLogger(__name__)


class IndicatorStatus(StrEnum):
    GOOD = "good"
    WATCH = "watch"
    RISK = "risk"


class RiskLevel(StrEnum):
    HEALTHY = "healthy"
    MILD_RISK = "mild_risk"
    SUB_HEALTH = "sub_health"
    # At least one value is past a clinical limit. This level overrides the score.
    SEE_DOCTOR = "see_doctor"


# An indicator score at or above this is good; at or above the second is watch.
GOOD_SCORE = 85.0
WATCH_SCORE = 60.0
# An overall score at or above this is healthy; at or above the second is a mild risk.
HEALTHY_SCORE = 85.0
MILD_RISK_SCORE = 70.0
# The overall score is an average, and an average hides one weak dimension. So the
# weakest dimension also limits the level: below the first is not healthy, below the
# second is sub-health.
HEALTHY_DIMENSION_SCORE = 70.0
MILD_RISK_DIMENSION_SCORE = 50.0


class LocalizedText(BaseModel):
    en: str
    zh: str


@dataclass(frozen=True)
class Indicator:
    """One scored quantity, with its score curve and its clinical limits.

    `score_points` are `(value, score)` pairs in ascending value. The score is
    linear between two points and constant outside the first and the last.
    A value below `alert_below` or at or above `alert_at_or_above` is past a
    clinical limit, and the person must see a doctor.
    """

    key: str
    dimension: str
    label: LocalizedText
    unit: str
    read_value: Callable[[HealthMetrics], float | None]
    score_points: tuple[tuple[float, float], ...]
    advice: LocalizedText
    alert_below: float | None = None
    alert_at_or_above: float | None = None

    def score(self, value: float) -> float:
        """Return the score from 0 to 100 for `value`."""
        values = [point[0] for point in self.score_points]
        upper = bisect_right(values, value)
        if upper == 0:
            return self.score_points[0][1]
        if upper == len(values):
            return self.score_points[-1][1]
        (low_value, low_score), (high_value, high_score) = self.score_points[upper - 1 : upper + 1]
        fraction = (value - low_value) / (high_value - low_value)
        return low_score + fraction * (high_score - low_score)

    def is_past_clinical_limit(self, value: float) -> bool:
        is_too_low = self.alert_below is not None and value < self.alert_below
        is_too_high = self.alert_at_or_above is not None and value >= self.alert_at_or_above
        return is_too_low or is_too_high


def _read_bmi(metrics: HealthMetrics) -> float:
    return metrics.weight_kg / (metrics.height_cm / 100) ** 2


def _read_waist_to_height_ratio(metrics: HealthMetrics) -> float | None:
    if metrics.waist_cm is None:
        return None
    return metrics.waist_cm / metrics.height_cm


# The weight of each dimension in the overall score. The weights sum to 1.
DIMENSION_WEIGHTS: dict[str, float] = {
    "body": 0.15,
    "cardiovascular": 0.20,
    "metabolic": 0.10,
    "sleep": 0.20,
    "activity": 0.15,
    "mind": 0.15,
    "lifestyle": 0.05,
}

DIMENSION_LABELS: dict[str, LocalizedText] = {
    "body": LocalizedText(en="Body composition", zh="体型体重"),
    "cardiovascular": LocalizedText(en="Cardiovascular", zh="心血管"),
    "metabolic": LocalizedText(en="Metabolic", zh="代谢"),
    "sleep": LocalizedText(en="Sleep", zh="睡眠"),
    "activity": LocalizedText(en="Activity", zh="运动"),
    "mind": LocalizedText(en="Stress and energy", zh="压力与精力"),
    "lifestyle": LocalizedText(en="Lifestyle", zh="生活习惯"),
}

INDICATORS: tuple[Indicator, ...] = (
    Indicator(
        key="bmi",
        dimension="body",
        label=LocalizedText(en="Body mass index", zh="体重指数 BMI"),
        unit="kg/m²",
        read_value=_read_bmi,
        score_points=(
            (15, 0),
            (18.5, 85),
            (20, 100),
            (24, 100),
            (25, 85),
            (28, 60),
            (30, 40),
            (35, 0),
        ),
        advice=LocalizedText(
            en="Keep BMI between 18.5 and 24.9 with a balanced diet and regular exercise.",
            zh="通过均衡饮食和规律运动，把 BMI 保持在 18.5–24.9。",
        ),
        alert_below=16,
        alert_at_or_above=30,
    ),
    Indicator(
        key="waist_to_height_ratio",
        dimension="body",
        label=LocalizedText(en="Waist-to-height ratio", zh="腰高比"),
        unit="",
        read_value=_read_waist_to_height_ratio,
        score_points=(
            (0.34, 60),
            (0.40, 100),
            (0.49, 100),
            (0.50, 85),
            (0.55, 60),
            (0.60, 40),
            (0.70, 0),
        ),
        advice=LocalizedText(
            en="Keep your waist below half of your height. Abdominal fat raises the risk.",
            zh="腰围应小于身高的一半。腹部脂肪会提高代谢风险。",
        ),
    ),
    Indicator(
        key="systolic_blood_pressure",
        dimension="cardiovascular",
        label=LocalizedText(en="Systolic blood pressure", zh="收缩压"),
        unit="mmHg",
        read_value=lambda metrics: metrics.systolic_mmhg,
        score_points=(
            (80, 40),
            (90, 85),
            (100, 100),
            (119, 100),
            (120, 85),
            (130, 60),
            (140, 40),
            (180, 0),
        ),
        advice=LocalizedText(
            en="Aim below 120 mmHg. Reduce salt, exercise, and measure again on another day.",
            zh="目标低于 120 mmHg。少盐、多运动，并改天复测。",
        ),
        alert_at_or_above=140,
    ),
    Indicator(
        key="diastolic_blood_pressure",
        dimension="cardiovascular",
        label=LocalizedText(en="Diastolic blood pressure", zh="舒张压"),
        unit="mmHg",
        read_value=lambda metrics: metrics.diastolic_mmhg,
        score_points=((50, 40), (60, 85), (65, 100), (79, 100), (80, 60), (90, 40), (120, 0)),
        advice=LocalizedText(
            en="Aim below 80 mmHg. Reduce salt and alcohol, and measure again on another day.",
            zh="目标低于 80 mmHg。少盐限酒，并改天复测。",
        ),
        alert_at_or_above=90,
    ),
    Indicator(
        key="resting_heart_rate",
        dimension="cardiovascular",
        label=LocalizedText(en="Resting heart rate", zh="静息心率"),
        unit="bpm",
        read_value=lambda metrics: metrics.resting_heart_rate_bpm,
        score_points=((40, 60), (50, 100), (70, 100), (80, 85), (90, 60), (100, 40), (120, 0)),
        advice=LocalizedText(
            en="Regular aerobic exercise, enough sleep and less caffeine lower the resting rate.",
            zh="规律有氧运动、充足睡眠和少摄入咖啡因可以降低静息心率。",
        ),
        alert_below=40,
        alert_at_or_above=100,
    ),
    Indicator(
        key="fasting_glucose",
        dimension="metabolic",
        label=LocalizedText(en="Fasting blood glucose", zh="空腹血糖"),
        unit="mmol/L",
        read_value=lambda metrics: metrics.fasting_glucose_mmol_per_l,
        score_points=(
            (3.0, 0),
            (3.9, 85),
            (4.4, 100),
            (5.5, 100),
            (5.6, 80),
            (6.9, 45),
            (7.0, 40),
            (10, 0),
        ),
        advice=LocalizedText(
            en="Aim for 3.9 to 5.5 mmol/L. Reduce sugar and refined carbohydrates.",
            zh="空腹血糖宜在 3.9–5.5 mmol/L。减少糖和精制碳水。",
        ),
        alert_below=3.9,
        alert_at_or_above=7.0,
    ),
    Indicator(
        key="sleep_hours",
        dimension="sleep",
        label=LocalizedText(en="Sleep per night", zh="每晚睡眠时长"),
        unit="h",
        read_value=lambda metrics: metrics.sleep_hours,
        score_points=((4, 0), (5, 40), (6, 60), (7, 100), (9, 100), (10, 70), (12, 40)),
        advice=LocalizedText(
            en="Sleep 7 to 9 hours. Keep the same bedtime and rise time each day.",
            zh="每晚睡 7–9 小时，保持固定的作息时间。",
        ),
    ),
    Indicator(
        key="sleep_quality",
        dimension="sleep",
        label=LocalizedText(en="Sleep quality", zh="睡眠质量"),
        unit="/5",
        read_value=lambda metrics: metrics.sleep_quality,
        score_points=((1, 0), (2, 40), (3, 70), (4, 90), (5, 100)),
        advice=LocalizedText(
            en="Avoid screens, caffeine and heavy meals before bed. Keep the bedroom dark.",
            zh="睡前避免屏幕、咖啡因和大餐，保持卧室黑暗凉爽。",
        ),
    ),
    Indicator(
        key="exercise",
        dimension="activity",
        label=LocalizedText(en="Moderate exercise per week", zh="每周中等强度运动"),
        unit="min",
        read_value=lambda metrics: metrics.exercise_minutes_per_week,
        score_points=((0, 20), (75, 60), (150, 100)),
        advice=LocalizedText(
            en="Do at least 150 minutes of moderate exercise each week.",
            zh="每周至少进行 150 分钟中等强度运动。",
        ),
    ),
    Indicator(
        key="sedentary_time",
        dimension="activity",
        label=LocalizedText(en="Sitting per day", zh="每天久坐"),
        unit="h",
        read_value=lambda metrics: metrics.sedentary_hours_per_day,
        score_points=((4, 100), (6, 85), (8, 60), (10, 40), (14, 0)),
        advice=LocalizedText(
            en="Stand up and move for a few minutes each hour.",
            zh="每坐一小时起身活动几分钟。",
        ),
    ),
    Indicator(
        key="stress",
        dimension="mind",
        label=LocalizedText(en="Stress", zh="压力"),
        unit="/5",
        read_value=lambda metrics: metrics.stress_level,
        score_points=((1, 100), (2, 85), (3, 65), (4, 40), (5, 10)),
        advice=LocalizedText(
            en="Plan rest, exercise and time with other people. Get help if the stress continues.",
            zh="安排休息、运动和社交。压力持续时请寻求帮助。",
        ),
    ),
    Indicator(
        key="fatigue",
        dimension="mind",
        label=LocalizedText(en="Daytime fatigue", zh="白天疲劳"),
        unit="/5",
        read_value=lambda metrics: metrics.fatigue_level,
        score_points=((1, 100), (2, 85), (3, 65), (4, 40), (5, 10)),
        advice=LocalizedText(
            en="Fatigue that continues with enough sleep is a typical sub-health sign. "
            "See a doctor if it lasts for weeks.",
            zh="睡够仍然疲劳是典型的亚健康信号，持续数周请就医。",
        ),
    ),
    Indicator(
        key="smoking",
        dimension="lifestyle",
        label=LocalizedText(en="Cigarettes per day", zh="每天吸烟"),
        unit="",
        read_value=lambda metrics: metrics.cigarettes_per_day,
        score_points=((0, 100), (1, 50), (10, 20), (20, 0)),
        advice=LocalizedText(
            en="Stop smoking. No amount is safe.", zh="请戒烟，吸烟没有安全剂量。"
        ),
    ),
    Indicator(
        key="alcohol",
        dimension="lifestyle",
        label=LocalizedText(en="Alcoholic drinks per week", zh="每周饮酒"),
        unit="",
        read_value=lambda metrics: metrics.alcohol_drinks_per_week,
        score_points=((0, 100), (7, 80), (14, 50), (28, 0)),
        advice=LocalizedText(
            en="Drink less. Keep some days each week without alcohol.",
            zh="减少饮酒，每周留出几天不喝酒。",
        ),
    ),
)


class IndicatorResult(BaseModel):
    key: str
    dimension: str
    label: LocalizedText
    unit: str
    value: float
    score: float
    status: IndicatorStatus
    is_past_clinical_limit: bool
    advice: LocalizedText


class DimensionResult(BaseModel):
    key: str
    label: LocalizedText
    score: float
    weight: float


class Assessment(BaseModel):
    """The scores and the sub-health risk level for one set of metrics.

    `missing_indicators` holds the label of each indicator that has no value.
    The overall score uses only the dimensions that have a value.
    """

    overall_score: float
    risk_level: RiskLevel
    dimensions: list[DimensionResult]
    indicators: list[IndicatorResult]
    missing_indicators: list[LocalizedText]


def _classify_indicator(score: float) -> IndicatorStatus:
    if score >= GOOD_SCORE:
        return IndicatorStatus.GOOD
    if score >= WATCH_SCORE:
        return IndicatorStatus.WATCH
    return IndicatorStatus.RISK


def _classify_risk(
    overall_score: float, weakest_dimension_score: float, has_clinical_alert: bool
) -> RiskLevel:
    if has_clinical_alert:
        return RiskLevel.SEE_DOCTOR
    if overall_score >= HEALTHY_SCORE and weakest_dimension_score >= HEALTHY_DIMENSION_SCORE:
        return RiskLevel.HEALTHY
    if overall_score >= MILD_RISK_SCORE and weakest_dimension_score >= MILD_RISK_DIMENSION_SCORE:
        return RiskLevel.MILD_RISK
    return RiskLevel.SUB_HEALTH


def assess_health(metrics: HealthMetrics) -> Assessment:
    """Score `metrics` and return the sub-health risk assessment."""
    indicator_results: list[IndicatorResult] = []
    missing_indicators: list[LocalizedText] = []
    for indicator in INDICATORS:
        value = indicator.read_value(metrics)
        if value is None:
            logger.info("indicator %s has no value and is not scored", indicator.key)
            missing_indicators.append(indicator.label)
            continue
        score = indicator.score(value)
        indicator_results.append(
            IndicatorResult(
                key=indicator.key,
                dimension=indicator.dimension,
                label=indicator.label,
                unit=indicator.unit,
                value=round(value, 2),
                score=round(score, 1),
                status=_classify_indicator(score),
                is_past_clinical_limit=indicator.is_past_clinical_limit(value),
                advice=indicator.advice,
            )
        )

    dimension_results: list[DimensionResult] = []
    for dimension, weight in DIMENSION_WEIGHTS.items():
        scores = [result.score for result in indicator_results if result.dimension == dimension]
        if not scores:
            logger.info("dimension %s has no indicator value and is not scored", dimension)
            continue
        dimension_results.append(
            DimensionResult(
                key=dimension,
                label=DIMENSION_LABELS[dimension],
                score=round(sum(scores) / len(scores), 1),
                weight=weight,
            )
        )

    # The required metrics always give a value to several dimensions: the weight sum is not 0.
    scored_weight = sum(result.weight for result in dimension_results)
    weighted_score = sum(result.score * result.weight for result in dimension_results)
    overall_score = weighted_score / scored_weight
    weakest_dimension_score = min(result.score for result in dimension_results)
    has_clinical_alert = any(result.is_past_clinical_limit for result in indicator_results)
    risk_level = _classify_risk(overall_score, weakest_dimension_score, has_clinical_alert)
    # The log holds counts only: a score is a health value and stays out of the log.
    logger.info(
        "assessed %d indicators in %d dimensions; %d indicators have no value",
        len(indicator_results),
        len(dimension_results),
        len(missing_indicators),
    )
    return Assessment(
        overall_score=round(overall_score, 1),
        risk_level=risk_level,
        dimensions=dimension_results,
        indicators=indicator_results,
        missing_indicators=missing_indicators,
    )

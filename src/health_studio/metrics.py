"""The health metrics that a person enters.

`HealthMetrics` is the one schema for the input form, the API body and the
stored record. The browser builds its form from the JSON schema of this model,
so a label, a unit or a limit is written only here.
"""

from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


def _form_field(group: str, label_zh: str, unit: str = "", unit_zh: str = "") -> dict[str, Any]:
    """Return the JSON schema extras that the browser form reads for one field."""
    return {"group": group, "title_zh": label_zh, "unit": unit, "unit_zh": unit_zh or unit}


class HealthMetrics(BaseModel):
    """One set of health metrics for one adult.

    The measured values that need a device (waist, blood pressure, heart rate,
    glucose) are optional. The assessment reports each one that is missing.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    # The score bands are adult bands, so the model refuses a person under 18.
    age: Annotated[
        int,
        Field(
            ge=18, le=120, title="Age", json_schema_extra=_form_field("body", "年龄", "years", "岁")
        ),
    ]
    height_cm: Annotated[
        float,
        Field(ge=100, le=250, title="Height", json_schema_extra=_form_field("body", "身高", "cm")),
    ]
    weight_kg: Annotated[
        float,
        Field(ge=25, le=300, title="Weight", json_schema_extra=_form_field("body", "体重", "kg")),
    ]
    waist_cm: Annotated[
        float | None,
        Field(ge=40, le=200, title="Waist", json_schema_extra=_form_field("body", "腰围", "cm")),
    ] = None

    systolic_mmhg: Annotated[
        float | None,
        Field(
            ge=60,
            le=260,
            title="Systolic blood pressure",
            json_schema_extra=_form_field("vitals", "收缩压（高压）", "mmHg"),
        ),
    ] = None
    diastolic_mmhg: Annotated[
        float | None,
        Field(
            ge=30,
            le=160,
            title="Diastolic blood pressure",
            json_schema_extra=_form_field("vitals", "舒张压（低压）", "mmHg"),
        ),
    ] = None
    resting_heart_rate_bpm: Annotated[
        float | None,
        Field(
            ge=25,
            le=220,
            title="Resting heart rate",
            json_schema_extra=_form_field("vitals", "静息心率", "bpm", "次/分"),
        ),
    ] = None
    fasting_glucose_mmol_per_l: Annotated[
        float | None,
        Field(
            ge=1,
            le=35,
            title="Fasting blood glucose",
            json_schema_extra=_form_field("vitals", "空腹血糖", "mmol/L"),
        ),
    ] = None

    sleep_hours: Annotated[
        float,
        Field(
            ge=0,
            le=24,
            title="Sleep per night",
            json_schema_extra=_form_field("sleep", "每晚睡眠", "hours", "小时"),
        ),
    ]
    sleep_quality: Annotated[
        int,
        Field(
            ge=1,
            le=5,
            title="Sleep quality (1 poor, 5 excellent)",
            json_schema_extra=_form_field("sleep", "睡眠质量（1 很差，5 很好）"),
        ),
    ]

    exercise_minutes_per_week: Annotated[
        float,
        Field(
            ge=0,
            le=3000,
            title="Moderate exercise per week",
            json_schema_extra=_form_field("activity", "每周中等强度运动", "minutes", "分钟"),
        ),
    ]
    sedentary_hours_per_day: Annotated[
        float,
        Field(
            ge=0,
            le=24,
            title="Sitting per day",
            json_schema_extra=_form_field("activity", "每天久坐", "hours", "小时"),
        ),
    ]

    stress_level: Annotated[
        int,
        Field(
            ge=1,
            le=5,
            title="Stress (1 none, 5 severe)",
            json_schema_extra=_form_field("mind", "压力（1 无，5 很大）"),
        ),
    ]
    fatigue_level: Annotated[
        int,
        Field(
            ge=1,
            le=5,
            title="Daytime fatigue (1 none, 5 severe)",
            json_schema_extra=_form_field("mind", "白天疲劳（1 无，5 很重）"),
        ),
    ]

    cigarettes_per_day: Annotated[
        float,
        Field(
            ge=0,
            le=100,
            title="Cigarettes per day",
            json_schema_extra=_form_field("lifestyle", "每天吸烟", "cigarettes", "支"),
        ),
    ]
    alcohol_drinks_per_week: Annotated[
        float,
        Field(
            ge=0,
            le=200,
            title="Alcoholic drinks per week",
            json_schema_extra=_form_field("lifestyle", "每周饮酒", "standard drinks", "标准杯"),
        ),
    ]

    @model_validator(mode="after")
    def _check_blood_pressure_pair(self) -> "HealthMetrics":
        """Refuse half a blood pressure reading, or a systolic value that is not the higher one."""
        broken_rules: list[str] = []
        systolic, diastolic = self.systolic_mmhg, self.diastolic_mmhg
        if (systolic is None) != (diastolic is None):
            broken_rules.append(
                "systolic_mmhg and diastolic_mmhg: give both values or neither "
                f"(systolic_mmhg={systolic}, diastolic_mmhg={diastolic})"
            )
        elif systolic is not None and diastolic is not None and systolic <= diastolic:
            broken_rules.append(
                f"systolic_mmhg ({systolic}) must be higher than diastolic_mmhg ({diastolic})"
            )
        if broken_rules:
            raise ValueError("; ".join(broken_rules))
        return self

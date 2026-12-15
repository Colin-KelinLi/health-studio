# Health scoring

Read this before you add or change an indicator, a score curve, a weight, a
risk level or advice text. The code is `src/health_studio/scoring.py`.

## The model

| Step | Rule |
| --- | --- |
| Indicator | Reads one value from `HealthMetrics`. A piecewise-linear curve (`score_points`) gives a score from 0 to 100. |
| Status | `good` at 85 or more, `watch` at 60 or more, `risk` below 60. |
| Dimension | The mean of its indicators that have a value. |
| Overall score | The weighted mean of the dimensions that have a value (`DIMENSION_WEIGHTS`, sum 1). |
| Risk level | `healthy`: overall 85 or more and each dimension 70 or more. `mild_risk`: overall 70 or more and each dimension 50 or more. `sub_health`: all other cases. |
| Clinical limit | A value past `alert_below` or `alert_at_or_above` gives `see_doctor`. This overrides the score. |

A missing optional value is never scored as 0 and never as "good". The
assessment lists it in `missing_indicators`.

## Sources of the thresholds

| Indicator | Good range | Clinical limit | Source |
| --- | --- | --- | --- |
| BMI | 18.5 to 24.9 kg/m² | below 16, or 30 and above | WHO BMI classification. The curve also drops at 24 and 28, the overweight and obesity limits for Chinese adults. |
| Waist-to-height ratio | below 0.5 | none | NICE obesity guideline |
| Blood pressure | below 120/80 mmHg | 140/90 and above | 2017 ACC/AHA hypertension guideline |
| Resting heart rate | 50 to 70 bpm scores 100 | below 40, or 100 and above | Adult normal range 60 to 100 bpm (AHA) |
| Fasting glucose | 3.9 to 5.5 mmol/L | below 3.9, or 7.0 and above | ADA Standards of Care |
| Sleep | 7 to 9 hours | none | National Sleep Foundation, adults |
| Exercise | 150 minutes per week or more | none | WHO 2020 physical activity guideline |

The scores between the guideline limits are a design choice of this app, not
a published scale. So are the weights, the self-rated scales (sleep quality,
stress, fatigue), and the curves for sitting, smoking and alcohol. No person
with medical training has reviewed them. The bands were written from the
guidelines as the author knew them and were not compared with the source
documents line by line: compare before you rely on a number.

## Rules

1. **Cite the source.** A new or changed threshold names its guideline in the
   table above, in the same change. If you cannot read the guideline, say so.
2. **One indicator, one entry.** An indicator is one `Indicator` in
   `INDICATORS`: its curve, its limits, its labels and its advice. The browser
   holds no threshold and no indicator text.
3. **A clinical limit reads the measured value.** It is never derived from the
   score.
4. **No diagnosis.** Advice says what to do and when to see a doctor. It never
   names a disease that the person "has".
5. **Adults only.** The bands are adult bands. `HealthMetrics` refuses an age
   below 18. A band that depends on age, sex or pregnancy needs its input in
   `HealthMetrics` first.
6. **Each curve change has a test.** The test gives the metric values and the
   level or score that a person sees.
7. **Both languages.** Each label and advice text has `en` and `zh`.

"""The HTTP server: the browser page and the JSON API behind it."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from health_studio.history import MetricsRecord, append_record, read_records
from health_studio.metrics import HealthMetrics
from health_studio.scoring import Assessment, assess_health

STATIC_DIR = Path(__file__).parent / "static"


class AssessedRecord(BaseModel):
    recorded_at: datetime
    metrics: HealthMetrics
    assessment: Assessment


def _assess_record(record: MetricsRecord) -> AssessedRecord:
    return AssessedRecord(
        recorded_at=record.recorded_at,
        metrics=record.metrics,
        assessment=assess_health(record.metrics),
    )


def create_app(history_path: Path) -> FastAPI:
    """Return the app that stores its history in the file `history_path`."""
    app = FastAPI(title="Health Studio")

    @app.get("/api/metrics-schema")
    def get_metrics_schema() -> dict[str, Any]:
        """Return the JSON schema of `HealthMetrics`. The browser builds the form from it."""
        return HealthMetrics.model_json_schema()

    @app.post("/api/assessments")
    def create_assessment(metrics: HealthMetrics) -> AssessedRecord:
        """Store `metrics` in the history and return them with their assessment."""
        record = MetricsRecord(recorded_at=datetime.now(UTC), metrics=metrics)
        append_record(history_path, record)
        return _assess_record(record)

    @app.get("/api/assessments")
    def list_assessments() -> list[AssessedRecord]:
        """Return each stored record with its assessment, oldest first."""
        return [_assess_record(record) for record in read_records(history_path)]

    # The mount is last so that the API routes take precedence over the static files.
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app

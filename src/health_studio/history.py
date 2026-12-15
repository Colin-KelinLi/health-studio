"""The stored history of the metrics that a person entered.

The history is one JSON Lines file. Each line is one `MetricsRecord`. The file
holds only the entered metrics and the time; the assessment is computed again
on each read, so a change of the score rules applies to the old records too.
"""

import logging
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel

from health_studio.metrics import HealthMetrics

logger = logging.getLogger(__name__)


class MetricsRecord(BaseModel):
    recorded_at: datetime
    metrics: HealthMetrics


def append_record(history_path: Path, record: MetricsRecord) -> None:
    """Add `record` as the last line of the history file. Create the file if it is absent."""
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a", encoding="utf-8") as history_file:
        history_file.write(record.model_dump_json() + "\n")
    logger.info("appended the record of %s to %s", record.recorded_at.isoformat(), history_path)


def read_records(history_path: Path) -> list[MetricsRecord]:
    """Return all records, oldest first. An absent file is an empty history.

    Raises `pydantic.ValidationError` for a line that is not a valid record.
    """
    if not history_path.exists():
        return []
    with history_path.open(encoding="utf-8") as history_file:
        records = [MetricsRecord.model_validate_json(line) for line in history_file if line.strip()]
    logger.info("read %d records from %s", len(records), history_path)
    return records

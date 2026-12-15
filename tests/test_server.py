import pytest
from fastapi.testclient import TestClient
from test_scoring import HEALTHY_VALUES

from health_studio.server import create_app


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path / "history.jsonl"))


def test_the_page_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Health Studio" in response.text


def test_a_posted_assessment_is_returned_and_is_in_the_history(client):
    posted = client.post("/api/assessments", json=HEALTHY_VALUES)

    assert posted.status_code == 200
    assert posted.json()["assessment"]["risk_level"] == "healthy"
    history = client.get("/api/assessments").json()
    assert [record["metrics"]["weight_kg"] for record in history] == [68]
    assert history[0]["assessment"]["overall_score"] == 100


def test_the_history_is_kept_when_the_server_starts_again(tmp_path):
    TestClient(create_app(tmp_path / "history.jsonl")).post("/api/assessments", json=HEALTHY_VALUES)

    history = TestClient(create_app(tmp_path / "history.jsonl")).get("/api/assessments").json()

    assert len(history) == 1


def test_metrics_out_of_range_are_refused_and_not_stored(client):
    response = client.post("/api/assessments", json=HEALTHY_VALUES | {"sleep_hours": 30})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "sleep_hours"]
    assert client.get("/api/assessments").json() == []


def test_the_schema_gives_the_form_its_labels_and_limits(client):
    properties = client.get("/api/metrics-schema").json()["properties"]

    assert properties["height_cm"]["title_zh"] == "身高"
    assert properties["height_cm"]["unit"] == "cm"
    assert properties["sleep_quality"]["maximum"] == 5

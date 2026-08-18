import importlib
import os
from unittest.mock import MagicMock

os.environ.setdefault("OPENAI_API_KEY", "sk-test-dummy")
os.environ.setdefault("API_TOKEN", "test-token")

import pytest
from fastapi.testclient import TestClient

import main

AUTH_HEADERS = {"Authorization": "Bearer test-token"}


@pytest.fixture
def client():
    main.limiter.reset()
    return TestClient(main.app)


def test_rejects_missing_bearer_token(client):
    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
    )
    assert response.status_code == 401


def test_rejects_wrong_bearer_token(client):
    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert response.status_code == 401


def test_rejects_invalid_property_type(client):
    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "condo", "contractText": "some contract text"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 422


def test_rejects_missing_text_and_file(client):
    response = client.post(
        "/api/analyze-contract", data={"propertyType": "hdb"}, headers=AUTH_HEADERS
    )
    assert response.status_code == 400


def test_returns_parsed_analysis_on_success(client, monkeypatch):
    # The model no longer returns a score; nothing found means nothing deducted.
    fake_result = main.LlmAnalysis(summary="Looks fine.", findings=[])
    fake_response = MagicMock(output_parsed=fake_result)
    monkeypatch.setattr(main.client.responses, "parse", MagicMock(return_value=fake_response))

    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["score"] == 100


def test_reports_failure_without_a_score_when_openai_call_fails(client, monkeypatch):
    # Was a 502. A blank page mid-demo costs more than a labelled partial result,
    # and the label is what keeps it from reading as a clean bill of health.
    monkeypatch.setattr(
        main.client.responses, "parse", MagicMock(side_effect=RuntimeError("boom"))
    )

    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["analysisFailed"] is True
    assert response.json()["score"] is None


def test_rate_limit_blocks_excess_requests(monkeypatch):
    # The rate limit string is baked into the route decorator at import time, so a
    # tighter limit needs the module reloaded with the env var already set.
    monkeypatch.setenv("ANALYZE_RATE_LIMIT", "2/minute")
    limited_main = importlib.reload(main)
    try:
        fake_result = limited_main.LlmAnalysis(summary="Looks fine.", findings=[])
        fake_response = MagicMock(output_parsed=fake_result)
        monkeypatch.setattr(limited_main.client.responses, "parse", MagicMock(return_value=fake_response))

        test_client = TestClient(limited_main.app)
        payload = {"propertyType": "hdb", "contractText": "some contract text"}
        statuses = [
            test_client.post("/api/analyze-contract", data=payload, headers=AUTH_HEADERS).status_code
            for _ in range(4)
        ]

        assert statuses.count(429) >= 1
    finally:
        monkeypatch.delenv("ANALYZE_RATE_LIMIT", raising=False)
        importlib.reload(main)

import importlib
import os
from unittest.mock import MagicMock

os.environ.setdefault("OPENAI_API_KEY", "sk-test-dummy")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

import pytest
from fastapi.testclient import TestClient

import main

AUTH_HEADERS = {"Authorization": "Bearer fake-google-id-token"}


@pytest.fixture
def client():
    main.limiter.reset()
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def mock_google_verify(monkeypatch):
    """Every bearer token verifies as a valid Google ID token for student@example.com
    by default, so tests don't need real Google network calls. Tests that need to
    simulate a rejected token override `.side_effect` on the returned mock.
    """
    verify = MagicMock(return_value={"email": "student@example.com", "sub": "1234567890"})
    monkeypatch.setattr(main.google_id_token, "verify_oauth2_token", verify)
    return verify


def test_rejects_missing_bearer_token(client):
    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
    )
    assert response.status_code == 401


def test_rejects_invalid_google_token(client, mock_google_verify):
    mock_google_verify.side_effect = ValueError("Token expired")
    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
        headers=AUTH_HEADERS,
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


def test_uploaded_file_sends_ocr_text_and_page_images(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "process_upload",
        MagicMock(return_value=("OCR'd contract text", ["data:image/png;base64,AAAA"])),
    )

    fake_result = main.AnalysisResult(score=40, summary="Looks fine.", findings=[])
    fake_response = MagicMock(output_parsed=fake_result)
    parse_mock = MagicMock(return_value=fake_response)
    monkeypatch.setattr(main.client.responses, "parse", parse_mock)

    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb"},
        files={"file": ("contract.pdf", b"%PDF-1.4 fake", "application/pdf")},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    sent_content = parse_mock.call_args.kwargs["input"][0]["content"]
    assert "OCR'd contract text" in sent_content[1]["text"]
    assert sent_content[2] == {
        "type": "input_image",
        "image_url": "data:image/png;base64,AAAA",
        "detail": "high",
    }


def test_file_upload_runs_self_correction_pass(client, monkeypatch):
    """The corrected answer is the one that reaches the caller, not the draft.

    Observed through the findings rather than the score, because the model no
    longer returns a score — the backend derives it. The draft and the correction
    therefore have to differ in what they found for the difference to be visible.
    """
    monkeypatch.setattr(
        main,
        "process_upload",
        MagicMock(return_value=("Tenant shall pay the viewing fee before viewing.", ["data:image/png;base64,AAAA"])),
    )

    def finding(title):
        return main.Finding(
            id="ai-0",
            severity="high",
            title=title,
            suspiciousText="",
            evidence="…",
            suggestion="…",
            templateReference=None,
        )

    draft = main.LlmAnalysis(summary="draft", findings=[finding("a"), finding("b"), finding("c")])
    corrected = main.LlmAnalysis(summary="corrected", findings=[finding("a")])
    parse_mock = MagicMock(
        side_effect=[MagicMock(output_parsed=draft), MagicMock(output_parsed=corrected)]
    )
    monkeypatch.setattr(main.client.responses, "parse", parse_mock)

    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb"},
        files={"file": ("contract.pdf", b"%PDF-1.4 fake", "application/pdf")},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["summary"] == "corrected"
    # One high finding survives the correction, so 100 - 20. Three would have been 40.
    assert body["score"] == 80
    assert parse_mock.call_count == 2

    second_call_content = parse_mock.call_args_list[1].kwargs["input"][0]["content"]
    assert '"summary":"draft"' in second_call_content[-2]["text"]
    assert second_call_content[-1]["text"] == main.SELF_CORRECTION_PROMPT


def test_text_only_request_skips_self_correction_pass(client, monkeypatch):
    fake_result = main.AnalysisResult(score=80, summary="Looks fine.", findings=[])
    parse_mock = MagicMock(return_value=MagicMock(output_parsed=fake_result))
    monkeypatch.setattr(main.client.responses, "parse", parse_mock)

    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb", "contractText": "some contract text"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    assert parse_mock.call_count == 1  # no self-correction pass for pasted text


def test_returns_422_when_ocr_extraction_fails(client, monkeypatch):
    monkeypatch.setattr(main, "process_upload", MagicMock(side_effect=ValueError("bad file")))

    response = client.post(
        "/api/analyze-contract",
        data={"propertyType": "hdb"},
        files={"file": ("contract.pdf", b"%PDF-1.4 fake", "application/pdf")},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 422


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

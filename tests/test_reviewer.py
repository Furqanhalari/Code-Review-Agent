import pytest
from pydantic import ValidationError

from app.schemas import ReviewResultSchema
from app.services.reviewer import _parse_review_json
from fastapi.testclient import TestClient

from app.main import app


def test_validate_review_schema():
    data = {
        "summary": "Looks mostly good with a few minor issues.",
        "issues": [
            {
                "file_path": "app/main.py",
                "line_number": 42,
                "severity": "medium",
                "category": "bug",
                "issue": "Missing null check",
                "suggestion": "Add an explicit guard before dereferencing.",
            }
        ],
    }
    result = ReviewResultSchema.model_validate(data)
    assert result.summary.startswith("Looks mostly")
    assert len(result.issues) == 1
    assert result.issues[0].severity == "medium"


def test_reject_invalid_review_schema():
    with pytest.raises(ValidationError):
        ReviewResultSchema.model_validate(
            {"summary": "ok", "issues": [{"severity": "critical"}]}
        )


def test_parse_review_json_with_markdown_fence():
    raw = """```json
{"summary": "All good", "issues": []}
```"""
    result = _parse_review_json(raw)
    assert result.summary == "All good"
    assert result.issues == []


def test_health_route_works():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert isinstance(body["timestamp"], float)

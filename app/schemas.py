from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


Severity = Literal["low", "medium", "high"]
Category = Literal[
    "bug", "security", "performance", "style", "maintainability", "other"
]


class ReviewIssueSchema(BaseModel):
    file_path: str
    line_number: int | None = None
    severity: Severity
    category: Category
    issue: str
    suggestion: str


class ReviewResultSchema(BaseModel):
    summary: str
    issues: list[ReviewIssueSchema] = Field(default_factory=list)


class ReviewCreateRequest(BaseModel):
    pr_url: str | None = None
    raw_diff: str | None = None


class ReviewIssueResponse(BaseModel):
    id: int
    file_path: str
    line_number: int | None
    severity: str
    category: str
    issue: str
    suggestion: str

    model_config = {"from_attributes": True}


class ReviewResponse(BaseModel):
    id: int
    source_type: str
    source_reference: str
    pr_title: str | None
    summary: str
    created_at: datetime
    issues: list[ReviewIssueResponse]

    model_config = {"from_attributes": True}


class HealthResponse(BaseModel):
    status: str
    timestamp: float

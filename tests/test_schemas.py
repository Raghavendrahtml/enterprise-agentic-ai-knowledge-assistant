import pytest
from pydantic import ValidationError

from app.schemas import DocumentCreate, QueryRequest


def test_document_requires_meaningful_content() -> None:
    with pytest.raises(ValidationError):
        DocumentCreate(title="A", content="too short")


def test_query_request_accepts_question() -> None:
    request = QueryRequest(question="What is the incident response process?")
    assert request.question.startswith("What")

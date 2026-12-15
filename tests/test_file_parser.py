import pytest
from fastapi import HTTPException

from app.services.file_parser import parse_uploaded_document


def test_text_file_is_parsed() -> None:
    content = b"This is a sufficiently long enterprise policy document for ingestion."
    assert parse_uploaded_document("policy.txt", content).startswith("This is")


def test_unsupported_file_is_rejected() -> None:
    with pytest.raises(HTTPException) as error:
        parse_uploaded_document("malware.exe", b"not supported content")
    assert error.value.status_code == 415

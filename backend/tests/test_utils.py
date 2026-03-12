"""Tests for utility functions."""

from app.utils.file_utils import create_zip_from_artifacts
from app.utils.streaming import (
    create_step_start_event,
    create_token_event,
    create_step_complete_event,
    create_generation_complete_event,
    create_error_event,
)


class MockArtifact:
    def __init__(self, filename: str, content: str):
        self.filename = filename
        self.content = content


def test_create_zip_from_artifacts():
    artifacts = [
        MockArtifact("test.py", "print('hello')"),
        MockArtifact("schema.sql", "CREATE TABLE test;"),
    ]
    zip_bytes = create_zip_from_artifacts(artifacts, "Test Pipeline")
    assert isinstance(zip_bytes, bytes)
    assert len(zip_bytes) > 0


def test_create_step_start_event():
    event = create_step_start_event("notebook", "Generating notebook...")
    assert event["event"] == "step_start"
    assert event["step"] == "notebook"


def test_create_token_event():
    event = create_token_event("notebook", "from pyspark")
    assert event["event"] == "token"
    assert event["content"] == "from pyspark"


def test_create_step_complete_event():
    event = create_step_complete_event("notebook", "uuid-123")
    assert event["event"] == "step_complete"
    assert event["artifact_id"] == "uuid-123"


def test_create_generation_complete_event():
    event = create_generation_complete_event("pipeline-uuid", 6)
    assert event["event"] == "generation_complete"
    assert event["artifact_count"] == 6


def test_create_error_event():
    event = create_error_event("Something went wrong")
    assert event["event"] == "error"
    assert event["message"] == "Something went wrong"

"""Tests for the agent service utility functions."""

from app.services.agent_service import _extract_artifacts_from_response, _extract_json_from_response


def test_extract_artifacts_from_response():
    content = '''Here are the artifacts:
<artifact type="notebook" filename="test.py">
print("hello world")
</artifact>

<artifact type="schema" filename="schema.sql">
CREATE TABLE test (id INT);
</artifact>'''

    artifacts = _extract_artifacts_from_response(content)
    assert len(artifacts) == 2
    assert artifacts[0]["type"] == "notebook"
    assert artifacts[0]["filename"] == "test.py"
    assert 'print("hello world")' in artifacts[0]["content"]
    assert artifacts[1]["type"] == "schema"


def test_extract_json_from_response_code_block():
    content = '''Here is the config:
```json
{"pipeline_name": "test", "sources": []}
```'''
    result = _extract_json_from_response(content)
    assert result is not None
    assert result["pipeline_name"] == "test"


def test_extract_json_from_response_plain():
    content = '{"pipeline_name": "test", "sources": []}'
    result = _extract_json_from_response(content)
    assert result is not None
    assert result["pipeline_name"] == "test"


def test_extract_json_from_response_invalid():
    content = "This is just plain text with no JSON"
    result = _extract_json_from_response(content)
    assert result is None

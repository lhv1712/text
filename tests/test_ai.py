from fastapi.testclient import TestClient

from backend.ai.runtime import MockRuntime, get_runtime
from backend.main import app

client = TestClient(app)


def test_get_runtime_returns_mock_when_no_model():
    runtime = get_runtime()
    assert runtime.name == "mock"


def test_generate_returns_benchmark_fields():
    resp = client.post("/ai/generate", json={"prompt": "hello", "max_tokens": 64})
    assert resp.status_code == 200
    data = resp.json()
    assert data["runtime"] == "mock"
    assert data["tokens"] > 0
    assert data["duration_ms"] >= 0
    assert data["tokens_per_sec"] >= 0
    assert "text" in data


def test_generate_json_returns_parsed_dict():
    resp = client.post("/ai/generate-json", json={"prompt": "look around", "max_tokens": 64})
    assert resp.status_code == 200
    data = resp.json()
    assert data["runtime"] == "mock"
    assert isinstance(data["json"], dict)
    assert "intent" in data["json"]


def test_stream_returns_sse_and_done():
    resp = client.post("/ai/stream", json={"prompt": "hello", "max_tokens": 64})
    assert resp.status_code == 200
    body = resp.text
    assert "[DONE]" in body
    assert body.count("data: ") >= 2


def test_mock_runtime_generate_is_valid_json():
    rt = MockRuntime()
    import json
    text = rt.generate("anything", 64)
    parsed = json.loads(text)
    assert parsed["intent"] == "look"
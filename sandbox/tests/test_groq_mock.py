from __future__ import annotations

import json

import httpx
import pytest

from ragbench import generation as genmod
from conftest import FakeTokenizer, make_chunk


def ok_response(views: dict) -> httpx.Response:
    body = {
        "id": "resp-1",
        "model": "mocked",
        "system_fingerprint": "fp1",
        "choices": [
            {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps(views)}}
        ],
        "usage": {"prompt_tokens": 50, "completion_tokens": 60, "total_tokens": 110},
    }
    return httpx.Response(200, json=body)


def scripted_handler(events):
    remaining = list(events)

    def handler(request):
        if not remaining:
            raise AssertionError("no scripted responses left")
        return remaining.pop(0)

    return handler


def make_client(handler, model="mocked-model", api_key="fake-key"):
    transport = httpx.MockTransport(handler)
    return genmod.GroqClient(api_key, model, timeout=10.0, transport=transport)


VALID_VIEWS = {
    "propositions": [{"text": "The drug reduced symptoms.", "support_quote": "The drug reduced symptoms."}],
    "questions": [{"text": "Did the drug reduce symptoms?", "support_quote": "The drug reduced symptoms."}],
}


def test_retry_after_then_success():
    client = make_client(
        scripted_handler(
            [
                httpx.Response(429, headers={"Retry-After": "0"}),
                ok_response(VALID_VIEWS),
            ]
        )
    )
    attempt = client.complete([{"role": "user", "content": "hi"}])
    assert attempt.pending is False
    assert attempt.finish_reason == "stop"
    assert attempt.usage["prompt_tokens"] == 50
    assert attempt.transport_attempts == 2
    assert attempt.rate_limit_waits == [0.0]


def test_retries_then_pending_after_transport_exhaustion():
    client = make_client(
        scripted_handler([httpx.Response(500, text="boom") for _ in range(4)])
    )
    attempt = client.complete([{"role": "user", "content": "hi"}])
    assert attempt.pending is True
    assert attempt.output_data is None
    assert attempt.transport_attempts == 4
    assert len(attempt.transport_errors) == 1


def test_authentication_fails_fast():
    client = make_client(lambda request: httpx.Response(401, text="unauthorized"))
    with pytest.raises(genmod.GroqAuthError):
        client.complete([{"role": "user", "content": "hi"}])


def test_model_not_found_is_actionable():
    client = make_client(lambda request: httpx.Response(404, text="model not found"))
    with pytest.raises(genmod.GroqError, match="not found"):
        client.complete([{"role": "user", "content": "hi"}])


def test_billing_error_fails_fast():
    client = make_client(lambda request: httpx.Response(402, text="insufficient balance"))
    with pytest.raises(genmod.GroqError):
        client.complete([{"role": "user", "content": "hi"}])


def test_long_rate_limit_raises_checkpoint():
    client = make_client(lambda request: httpx.Response(429, headers={"Retry-After": "61"}))
    with pytest.raises(genmod.GroqCheckpointExit) as excinfo:
        client.complete([{"role": "user", "content": "hi"}])
    assert excinfo.value.wait_seconds == 61.0


def test_content_repair_retry_after_malformed_json(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "mocked-model")
    client = make_client(
        scripted_handler(
            [
                httpx.Response(200, json={"choices": [{"finish_reason": "length", "message": {"content": "{not json"}}]}),
                ok_response(VALID_VIEWS),
            ]
        )
    )
    chunk = make_chunk(text="The drug reduced symptoms. It was well tolerated in adults.")
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "key1")
    assert result["status"] == "valid"
    assert len(result["attempts"]) == 2
    assert result["output"]["propositions"] == VALID_VIEWS["propositions"]
    assert result["request_options"]["model"] == "mocked-model"


def test_content_validation_exhaustion_records_invalid():
    client = make_client(
        scripted_handler(
            [
                httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "null"}}]}),
                httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "null"}}]}),
            ]
        )
    )
    chunk = make_chunk(text="The drug reduced symptoms. It was well tolerated in adults.")
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "key2")
    assert result["status"] == "invalid"
    assert len(result["attempts"]) == 2
    assert result["output"] is None


def test_auth_header_uses_bearer_key_without_logging_it():
    seen: list[str] = []

    def handler(request):
        seen.append(request.headers.get("authorization", ""))
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}], "usage": {}})

    client = make_client(handler, api_key="super-secret-key-xyz")
    client.complete([{"role": "user", "content": "x"}])
    assert seen == ["Bearer super-secret-key-xyz"]
    assert "super-secret-key-xyz" not in repr(client)


def schema_400_response(failed_generation) -> httpx.Response:
    return httpx.Response(
        400,
        json={
            "error": {
                "type": "invalid_request_error",
                "message": (
                    "Generated JSON does not match the expected schema. "
                    "See 'failed_generation' for more details. Error: jsonschema: "
                    "'/propositions/1' does not validate with /properties/propositions/items/type: "
                    "expected object, but got string"
                ),
                "failed_generation": json.dumps(failed_generation),
            }
        },
    )


def json_validate_failed_response() -> httpx.Response:
    return httpx.Response(
        400,
        json={
            "error": {
                "type": "invalid_request_error",
                "code": "json_validate_failed",
                "message": "Failed to validate JSON. Please adjust your prompt. See 'failed_generation' for more details.",
                "failed_generation": "",
            }
        },
    )


def test_schema_rejection_feeds_repair_flow():
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("GROQ_MODEL", "mocked-model")
    bad_views = {"propositions": ["not an object"], "questions": []}
    client = make_client(
        scripted_handler([schema_400_response(bad_views), ok_response(VALID_VIEWS)])
    )
    chunk = make_chunk(text="The drug reduced symptoms. It was well tolerated in adults.")
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "schema-key-1")
    assert result["status"] == "valid"
    assert len(result["attempts"]) == 2
    first = result["attempts"][0]
    assert first["finish_reason"] == "schema_error"
    assert first["output_data"]["raw"] == json.dumps(bad_views)
    assert any("Groq strict-schema rejection" in e for e in first["validation_errors"])
    assert result["output"]["propositions"] == VALID_VIEWS["propositions"]


def test_schema_rejection_exhaustion_records_invalid():
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("GROQ_MODEL", "mocked-model")
    bad_views = {"propositions": ["not an object"], "questions": []}
    client = make_client(scripted_handler([schema_400_response(bad_views), schema_400_response(bad_views)]))
    chunk = make_chunk(text="The drug reduced symptoms.")
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "schema-key-2")
    assert result["status"] == "invalid"
    assert len(result["attempts"]) == 1 + genmod.config.GROQ_CONTENT_REPAIR_ATTEMPTS
    assert all(a["finish_reason"] == "schema_error" for a in result["attempts"])


def test_non_schema_400_still_aborts():
    client = make_client(lambda request: httpx.Response(400, text="bad request"))
    with pytest.raises(genmod.GroqError, match="HTTP 400"):
        client.complete([{"role": "user", "content": "hi"}])


def test_json_validate_failed_code_recovers_via_repair():
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("GROQ_MODEL", "mocked-model")
    client = make_client(scripted_handler([json_validate_failed_response(), ok_response(VALID_VIEWS)]))
    chunk = make_chunk(text="The drug reduced symptoms.")
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "schema-key-3")
    assert result["status"] == "valid"
    assert len(result["attempts"]) == 2
    assert result["attempts"][0]["finish_reason"] == "schema_error"
    assert any("Groq strict-schema rejection" in e for e in result["attempts"][0]["validation_errors"])


def test_output_parse_failed_code_recovers_via_repair():
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setenv("GROQ_MODEL", "mocked-model")
    failed = "We need to produce JSON with propositions and questions. We"
    client = make_client(
        scripted_handler(
            [
                httpx.Response(
                    400,
                    json={
                        "error": {
                            "type": "invalid_request_error",
                            "code": "output_parse_failed",
                            "message": "Parsing failed. The model generated output that could not be parsed. Please adjust your prompt. See 'failed_generation' for more details.",
                            "failed_generation": failed,
                        }
                    },
                ),
                ok_response(VALID_VIEWS),
            ]
        )
    )
    chunk = make_chunk(text="The drug reduced symptoms.")
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "schema-key-4")
    assert result["status"] == "valid"
    assert len(result["attempts"]) == 2
    assert result["attempts"][0]["output_data"]["raw"] == failed
    assert any("Groq strict-schema rejection" in e for e in result["attempts"][0]["validation_errors"])


def test_bounded_repair_no_infinite_loop():
    client = make_client(
        scripted_handler(
            [
                httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "null"}}]}),
                httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": "null"}}]}),
            ]
        )
    )
    from conftest import FakeTokenizer

    chunk = make_chunk()
    result = genmod.generate_for_chunk(client, chunk, FakeTokenizer(), "key3")
    assert result["status"] == "invalid"
    assert len(result["attempts"]) == 1 + genmod.config.GROQ_CONTENT_REPAIR_ATTEMPTS
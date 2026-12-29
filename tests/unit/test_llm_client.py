"""The Gemini call, with the network replaced."""

import json

import httpx
import pytest

from backend.extraction import llm_client
from tests.unit.test_extract_route import EMPTY_RX


def reply(status=200, content=None, state="completed"):
    step = {"type": "model_output", "content": [{"type": "text", "text": content or ""}]}
    body = {"status": state, "steps": [{"type": "thought"}, step]}
    return lambda *args, **kwargs: httpx.Response(status, json=body)


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")


def test_good_reply_becomes_a_prescription(monkeypatch):
    monkeypatch.setattr(httpx, "post", reply(content=EMPTY_RX.model_dump_json()))
    assert llm_client.read_prescription("prompt", "[0]Dolo", "model") == EMPTY_RX


@pytest.mark.parametrize(
    "fake, message",
    [
        (reply(status=429), "limit is reached"),
        (reply(status=403), "rejected"),
        (reply(content="{}", state="incomplete"), "no usable reply"),
        (reply(content='{"meds": []}'), "incomplete"),
    ],
)
def test_bad_replies_raise_readable_errors(monkeypatch, fake, message):
    monkeypatch.setattr(httpx, "post", fake)
    with pytest.raises(llm_client.LLMError, match=message):
        llm_client.read_prescription("prompt", "[0]Dolo", "model")


def test_busy_service_is_tried_once_more(monkeypatch):
    replies = [reply(status=503)(), reply(content=EMPTY_RX.model_dump_json())()]
    monkeypatch.setattr(httpx, "post", lambda *a, **k: replies.pop(0))
    monkeypatch.setattr("time.sleep", lambda _: None)
    assert llm_client.read_prescription("prompt", "[0]Dolo", "model") == EMPTY_RX
    assert replies == []


def test_missing_key_does_not_call_the_service(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("called"))
    with pytest.raises(llm_client.LLMError, match="No AI key"):
        llm_client.read_prescription("prompt", "[0]Dolo", "model")


def test_schema_is_self_contained():
    text = json.dumps(llm_client.rx_schema())
    assert "$ref" not in text and "$defs" not in text

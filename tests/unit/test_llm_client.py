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
    monkeypatch.setattr("time.sleep", lambda _: None)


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


def in_turn(monkeypatch, *answers):
    """Each call takes the next answer. An exception is raised, a reply returned."""
    left = list(answers)

    def post(*args, **kwargs):
        answer = left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(httpx, "post", post)
    return left


def test_busy_slow_and_broken_replies_are_tried_again(monkeypatch):
    good = reply(content=EMPTY_RX.model_dump_json())()
    for bad in (reply(status=503)(), httpx.ReadTimeout("slow"), reply(content="{}", state="incomplete")()):
        left = in_turn(monkeypatch, bad, bad, good)
        assert llm_client.read_prescription("prompt", "[0]Dolo", "model") == EMPTY_RX
        assert left == []


def test_it_gives_up_after_three_attempts(monkeypatch):
    left = in_turn(monkeypatch, *[reply(status=503)() for _ in range(4)])
    with pytest.raises(llm_client.LLMError, match="busy"):
        llm_client.read_prescription("prompt", "[0]Dolo", "model")
    assert len(left) == 1


def test_a_used_up_limit_is_not_tried_again(monkeypatch):
    left = in_turn(monkeypatch, reply(status=429)(), reply(status=429)())
    with pytest.raises(llm_client.LLMError, match="limit"):
        llm_client.read_prescription("prompt", "[0]Dolo", "model")
    assert len(left) == 1


def test_missing_key_does_not_call_the_service(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("called"))
    with pytest.raises(llm_client.LLMError, match="No AI key"):
        llm_client.read_prescription("prompt", "[0]Dolo", "model")


def test_schema_is_self_contained():
    text = json.dumps(llm_client.rx_schema())
    assert "$ref" not in text and "$defs" not in text

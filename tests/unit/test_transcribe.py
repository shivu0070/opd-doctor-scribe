"""The speech route, with Sarvam replaced."""

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")


def send(audio=b"sound", content_type="audio/webm;codecs=opus"):
    return client.post("/api/transcribe", content=audio, headers={"Content-Type": content_type})


def fake(monkeypatch, *replies):
    calls = list(replies)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: calls.pop(0))
    return calls


def test_words_keep_their_times_and_stay_single_words(monkeypatch):
    words = [{"text": "Dolo 650", "start": 0.1, "end": 0.9}, {"text": " ", "start": 1, "end": 1.1}]
    fake(monkeypatch, httpx.Response(200, json={"transcript": "Dolo 650", "words": words}))
    assert send().json() == {"words": [{"text": "Dolo650", "start": 0.1, "end": 0.9}]}


def test_silence_gives_no_words(monkeypatch):
    fake(monkeypatch, httpx.Response(200, json={"transcript": "", "words": []}))
    assert send().json() == {"words": []}


def test_a_server_error_is_retried_once(monkeypatch):
    calls = fake(monkeypatch, httpx.Response(503), httpx.Response(503))
    response = send()
    assert response.status_code == 502 and calls == []


def test_only_audio_of_a_sensible_size_is_accepted():
    assert send(content_type="text/plain").status_code == 415
    assert send(audio=b"").status_code == 400
    assert send(audio=b"x" * 4_000_001).status_code == 413

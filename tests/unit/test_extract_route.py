"""The route, with the LLM replaced so no key or network is needed."""

import pytest
from fastapi.testclient import TestClient

from backend.extraction import llm_client
from backend.main import app
from backend.models.prescription import Rx

client = TestClient(app)

EMPTY_RX = Rx(
    usual_at=[], usual_id=None, patient_age_at=[], patient_age_years=None,
    vitals=[], allergies=[], complaints=[], diagnosis=[], meds=[], tests=[],
    advice=[], follow_up_at=[], follow_up_days=None, unclear_at=[],
)


def test_model_receives_numbered_words(monkeypatch):
    seen = []

    def fake(prompt, transcript, model):
        seen.append(transcript)
        return EMPTY_RX

    monkeypatch.setattr(llm_client, "read_prescription", fake)
    response = client.post("/api/extract", json={"text": "Dolo 650"})

    assert response.status_code == 200
    assert response.json()["words"] == ["Dolo", "650"]
    assert seen == ["[0]Dolo [1]650"] * 2  # both readers get the same input


def test_silence_does_not_call_the_model(monkeypatch):
    monkeypatch.setattr(llm_client, "read_prescription", lambda *_: pytest.fail("called"))
    response = client.post("/api/extract", json={"text": "   "})
    assert response.json() == {"words": [], "rx": None, "flags": [], "unused_words": [], "usual": None, "usual_missing": False, "assumed_dose": [], "reading_flags": []}


def test_when_both_readings_fail_the_doctor_gets_a_blank_draft(monkeypatch):
    def fail(*_):
        raise llm_client.LLMError("The AI service took too long.")

    monkeypatch.setattr(llm_client, "read_prescription", fail)
    response = client.post("/api/extract", json={"text": "Dolo"})
    body = response.json()
    assert response.status_code == 200 and body["words"] == ["Dolo"]
    assert body["rx"]["meds"] == []
    assert "took too long" in body["reading_flags"][0]["message"]


def test_very_long_text_is_rejected():
    assert client.post("/api/extract", json={"text": "a" * 6001}).status_code == 422

from fastapi.testclient import TestClient

from backend.main import app
from tests.unit.test_extract_route import EMPTY_RX
from tests.unit.test_safety_checks import WORDS, med

client = TestClient(app)


def check(line, edited=()):
    rx = EMPTY_RX.model_copy(update={"meds": [line]})
    body = {"words": WORDS, "rx": rx.model_dump(), "edited": list(edited)}
    return [(f["field"], f["level"]) for f in client.post("/api/check", json=body).json()["flags"]]


def test_a_value_the_doctor_typed_needs_no_evidence():
    typed = med(strength_values=[500])
    assert check(typed) == [("strength", "red")]
    assert check(typed, edited=["0.strength"]) == []


def test_an_edit_does_not_hide_a_missing_value():
    cleared = med(dose_qty=None, dose_unit=None)
    assert check(cleared, edited=["0.dose"]) == [("dose", "red")]


def test_a_line_added_by_the_doctor_still_needs_required_fields():
    added = med(name="", name_at=[], strength_at=[], dose_at=[], freq_at=[], duration_at=[])
    assert check(added, edited=["0.*"]) == [("name", "red")]

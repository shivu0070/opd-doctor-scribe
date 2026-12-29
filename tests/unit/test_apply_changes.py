"""The model is replaced, so these test what code does with its reading."""

from backend.extraction import llm_client
from backend.extraction.extract_prescription import extract_prescription
from backend.models.usual import SavedLine, SavedPrescription
from tests.unit.test_extract_route import EMPTY_RX
from tests.unit.test_safety_checks import med

TEXT = "my usual no syrup paracetamol five days"
#       0  1     2  3     4           5    6

USUAL = SavedPrescription(
    id="u1", name="Viral fever", age_min=12, age_max=60, follow_up_days=3, advice=["Fluids"],
    meds=[
        SavedLine(line_id="a", name="Paracetamol", strength_values=[650], dose_qty=1,
                  times_per_day=3, duration_days=3),
        SavedLine(line_id="b", name="Cough syrup", dose_qty=10, dose_unit="ml", times_per_day=2,
                  duration_days=3),
    ],
)


def said(name_at, name, line_id, **changes):
    """A change entry holding only what was said."""
    empty = dict(
        strength_at=[], strength_values=[], dose_at=[], dose_qty=None, dose_unit=None,
        freq_at=[], times_per_day=None, duration_at=[], duration_days=None,
    )
    return med(name_at=name_at, name=name, usual_line_id=line_id, **{**empty, **changes})


def run(monkeypatch, meds, usual_at=(0, 1), usual_id="u1", age=30, **kwargs):
    rx = EMPTY_RX.model_copy(update={
        "usual_at": list(usual_at), "usual_id": usual_id, "meds": meds,
        "patient_age_years": age, "patient_age_at": [0, 0],
    })
    monkeypatch.setattr(llm_client, "read_prescription", lambda *_: rx)
    return extract_prescription(TEXT, [USUAL], **kwargs)


def today():
    return [
        said([3, 3], "syrup", "b", action="avoid", action_at=[2, 2]),
        said([4, 4], "paracetamol", "a", duration_at=[5, 6], duration_days=5),
    ]


def test_saved_lines_are_copied_and_todays_changes_applied(monkeypatch):
    result = run(monkeypatch, today())
    [line] = result.rx.meds
    assert (line.name, line.strength_values, line.duration_days) == ("Paracetamol", [650], 5)
    assert result.usual.origins[0].changed == ["duration"]
    assert [left.med.name for left in result.usual.left_out] == ["Cough syrup"]
    assert result.rx.follow_up_days == 3 and result.rx.advice[0].text == "Fluids"
    assert [f.message for f in result.flags if f.level == "red"] == []


def test_nothing_is_copied_unless_the_doctor_asked(monkeypatch):
    result = run(monkeypatch, [], usual_at=(), usual_id="u1")
    assert result.usual is None and result.rx.meds == [] and not result.usual_missing


def test_asked_but_unmatched_is_reported(monkeypatch):
    result = run(monkeypatch, [], usual_id=None)
    assert result.usual is None and result.usual_missing


def test_picking_on_screen_applies_it(monkeypatch):
    result = run(monkeypatch, [], usual_at=(), usual_id=None, use_usual_id="u1")
    assert len(result.rx.meds) == 2


def test_age_missing_or_outside_the_range_is_red(monkeypatch):
    for age in (None, 8):
        result = run(monkeypatch, today(), age=age)
        assert [f.field for f in result.flags if f.level == "red"] == ["usual_age"]


def test_a_change_without_words_behind_it_is_red(monkeypatch):
    result = run(monkeypatch, [said([4, 4], "paracetamol", "a", duration_days=9)])
    assert [f.field for f in result.flags if f.level == "red"] == ["duration"]

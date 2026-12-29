"""Planted errors that must turn red."""

from backend.extraction import llm_client
from backend.extraction.extract_prescription import extract_prescription
from backend.medicines.medicine_lookup import find
from backend.models.prescription import Item
from backend.safety_checks.run_all_checks import run_all_checks
from tests.unit.test_extract_route import EMPTY_RX
from tests.unit.test_safety_checks import WORDS, med


def flags(meds, allergies=()):
    rx = EMPTY_RX.model_copy(update={"meds": meds, "allergies": [Item(at=[0, 0], text=a) for a in allergies]})
    return [(f.level, f.field) for f in run_all_checks(WORDS, rx)]


def test_names_are_found_with_strength_or_form_and_never_corrected():
    assert find("Tab. Dolo-650").ingredients == ("paracetamol",)
    assert find("Dollo") is None
    assert ("red", "medicine") in flags([med(name="Dollo")])


def test_an_allergy_matches_a_brand_by_its_group_or_ingredient():
    for allergy in ("penicillin", "amoxicillin"):
        assert ("red", "allergy") in flags([med(name="Augmentin")], [allergy])
    assert ("red", "allergy") in flags([med(name="Combiflam")], ["painkillers"])


def test_an_allergy_we_cannot_read_is_never_passed_as_safe():
    assert ("red", "allergies") in flags([med()], ["पेनिसिलिन"])


def test_the_same_ingredient_twice_is_yellow():
    assert ("yellow", "duplicate") in flags([med(), med(name="Crocin")])


def read(monkeypatch, first, second):
    """Runs with each model giving the medicines listed, or failing if None."""
    def fake(prompt, text, model):
        meds = first if "3.5" in model else second
        if meds is None:
            raise llm_client.LLMError("The AI service is busy.")
        return EMPTY_RX.model_copy(update={"meds": meds})

    monkeypatch.setattr(llm_client, "read_prescription", fake)
    result = extract_prescription(" ".join(WORDS))
    return result, [(f.med_index, f.field) for f in result.reading_flags]


def test_readings_that_agree_raise_nothing(monkeypatch):
    assert read(monkeypatch, [med()], [med()])[1] == []


def test_a_different_value_is_red_on_that_field(monkeypatch):
    assert read(monkeypatch, [med()], [med(times_per_day=3)])[1] == [(0, "frequency")]


def test_a_medicine_only_the_second_found_is_added_and_red(monkeypatch):
    other = med(name="Crocin", name_at=[2, 2])
    result, found = read(monkeypatch, [med()], [med(), other])
    assert [m.name for m in result.rx.meds] == ["Dolo", "Crocin"]
    assert found == [(1, "reading")]


def test_when_either_reading_fails_every_line_needs_confirming(monkeypatch):
    for first, second in (([med()], None), (None, [med()])):
        result, found = read(monkeypatch, first, second)
        assert found == [(0, "reading")] and len(result.rx.meds) == 1


def test_a_different_name_on_the_same_words_is_red(monkeypatch):
    assert read(monkeypatch, [med()], [med(name="Crocin")])[1] == [(0, "name")]


def test_noise_gives_no_draft(monkeypatch):
    assert read(monkeypatch, [], [])[0].rx is None

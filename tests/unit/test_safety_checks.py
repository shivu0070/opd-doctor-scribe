from backend.models.prescription import Med, Rx
from backend.safety_checks.run_all_checks import run_all_checks, unused_words
from tests.unit.test_extract_route import EMPTY_RX

WORDS = "Dolo 650 ek goli din mein do baar paanch din".split()


def med(**changes) -> Med:
    """A complete, correctly supported line for WORDS, with the given changes."""
    values = dict(
        name_at=[0, 0], name="Dolo", action_at=[], action="start", usual_line_id=None,
        strength_at=[1, 1], strength_values=[650], strength_unit=None,
        dose_at=[2, 3], dose_qty=1, dose_unit="goli",
        freq_at=[4, 7], times_per_day=2, every_n_days=None, as_needed=False,
        food_at=[], food=None, duration_at=[8, 9], duration_days=5, other_at=[],
    )
    return Med(**{**values, **changes})


def check(*meds, words=WORDS):
    rx: Rx = EMPTY_RX.model_copy(update={"meds": list(meds)})
    return [(flag.level, flag.message) for flag in run_all_checks(words, rx)]


def test_complete_line_has_no_flags():
    assert check(med()) == []


def test_azithromycin_without_details_is_red_and_nothing_is_filled():
    bare = med(
        name="Azithromycin", strength_at=[], strength_values=[], dose_at=[], dose_qty=None,
        dose_unit=None, freq_at=[], times_per_day=None, duration_at=[], duration_days=None,
    )
    assert check(bare, words="Azithromycin de do".split()) == [
        ("red", "Dose is missing."),
        ("red", "Frequency is missing."),
        ("red", "Strength is missing."),
        ("yellow", "Duration is missing."),
    ]


def test_value_without_evidence_is_red():
    assert check(med(strength_at=[])) == [("red", "The strength was not found in what you said.")]


def test_evidence_outside_the_transcript_is_red():
    assert check(med(dose_at=[2, 40])) == [("red", "The dose points at words that do not exist.")]


def test_strength_must_match_spoken_digits():
    assert check(med(strength_values=[500])) == [
        ("red", 'The strength does not match the words "650".')
    ]


def test_digits_with_a_thousands_comma_match():
    words = ["Metformin", "1,000"]
    line = med(name="Metformin", strength_values=[1000], dose_at=[0, 0], freq_at=[0, 0], duration_at=[0, 0])
    assert check(line, words=words) == []


def test_stopped_medicine_needs_no_dose_but_needs_evidence():
    stopped = med(
        action="stop", strength_at=[], strength_values=[], dose_at=[], dose_qty=None,
        dose_unit=None, freq_at=[], times_per_day=None, duration_at=[], duration_days=None,
    )
    assert check(stopped) == [("red", "The action was not found in what you said.")]


def test_as_needed_medicine_needs_no_frequency():
    assert check(med(freq_at=[], times_per_day=None, as_needed=True)) == []


def test_unused_words_are_reported():
    rx = EMPTY_RX.model_copy(update={"meds": [med(duration_at=[], duration_days=None)]})
    assert unused_words(WORDS, rx) == [8, 9]

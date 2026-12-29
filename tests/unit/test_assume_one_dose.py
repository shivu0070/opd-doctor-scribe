from backend.extraction.assume_one_dose import assume_one_dose
from backend.safety_checks.run_all_checks import run_all_checks
from tests.unit.test_extract_route import EMPTY_RX
from tests.unit.test_safety_checks import WORDS, med


def assume(**changes):
    line = med(**{"dose_at": [], "dose_qty": None, "dose_unit": None, **changes})
    return assume_one_dose(EMPTY_RX.model_copy(update={"meds": [line]}))


def test_a_strength_without_a_dose_becomes_one_with_a_yellow_flag():
    rx, assumed = assume()
    assert rx.meds[0].dose_qty == 1
    flags = run_all_checks(WORDS, rx, assumed=assumed)
    assert [(f.level, f.field) for f in flags] == [("yellow", "dose")]


def test_no_dose_is_assumed_without_a_strength_or_for_liquids():
    for changes in ({"strength_at": [], "strength_values": []}, {"strength_unit": "ml"}, {"action": "stop"}):
        rx, assumed = assume(**changes)
        assert assumed == [] and rx.meds[0].dose_qty is None

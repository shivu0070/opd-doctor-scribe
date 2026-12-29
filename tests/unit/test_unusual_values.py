from backend.models.prescription import Med
from backend.safety_checks.unusual_values import check_medicine_values


def med(**values) -> Med:
    base = dict(
        name_at=[], name="Dolo", action_at=[], action="start", usual_line_id=None,
        strength_at=[], strength_values=[650], strength_unit="mg", dose_at=[], dose_qty=1,
        dose_unit="tablet", freq_at=[], times_per_day=3, every_n_days=None, as_needed=False,
        food_at=[], food=None, duration_at=[], duration_days=3, other_at=[],
    )
    return Med(**{**base, **values})


def reds(**values) -> list[str]:
    return [f.field for f in check_medicine_values(med(**values), 0) if f.level == "red"]


def test_an_ordinary_line_has_no_flag():
    assert check_medicine_values(med(), 0) == []
    assert reds(name="Augmentin", strength_values=[500, 125]) == []
    assert reds(name="Vitamin D3", strength_values=[60000], strength_unit="IU") == []


def test_impossible_and_far_from_usual_values_are_red():
    assert reds(strength_values=[6500]) == ["strength"]
    assert reds(strength_values=[6500], strength_unit="milligram") == ["strength"]
    assert reds(dose_qty=4, times_per_day=6) == ["dose"]
    assert reds(dose_qty=-1) == ["dose"]
    assert reds(times_per_day=0) == ["frequency"]
    assert reds(duration_days=-5) == ["duration"]
    assert reds(name="Dolo 650", strength_values=[500]) == ["strength"]

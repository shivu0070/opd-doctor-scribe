"""A spoken strength with no dose means one unit each time: "500 mg, twice a day".

This is the only value the app fills in without it being said, so it always
carries a yellow flag.
"""

from backend.models.flags import Flag
from backend.models.prescription import Med, Rx

# A liquid measured in "ml" has no "one each time", so it is left blank.
MILLIGRAM_UNITS = {"mg", "mgs", "milligram", "milligrams", "मिलीग्राम"}
SOLID_UNITS = MILLIGRAM_UNITS | {
    None, "", "mcg", "µg", "microgram", "micrograms", "g", "gm", "gram", "grams",
}


def can_assume(med: Med) -> bool:
    unit = med.strength_unit.lower() if med.strength_unit else med.strength_unit
    return (
        med.action in ("start", "continue")
        and med.dose_qty is None
        and med.dose_unit is None
        and bool(med.strength_values)
        and bool(med.strength_at)
        and unit in SOLID_UNITS
        and (med.times_per_day is not None or med.every_n_days is not None or med.as_needed)
    )


def assume_one_dose(rx: Rx) -> tuple[Rx, list[int]]:
    """Returns the prescription and the positions of the medicines that were filled."""
    assumed = [index for index, med in enumerate(rx.meds) if can_assume(med)]
    meds = [
        med.model_copy(update={"dose_qty": 1, "dose_at": []}) if index in assumed else med
        for index, med in enumerate(rx.meds)
    ]
    return rx.model_copy(update={"meds": meds}), assumed


def assumed_flags(assumed: list[int]) -> list[Flag]:
    message = "Dose 1 was assumed, you did not say it."
    return [Flag(level="yellow", message=message, med_index=i, field="dose") for i in assumed]

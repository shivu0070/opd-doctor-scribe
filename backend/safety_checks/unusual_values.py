"""Is a value impossible or far from usual? This is a safety net, not a dosing rule."""

import re

from backend.extraction.assume_one_dose import MILLIGRAM_UNITS
from backend.medicines.medicine_lookup import find
from backend.models.flags import Flag
from backend.models.prescription import Med, Rx

# More tablets or capsules than this in one day is worth a second look.
MOST_UNITS_A_DAY = 8
SOLID_DOSE_UNITS = ("tab", "cap", "goli", "pill")
NAME_NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")


def check_medicine_values(med: Med, index: int) -> list[Flag]:
    def flag(level, field, message):
        return Flag(level=level, message=message, med_index=index, field=field)

    if med.action in ("stop", "avoid"):
        return []

    flags = []
    for field, values in (
        ("strength", med.strength_values),
        ("dose", [med.dose_qty]),
        ("frequency", [med.times_per_day, med.every_n_days]),
        ("duration", [med.duration_days]),
    ):
        if any(value is not None and value <= 0 for value in values):
            flags.append(flag("red", field, f"The {field} must be more than zero."))

    unit = (med.dose_unit or "").lower()
    solid = not unit or unit.startswith(SOLID_DOSE_UNITS)
    if solid and med.dose_qty and med.times_per_day:
        a_day = med.dose_qty * med.times_per_day
        if a_day > MOST_UNITS_A_DAY:
            flags.append(flag("red", "dose", f"That is {a_day:g} a day. Check the dose and frequency."))

    if not med.strength_values or (med.strength_unit or "mg").lower() not in MILLIGRAM_UNITS:
        return flags
    values, total = med.strength_values, sum(med.strength_values)

    in_name = [float(n) for n in NAME_NUMBER.findall(med.name)]
    if in_name and not any(n in values or n == total for n in in_name):
        flags.append(flag("red", "strength", "The strength differs from the number in the name."))

    medicine = find(NAME_NUMBER.sub("", med.name))
    if medicine and medicine.strengths and total not in medicine.strengths:
        if total > 2 * max(medicine.strengths):
            flags.append(flag("red", "strength", f"{total:g} mg is far above the usual strengths."))
        elif not all(value in medicine.strengths for value in values):
            flags.append(flag("yellow", "strength", f"{total:g} mg is not a usual strength."))
    return flags


def check_unusual_values(rx: Rx) -> list[Flag]:
    flags = [flag for index, med in enumerate(rx.meds) for flag in check_medicine_values(med, index)]
    for field, value, label in (
        ("age", rx.patient_age_years, "age"),
        ("follow_up", rx.follow_up_days, "follow-up"),
    ):
        if value is not None and (value < 0 or (field == "follow_up" and value == 0)):
            flags.append(Flag(level="red", message=f"The {label} is not possible.", field=field))
    return flags

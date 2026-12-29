"""Is anything missing from a medicine line?"""

from backend.medicines.medicine_lookup import find
from backend.models.flags import Flag
from backend.models.prescription import Med, Rx


def check_medicine(med: Med, index: int) -> list[Flag]:
    def flag(level, field, message):
        return Flag(level=level, message=message, med_index=index, field=field)

    flags = []
    if not med.name.strip():
        flags.append(flag("red", "name", "Medicine name is missing."))
    if med.action in ("stop", "avoid"):
        return flags

    # "every 1 day" alone does not say how many times in that day.
    no_frequency = med.times_per_day is None and med.every_n_days in (None, 1)
    if med.dose_qty is None:
        flags.append(flag("red", "dose", "Dose is missing."))
    if no_frequency and not med.as_needed:
        flags.append(flag("red", "frequency", "Frequency is missing."))
    # Red when the table shows there is more than one strength to choose from.
    if not med.strength_values:
        medicine = find(med.name)
        level = "red" if medicine and len(medicine.strengths) > 1 else "yellow"
        flags.append(flag(level, "strength", "Strength is missing."))
    if med.duration_days is None:
        flags.append(flag("yellow", "duration", "Duration is missing."))
    return flags


def check_required_fields(rx: Rx) -> list[Flag]:
    return [flag for index, med in enumerate(rx.meds) for flag in check_medicine(med, index)]

"""A saved prescription is only for the age range it was saved with."""

from backend.models.flags import Flag
from backend.models.prescription import Rx
from backend.models.usual import AgeRange


def check_usual_age(rx: Rx, age_range: AgeRange | None) -> list[Flag]:
    if age_range is None:
        return []
    age = rx.patient_age_years
    limits = f'"{age_range.name}" is saved for ages {age_range.age_min} to {age_range.age_max}'
    if age is None:
        message = f"{limits}, and the patient's age is missing."
    elif not age_range.age_min <= age <= age_range.age_max:
        message = f"{limits}, but the patient is {age:g}."
    else:
        return []
    return [Flag(level="red", message=message, field="usual_age")]

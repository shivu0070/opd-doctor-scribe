"""Was each value actually said?"""

import re

from backend.models.flags import Flag
from backend.models.prescription import Med, Rx
from backend.transcription.word_numbering import quote

NUMBER = re.compile(r"\d+(?:\.\d+)?")
THOUSANDS_COMMA = re.compile(r"(?<=\d),(?=\d{3})")


def med_values(med: Med) -> list[tuple[str, list[int], bool]]:
    """(label, evidence positions, whether a value was filled in)"""
    return [
        ("name", med.name_at, bool(med.name.strip())),
        ("action", med.action_at, med.action != "start"),
        ("strength", med.strength_at, bool(med.strength_values) or med.strength_unit is not None),
        ("dose", med.dose_at, med.dose_qty is not None or med.dose_unit is not None),
        ("frequency", med.freq_at, med.times_per_day is not None or med.every_n_days is not None),
        ("food", med.food_at, med.food is not None),
        ("duration", med.duration_at, med.duration_days is not None),
        ("note", med.other_at, False),
    ]


def check_span(
    words: list[str], label: str, at: list[int], filled: bool, field: str, med_index=None
) -> list[Flag]:
    if at and quote(words, at) is None:
        message = f"The {label} points at words that do not exist."
    elif filled and not at:
        message = f"The {label} was not found in what you said."
    else:
        return []
    return [Flag(level="red", message=message, med_index=med_index, field=field)]


def strength_digits_match(words: list[str], med: Med, med_index: int) -> list[Flag]:
    """If the strength was spoken in digits, the value must be one of them."""
    spoken = quote(words, med.strength_at)
    if spoken is None:
        return []
    digits = [float(d) for d in NUMBER.findall(THOUSANDS_COMMA.sub("", spoken))]
    if not digits or all(value in digits for value in med.strength_values):
        return []
    message = f'The strength does not match the words "{spoken}".'
    return [Flag(level="red", message=message, med_index=med_index, field="strength")]


def check_evidence(words: list[str], rx: Rx, edited: frozenset[str] = frozenset()) -> list[Flag]:
    """`edited` names what the doctor typed, such as "0.dose" or "advice". It needs no evidence."""
    flags: list[Flag] = []
    for index, med in enumerate(rx.meds):
        if f"{index}.*" in edited:  # a line the doctor added
            continue
        for label, at, filled in med_values(med):
            if f"{index}.{label}" not in edited:
                flags += check_span(words, label, at, filled, label, index)
        if f"{index}.strength" not in edited:
            flags += strength_digits_match(words, med, index)

    for section, label, items in (
        ("vitals", "vital", rx.vitals),
        ("allergies", "allergy", rx.allergies),
        ("complaints", "complaint", rx.complaints),
        ("diagnosis", "diagnosis", rx.diagnosis),
        ("tests", "test", rx.tests),
        ("advice", "advice", rx.advice),
    ):
        if section not in edited:
            for number, item in enumerate(items):
                if f"{section}.{number}" not in edited:  # copied from a saved prescription
                    flags += check_span(words, f'{label} "{item.text}"', item.at, True, section)

    if "age" not in edited:
        filled = rx.patient_age_years is not None
        flags += check_span(words, "patient age", rx.patient_age_at, filled, "age")
    if "follow_up" not in edited:
        filled = rx.follow_up_days is not None
        flags += check_span(words, "follow-up", rx.follow_up_at, filled, "follow_up")
    return flags

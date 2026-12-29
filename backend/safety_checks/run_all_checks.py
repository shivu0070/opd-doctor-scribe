"""Runs every check. A result with no flags means no problem was found, not that it is correct."""

from backend.extraction.assume_one_dose import assumed_flags
from backend.models.flags import Flag
from backend.models.prescription import Rx
from backend.models.usual import AgeRange
from backend.safety_checks.allergies_and_duplicates import check_allergies, check_duplicates
from backend.safety_checks.evidence import check_evidence, med_values
from backend.safety_checks.medicine_names import check_medicine_names
from backend.safety_checks.required_fields import check_required_fields
from backend.safety_checks.unusual_values import check_unusual_values
from backend.safety_checks.usual_age import check_usual_age


def run_all_checks(
    words: list[str],
    rx: Rx,
    edited: frozenset[str] = frozenset(),
    age_range: AgeRange | None = None,
    assumed: list[int] | None = None,
) -> list[Flag]:
    assumed = assumed or []
    edited = edited | {f"{index}.dose" for index in assumed}  # there are no words to ask for
    flags = check_evidence(words, rx, edited) + check_required_fields(rx)
    flags += check_unusual_values(rx)
    flags += check_usual_age(rx, age_range) + assumed_flags(assumed)
    flags += check_medicine_names(rx) + check_allergies(rx) + check_duplicates(rx)
    return sorted(flags, key=lambda flag: flag.level != "red")


def unused_words(words: list[str], rx: Rx) -> list[int]:
    """Positions no field points at, so a dropped medicine can be spotted."""
    spans = [at for med in rx.meds for _, at, _ in med_values(med)]
    for items in (rx.vitals, rx.allergies, rx.complaints, rx.diagnosis, rx.tests, rx.advice):
        spans += [item.at for item in items]
    spans += [rx.usual_at, rx.patient_age_at, rx.follow_up_at, *rx.unclear_at]

    used = set()
    for at in spans:
        if len(at) == 2:
            used.update(range(max(at[0], 0), min(at[1] + 1, len(words))))
    return [i for i in range(len(words)) if i not in used]

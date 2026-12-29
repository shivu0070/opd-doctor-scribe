"""Blanks a value the model made up from words that say something else."""

import re

from backend.models.prescription import Med, Rx
from backend.transcription.word_numbering import quote


def remove_guessed_dose(words: list[str], med: Med) -> Med:
    """"two times a day" says how often, not how many to take.

    A dose whose words all belong to the frequency or the duration ("ek mahina"),
    without the dose number as a digit in them, was not said. A pattern like "1-0-1" holds the number, so it stays.
    """
    if med.dose_qty is None or quote(words, med.dose_at) is None:
        return med
    inside = any(
        quote(words, at) is not None and at[0] <= med.dose_at[0] and med.dose_at[1] <= at[1]
        for at in (med.freq_at, med.duration_at)
    )
    digits = [float(d) for d in re.findall(r"\d+(?:\.\d+)?", quote(words, med.dose_at))]
    if not inside or med.dose_qty in digits:
        return med
    return med.model_copy(update={"dose_qty": None, "dose_unit": None, "dose_at": []})


def remove_guesses(words: list[str], rx: Rx) -> Rx:
    return rx.model_copy(update={"meds": [remove_guessed_dose(words, med) for med in rx.meds]})

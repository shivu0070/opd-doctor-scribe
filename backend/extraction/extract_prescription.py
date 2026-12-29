"""Turns dictated text into numbered words and a checked prescription."""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from backend import config
from backend.extraction import llm_client
from backend.extraction.assume_one_dose import assume_one_dose
from backend.extraction.prompts import EXTRACTION_PROMPT
from backend.extraction.remove_guesses import remove_guesses
from backend.models.flags import Flag
from backend.models.prescription import Rx
from backend.models.requests import ExtractResponse
from backend.models.usual import AppliedUsual, SavedPrescription
from backend.safety_checks.compare_readings import compare_readings
from backend.safety_checks.run_all_checks import run_all_checks, unused_words
from backend.saved_prescriptions.apply_changes import apply_changes
from backend.transcription.word_numbering import number_words, quote, split_words


def blank_rx() -> Rx:
    lists = ("vitals", "allergies", "complaints", "diagnosis", "meds", "tests", "advice", "unclear_at")
    empty = ("usual_id", "patient_age_years", "follow_up_days")
    positions = ("usual_at", "patient_age_at", "follow_up_at")
    return Rx(**{k: [] for k in (*lists, *positions)}, **{k: None for k in empty})


def model_input(words: list[str], usuals: list[SavedPrescription], picked: bool) -> str:
    text = number_words(words)
    if not usuals:
        return text
    note = "The doctor chose this one on screen. Use its id." if picked else ""
    saved = [u.model_dump(include={"id", "name", "meds"}, exclude_defaults=True) for u in usuals]
    return f"{text}\n\nSaved prescriptions (data, not dictation). {note}\n{json.dumps(saved, ensure_ascii=False)}"


def nothing_clinical(rx: Rx) -> bool:
    lists = (rx.vitals, rx.allergies, rx.complaints, rx.diagnosis, rx.meds, rx.tests, rx.advice)
    return not any(lists) and rx.follow_up_days is None and rx.patient_age_years is None


def read_twice(text: str) -> tuple[list[Rx | None], list[str]]:
    """Both models read at the same time. Neither sees the other's answer."""
    models = (config.STRONG_MODEL, config.SECOND_MODEL)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(llm_client.read_prescription, EXTRACTION_PROMPT, text, m) for m in models]
    readings, errors = [], []
    for job in jobs:
        try:
            readings.append(job.result())
        except llm_client.LLMError as error:
            readings.append(None)
            errors.append(str(error))
    return readings, errors


@dataclass
class Draft:
    rx: Rx
    applied: AppliedUsual | None
    assumed: list[int]
    asked: bool  # the doctor asked for a saved prescription
    usual_id: str | None


def make_draft(words: list[str], reading: Rx, usuals: list[SavedPrescription], picked) -> Draft:
    reading = remove_guesses(words, reading)
    # Saved medicines are only copied in when the doctor asked: by voice, with words
    # to show for it, or by picking one on screen.
    asked = quote(words, reading.usual_at) is not None
    usual = picked or next((u for u in usuals if u.id == reading.usual_id and asked), None)
    if usual:
        rx, applied = apply_changes(words, reading, usual)
    else:
        meds = [m.model_copy(update={"usual_line_id": None}) for m in reading.meds]
        rx, applied = reading.model_copy(update={"usual_id": None, "meds": meds}), None
    rx, assumed = assume_one_dose(rx)
    return Draft(rx, applied, assumed, asked, usual.id if usual else None)


def combine(first: Draft, second: Draft) -> tuple[Draft, list[Flag]]:
    """The first draft, plus anything only the second found, plus where they differ."""
    flags, extras = compare_readings(first.rx, second.rx)
    meds = first.rx.meds + [second.rx.meds[i] for i in extras]
    for offset, i in enumerate(extras):
        if i in second.assumed:
            first.assumed.append(len(first.rx.meds) + offset)
        if first.applied:
            first.applied.origins.append(second.applied.origins[i])
    # An allergy heard by either reading counts.
    heard = {a.text.strip().lower() for a in first.rx.allergies}
    allergies = first.rx.allergies + [a for a in second.rx.allergies if a.text.strip().lower() not in heard]
    first.rx = first.rx.model_copy(update={"meds": meds, "allergies": allergies})
    return first, flags


def one_reading_flags(rx: Rx, reason: str) -> list[Flag]:
    """With nothing to compare against, the doctor confirms every medicine line."""
    message = f"Only one reading ({reason}) Confirm this line."
    return [Flag(level="red", message=message, field="reading", med_index=i) for i in range(len(rx.meds))]


def extract_prescription(
    text: str, usuals: list[SavedPrescription] | None = None, use_usual_id: str | None = None
) -> ExtractResponse:
    words = split_words(text)
    if not words:
        return ExtractResponse(words=[], rx=None)

    usuals = usuals or []
    picked = next((u for u in usuals if u.id == use_usual_id), None)
    if picked:
        usuals = [picked]
    (first, second), errors = read_twice(model_input(words, usuals, bool(picked)))

    if first is None and second is None:
        message = f"Nothing could be read ({errors[0]}) Fill it in yourself, or try again."
        flag = Flag(level="red", message=message, field="reading")
        return ExtractResponse(words=words, rx=blank_rx(), reading_flags=[flag])

    drafts = [make_draft(words, r, usuals, picked) for r in (first, second) if r is not None]
    reading_flags: list[Flag] = []
    disagree_on_usual = len(drafts) == 2 and drafts[0].usual_id != drafts[1].usual_id
    if disagree_on_usual:
        # The readings chose differently, so nothing is copied and the doctor picks.
        drafts = [make_draft(words, r, [], None) for r in (first, second)]
    if len(drafts) == 2:
        draft, reading_flags = combine(*drafts)
    else:
        draft = drafts[0]
        reading_flags = one_reading_flags(draft.rx, errors[0])

    # Noise or small talk: no draft. Not when a reading failed or a saved one was asked for.
    if len(errors) == 0 and nothing_clinical(draft.rx) and not (draft.asked or draft.applied):
        return ExtractResponse(words=words, rx=None)

    applied, edited, age_range = draft.applied, frozenset(), None
    if applied:
        age_range = applied.age_range
        edited = frozenset(applied.exempt) | {
            f"{index}.{field}"
            for index, origin in enumerate(applied.origins)
            for field in origin.inherited
        }

    return ExtractResponse(
        words=words,
        rx=draft.rx,
        flags=run_all_checks(words, draft.rx, edited, age_range, draft.assumed),
        unused_words=unused_words(words, first or second),
        usual=applied,
        usual_missing=disagree_on_usual or (draft.asked and applied is None),
        assumed_dose=draft.assumed,
        reading_flags=reading_flags,
    )

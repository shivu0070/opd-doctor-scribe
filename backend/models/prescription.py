"""The prescription an LLM reads out of a dictation.

Every `*_at` field is [first_word, last_word] in the numbered transcript, or []
when nothing was said. It comes before its value so the model finds the
evidence first.
"""

from typing import Literal

from pydantic import BaseModel


class Med(BaseModel):
    name_at: list[int]
    name: str
    action_at: list[int]
    action: Literal["start", "continue", "stop", "avoid"]
    usual_line_id: str | None
    strength_at: list[int]
    strength_values: list[float]
    strength_unit: str | None
    dose_at: list[int]
    dose_qty: float | None
    dose_unit: str | None
    freq_at: list[int]
    times_per_day: float | None
    every_n_days: int | None
    as_needed: bool
    food_at: list[int]
    food: Literal["before", "after", "with"] | None
    duration_at: list[int]
    duration_days: int | None
    other_at: list[int]


class Item(BaseModel):
    at: list[int]
    text: str


class Rx(BaseModel):
    usual_at: list[int]
    usual_id: str | None
    patient_age_at: list[int]
    patient_age_years: float | None
    vitals: list[Item]
    allergies: list[Item]
    complaints: list[Item]
    diagnosis: list[Item]
    meds: list[Med]
    tests: list[Item]
    advice: list[Item]
    follow_up_at: list[int]
    follow_up_days: int | None
    unclear_at: list[list[int]]

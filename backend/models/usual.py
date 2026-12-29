"""A saved prescription ("my usual"). It holds no patient details."""

from typing import Literal

from pydantic import BaseModel, Field

from backend.models.prescription import Med


class SavedLine(BaseModel):
    line_id: str
    name: str = Field(max_length=100)
    action: Literal["start", "continue"] = "start"
    strength_values: list[float] = []
    strength_unit: str | None = None
    dose_qty: float | None = None
    dose_unit: str | None = None
    times_per_day: float | None = None
    every_n_days: int | None = None
    as_needed: bool = False
    food: Literal["before", "after", "with"] | None = None
    duration_days: int | None = None
    note: str = Field(default="", max_length=300)


class SavedPrescription(BaseModel):
    id: str
    name: str = Field(max_length=60)
    age_min: int
    age_max: int
    meds: list[SavedLine] = Field(max_length=20)
    diagnosis: list[str] = []
    tests: list[str] = []
    advice: list[str] = []
    follow_up_days: int | None = None


class AgeRange(BaseModel):
    name: str
    age_min: int
    age_max: int


class Origin(BaseModel):
    """Where one medicine line of the draft came from."""

    from_usual: bool = False
    heard: str = ""  # the words used for a saved line that was changed
    inherited: list[str] = []  # fields copied from the saved line, so no words back them
    changed: list[str] = []  # fields the doctor changed today
    note: str = ""


class LeftOut(BaseModel):
    """A saved line the doctor left out today. It is shown, never dropped silently."""

    med: Med
    origin: Origin


class AppliedUsual(BaseModel):
    id: str
    age_range: AgeRange
    said: str  # the words that asked for it
    origins: list[Origin]  # one for each medicine in the draft, same order
    left_out: list[LeftOut]
    exempt: list[str]  # copied items that need no words, such as "advice.1"

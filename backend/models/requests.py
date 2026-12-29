"""API inputs and outputs."""

from pydantic import BaseModel, Field

from backend.config import MAX_TRANSCRIPT_CHARS
from backend.models.flags import Flag
from backend.models.prescription import Rx
from backend.models.usual import AgeRange, AppliedUsual, SavedPrescription


class HeardWord(BaseModel):
    text: str
    start: float | None = None  # seconds into the recording
    end: float | None = None


class TranscribeResponse(BaseModel):
    words: list[HeardWord]


class ExtractRequest(BaseModel):
    text: str = Field(max_length=MAX_TRANSCRIPT_CHARS)
    usuals: list[SavedPrescription] = Field(default=[], max_length=20)
    use_usual_id: str | None = None  # the doctor picked this one on screen


class ExtractResponse(BaseModel):
    words: list[str]
    rx: Rx | None  # None when nothing was said
    flags: list[Flag] = []
    unused_words: list[int] = []
    usual: AppliedUsual | None = None
    reading_flags: list[Flag] = []  # where the two readings differ, or one failed
    assumed_dose: list[int] = []  # medicines given "1" although no dose was said
    usual_missing: bool = False  # one was asked for but none could be matched


class CheckRequest(BaseModel):
    words: list[str] = Field(max_length=MAX_TRANSCRIPT_CHARS)
    rx: Rx
    edited: list[str] = Field(default=[], max_length=500)
    age_range: AgeRange | None = None
    assumed_dose: list[int] = Field(default=[], max_length=50)


class CheckResponse(BaseModel):
    flags: list[Flag]

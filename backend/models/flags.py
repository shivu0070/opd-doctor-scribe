"""A problem found by the code checks."""

from typing import Literal

from pydantic import BaseModel


class Flag(BaseModel):
    level: Literal["red", "yellow"]  # red will block printing, yellow only warns
    message: str
    med_index: int | None = None  # None for a problem outside the medicine lines
    field: str = ""  # which part of the draft it is about

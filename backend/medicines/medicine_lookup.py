"""The small medicine table. A doctor or pharmacist still needs to review it."""

import csv
import difflib
import unicodedata
from dataclasses import dataclass
from pathlib import Path

TABLE = Path(__file__).with_name("medicines.csv")
# Words said around a name that are not part of it.
FORM_WORDS = {"tab", "tablet", "cap", "capsule", "syp", "syrup", "inj", "mg", "mcg", "ml", "g"}


@dataclass(frozen=True)
class Medicine:
    name: str
    aliases: tuple[str, ...]
    ingredients: tuple[str, ...]
    strengths: tuple[float, ...]
    drug_class: str


def split(text: str) -> tuple[str, ...]:
    return tuple(part for part in text.split(";") if part)


def normalise(name: str) -> str:
    """"Tab. Dolo-650" and "dolo" are the same name."""
    # Letters and their vowel signs stay, so Devanagari names are not cut apart.
    letters = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in name.lower())
    words = letters.split()
    return " ".join(word for word in words if word not in FORM_WORDS)


def load() -> dict[str, Medicine]:
    with TABLE.open(encoding="utf-8", newline="") as file:
        medicines = [
            Medicine(
                row["name"], split(row["aliases"]), split(row["ingredients"]),
                tuple(float(s) for s in split(row["strengths"])), row["class"],
            )
            for row in csv.DictReader(file)
        ]
    return {normalise(n): m for m in medicines for n in (m.name, *m.aliases)}


BY_NAME = load()


def find(name: str) -> Medicine | None:
    """Exact match only. A name is never corrected for the doctor."""
    return BY_NAME.get(normalise(name))


def close_matches(name: str) -> list[str]:
    keys = difflib.get_close_matches(normalise(name), list(BY_NAME), n=3, cutoff=0.75)
    return list(dict.fromkeys(BY_NAME[key].name for key in keys))

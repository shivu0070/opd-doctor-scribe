"""Copies a saved prescription and applies what the doctor said today.

`rx` holds only today's reading. A medicine with `usual_line_id` is a change to
that saved line. The result is the full draft.
"""

from backend.models.prescription import Item, Med, Rx
from backend.models.usual import AgeRange, AppliedUsual, LeftOut, Origin, SavedLine, SavedPrescription
from backend.transcription.word_numbering import quote

# field -> (the positions that back it, the values it covers)
GROUPS = {
    "strength": ("strength_at", ("strength_values", "strength_unit")),
    "dose": ("dose_at", ("dose_qty", "dose_unit")),
    "frequency": ("freq_at", ("times_per_day", "every_n_days", "as_needed")),
    "food": ("food_at", ("food",)),
    "duration": ("duration_at", ("duration_days",)),
}


def copy_line(line: SavedLine) -> Med:
    values = line.model_dump(exclude={"line_id", "note"})
    positions = {at: [] for at, _ in GROUPS.values()}
    return Med(
        **values, **positions, name_at=[], action_at=[], other_at=[], usual_line_id=line.line_id
    )


def change_line(words: list[str], line: SavedLine, change: Med | None) -> tuple[Med, Origin]:
    med = copy_line(line)
    origin = Origin(from_usual=True, note=line.note, inherited=["name", "action", *GROUPS, "note"])
    if change is None:
        return med, origin

    origin.heard = quote(words, change.name_at) or ""

    def take(field: str):
        origin.inherited.remove(field)
        origin.changed.append(field)

    for field, (at_name, value_names) in GROUPS.items():
        given = {
            name: getattr(change, name)
            for name in value_names
            if getattr(change, name) not in (None, [], False)
        }
        # "every 1 day" on its own is what the model fills in for any daily medicine.
        if field == "frequency" and list(given) == ["every_n_days"] and given["every_n_days"] == 1:
            given = {}
        differs = any(getattr(med, name) != value for name, value in given.items())
        at = getattr(change, at_name)
        # A value that differs is applied even without words, so the checks can flag it.
        if given and (at or differs):
            for name, value in given.items():
                setattr(med, name, value)
            setattr(med, at_name, at)
            take(field)

    # "continue" with no words behind it is the model describing a saved line, not a change.
    if change.action != "start" and (change.action_at or change.action != "continue"):
        med.action, med.action_at = change.action, change.action_at
        take("action")
    if change.other_at:
        med.other_at = change.other_at
        origin.note = quote(words, change.other_at) or line.note
        take("note")
    return med, origin


def apply_changes(words: list[str], rx: Rx, usual: SavedPrescription) -> tuple[Rx, AppliedUsual]:
    line_ids = {line.line_id for line in usual.meds}
    changes = {m.usual_line_id: m for m in rx.meds if m.usual_line_id in line_ids}

    meds, origins, left_out = [], [], []
    for line in usual.meds:
        change = changes.get(line.line_id)
        if change is not None and change.action == "avoid":
            heard = quote(words, change.name_at) or ""
            origin = Origin(from_usual=True, heard=heard, note=line.note,
                            inherited=["name", "action", *GROUPS, "note"])
            left_out.append(LeftOut(med=copy_line(line), origin=origin))
            continue
        med, origin = change_line(words, line, change)
        meds.append(med)
        origins.append(origin)

    # Everything else said today is a new medicine.
    for med in rx.meds:
        if med.usual_line_id not in line_ids:
            meds.append(med.model_copy(update={"usual_line_id": None}))
            origins.append(Origin(note=quote(words, med.other_at) or ""))

    exempt: list[str] = []
    merged: dict = {"meds": meds, "usual_id": usual.id}
    for section in ("diagnosis", "tests", "advice"):
        items = list(getattr(rx, section))
        spoken = {item.text.strip().lower() for item in items}
        for text in getattr(usual, section):
            if text.strip().lower() not in spoken:
                exempt.append(f"{section}.{len(items)}")
                items.append(Item(at=[], text=text))
        merged[section] = items
    if rx.follow_up_days is None and usual.follow_up_days is not None:
        merged["follow_up_days"] = usual.follow_up_days
        merged["follow_up_at"] = []
        exempt.append("follow_up")

    applied = AppliedUsual(
        id=usual.id,
        age_range=AgeRange(name=usual.name, age_min=usual.age_min, age_max=usual.age_max),
        said=quote(words, rx.usual_at) or "",
        origins=origins,
        left_out=left_out,
        exempt=exempt,
    )
    return rx.model_copy(update=merged), applied

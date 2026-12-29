"""Do two independent readings agree? A match means "no problem found", not "correct"."""

from backend.medicines.medicine_lookup import normalise
from backend.models.flags import Flag
from backend.models.prescription import Med, Rx


def overlaps(a: list[int], b: list[int]) -> bool:
    return len(a) == 2 and len(b) == 2 and a[0] <= b[1] and b[0] <= a[1]


def same_medicine(a: Med, b: Med) -> bool:
    if a.usual_line_id or b.usual_line_id:
        return a.usual_line_id == b.usual_line_id
    return overlaps(a.name_at, b.name_at) or a.name.strip().lower() == b.name.strip().lower()


def other_script(first: Med, second: Med) -> bool:
    """One name is in Latin letters, one is not, and both point at the same words."""
    in_latin = [all(ord(c) < 0x250 for c in med.name) for med in (first, second)]
    return in_latin[0] != in_latin[1] and overlaps(first.name_at, second.name_at)


def values(med: Med) -> dict[str, tuple]:
    every = None if med.every_n_days == 1 else med.every_n_days
    # "once a week" may also be read as 0.14 times a day; "every 7 days" says it all.
    times = med.times_per_day
    if every and times is not None and times <= 1:
        times = None
    return {
        "name": (normalise(med.name),),
        "action": (med.action,),
        "strength": (tuple(sorted(med.strength_values)),),
        "dose": (med.dose_qty,),
        "frequency": (times, every, med.as_needed),
        "duration": (med.duration_days,),
        "food": (med.food,),
    }


def show(value: tuple) -> str:
    parts = []
    for item in value:
        if isinstance(item, tuple):
            parts.append(" + ".join(f"{n:g}" for n in item))
        elif item is True:
            parts.append("when needed")
        elif isinstance(item, float):
            parts.append(f"{item:g}")
        elif item not in (None, False):
            parts.append(str(item))
    return ", ".join(p for p in parts if p) or "nothing"


def red(message: str, field: str, med_index: int | None = None) -> Flag:
    return Flag(level="red", message=message, field=field, med_index=med_index)


def compare_readings(first: Rx, second: Rx) -> tuple[list[Flag], list[int]]:
    """Returns the disagreements, and positions of medicines only the second reading found.

    Positions in the flags refer to the first reading's medicines followed by those extras.
    """
    flags, unpaired = [], list(range(len(second.meds)))
    for index, med in enumerate(first.meds):
        match = next((i for i in unpaired if same_medicine(med, second.meds[i])), None)
        if match is None:
            flags.append(red("Only one of the two readings found this medicine.", "reading", index))
            continue
        unpaired.remove(match)
        mine, theirs = values(med), values(second.meds[match])
        # A stopped or avoided medicine has no schedule to disagree about.
        both_stopped = {med.action, second.meds[match].action} <= {"stop", "avoid"}
        for field in ("name", "action") if both_stopped else mine:
            # The same spoken word written in Hindi letters is not a different name.
            if field == "name" and other_script(med, second.meds[match]):
                continue
            if mine[field] != theirs[field]:
                message = f"The second reading has a different {field}: {show(theirs[field])}."
                flags.append(red(message, field, index))

    for offset in range(len(unpaired)):
        position = len(first.meds) + offset
        flags.append(red("Only the second reading found this medicine.", "reading", position))
    if first.follow_up_days != second.follow_up_days:
        theirs = second.follow_up_days
        other = "none" if theirs is None else f"after {theirs} days"
        flags.append(red(f"The second reading has a different follow-up: {other}.", "follow_up"))
    return flags, unpaired

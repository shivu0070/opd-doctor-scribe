"""Is the medicine one we know?"""

from backend.medicines.medicine_lookup import close_matches, find
from backend.models.flags import Flag
from backend.models.prescription import Rx


def check_medicine_names(rx: Rx) -> list[Flag]:
    flags = []
    for index, med in enumerate(rx.meds):
        if not med.name.strip() or find(med.name):
            continue
        matches = close_matches(med.name)
        if matches and med.action in ("start", "continue"):
            level = "red"
            message = f'"{med.name}" is not in the medicine table. Close: {", ".join(matches)}.'
        else:
            level = "yellow"
            message = "Not in the medicine table: allergies and duplicates are not checked."
        flags.append(Flag(level=level, message=message, med_index=index, field="medicine"))
    return flags

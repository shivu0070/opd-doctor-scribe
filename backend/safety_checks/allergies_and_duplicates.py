"""Stated allergies against each medicine, and the same ingredient given twice."""

import re

from backend.medicines.medicine_lookup import BY_NAME, Medicine, find
from backend.models.flags import Flag
from backend.models.prescription import Rx

OTHER_WORDS = {"sulfa": "sulfonamide", "sulpha": "sulfonamide", "painkiller": "nsaid",
               "painkillers": "nsaid", "nsaids": "nsaid"}


def terms(medicine: Medicine) -> set[str]:
    return {*medicine.ingredients, medicine.drug_class}


def allergy_terms(text: str) -> set[str]:
    """What an allergy note names, as ingredients and classes. Empty means we could not tell."""
    words = re.findall(r"[a-z]+", text.lower())
    phrases = set(words) | {f"{a} {b}" for a, b in zip(words, words[1:])}
    known = {term for medicine in BY_NAME.values() for term in terms(medicine)}
    found = {OTHER_WORDS.get(p, p) for p in phrases} & known
    for phrase in phrases:
        if phrase in BY_NAME:
            found |= set(BY_NAME[phrase].ingredients)
    return found


def check_allergies(rx: Rx) -> list[Flag]:
    flags = []
    given = [(i, find(m.name)) for i, m in enumerate(rx.meds) if m.action in ("start", "continue")]
    for allergy in rx.allergies:
        if not allergy.text.strip():
            continue
        named = allergy_terms(allergy.text)
        if not named:
            message = f'Allergy "{allergy.text}" could not be checked. Check the medicines yourself.'
            flags.append(Flag(level="red", message=message, field="allergies"))
        for index, medicine in given:
            if medicine and named & terms(medicine):
                message = f'Allergy "{allergy.text}": {medicine.name} matches it.'
                flags.append(Flag(level="red", message=message, med_index=index, field="allergy"))
    return flags


def check_duplicates(rx: Rx) -> list[Flag]:
    flags, seen = [], {}
    for index, med in enumerate(rx.meds):
        medicine = find(med.name)
        if med.action not in ("start", "continue") or not medicine:
            continue
        for ingredient in medicine.ingredients:
            if ingredient in seen:
                message = f"{med.name} and {seen[ingredient]} both contain {ingredient}."
                flags.append(Flag(level="yellow", message=message, med_index=index, field="duplicate"))
            seen[ingredient] = med.name
    return flags

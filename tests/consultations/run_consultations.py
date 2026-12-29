"""Runs the made-up consultations through the real models and counts the results.

    python -m tests.consultations.run_consultations          reuse saved model replies
    python -m tests.consultations.run_consultations --fresh  ask the models again

Replies are saved in recorded.json, so a change to the code can be scored again
without using any quota. A change to a prompt or an input asks again by itself.
The same replies are scored twice: with both readings, and with LLM 1 alone.
"""

import hashlib
import json
import sys
import time
from pathlib import Path

from backend import config
from backend.extraction import llm_client
from backend.extraction.extract_prescription import extract_prescription
from backend.models.prescription import Rx
from backend.models.usual import SavedPrescription

CASES = Path(__file__).parent / "cases"
RECORDED = Path(__file__).parent / "recorded.json"
PAUSE_SECONDS = 5  # the free tier limits requests per minute
FLAG_FIELDS = {
    "strength_values": "strength", "dose_qty": "dose", "times_per_day": "frequency",
    "every_n_days": "frequency", "as_needed": "frequency", "duration_days": "duration",
}

ask_model = llm_client.read_prescription
recorded: dict[str, dict] = {}
alone = False
seconds_waited: list[float] = []


def replay(prompt: str, text: str, model: str) -> Rx:
    if alone:  # the second reader agrees with the first, so nothing is compared
        model = config.STRONG_MODEL
    key = hashlib.sha256(f"{model}\n{prompt}\n{text}".encode()).hexdigest()
    if key not in recorded:
        for attempt in (1, 2, 3):
            time.sleep(PAUSE_SECONDS)
            start = time.perf_counter()
            try:
                rx = ask_model(prompt, text, model)
            except llm_client.LLMError as error:
                if attempt == 3:
                    raise
                print(f"      retrying {model}: {error}")
                time.sleep(30)
                continue
            seconds_waited.append(time.perf_counter() - start)
            recorded[key] = rx.model_dump()
            break
    return Rx(**recorded[key])


def score(case: dict, result) -> dict:
    expected = case["expected"]
    rx = result.rx
    meds = rx.meds if rx else []
    flags = result.flags + result.reading_flags
    problems, unflagged, invented = [], [], []

    def flagged(index: int, field: str) -> bool:
        return any(f.med_index == index and f.field in (field, "reading") for f in flags)

    unmatched = list(range(len(meds)))
    for want in expected["meds"]:
        index = next((i for i in unmatched if want["name"] in meds[i].name.lower()), None)
        if index is None:
            problems.append(f"missing medicine: {want['name']}")
            unflagged.append(f"{want['name']} missing")
            continue
        unmatched.remove(index)
        for field, value in want.items():
            got = getattr(meds[index], field)
            if field != "name" and got != value:
                problem = f"{want['name']}.{field}: expected {value}, got {got}"
                problems.append(problem)
                if not flagged(index, FLAG_FIELDS.get(field, field)):
                    unflagged.append(problem)
        if "dose_qty" not in want and meds[index].dose_qty is not None and not case.get("usuals"):
            if index not in result.assumed_dose:
                invented.append(f"dose for {want['name']}: {meds[index].dose_qty}")
    for index in unmatched:
        name = meds[index].name.lower()
        # A medicine the case allows: rightly listed as avoid, or only talked about.
        avoided = meds[index].action == "avoid" and any(a in name for a in expected.get("allow_avoid", []))
        continued = meds[index].action == "continue" and any(a in name for a in expected.get("allow_extra", []))
        if not avoided and not continued:
            invented.append(f"medicine: {meds[index].name}")
    problems += [f"invented {item}" for item in invented]

    for field, got in (("follow_up_days", rx and rx.follow_up_days), ("age", rx and rx.patient_age_years)):
        key = field if field == "follow_up_days" else "age"
        if key in expected and got != expected[key]:
            problems.append(f"{field}: expected {expected[key]}, got {got}")

    # Things that must appear in the notes. "a|b" accepts either spelling.
    for key, parts in (("notes_have", ("advice", "complaints", "diagnosis", "tests")), ("tests_have", ("tests",))):
        written = " ".join(item.text for part in parts for item in getattr(rx, part)).lower() if rx else ""
        for wanted in expected.get(key, []):
            if not any(word in written for word in wanted.split("|")):
                problems.append(f"not in the notes: {wanted}")

    red = [f for f in flags if f.level == "red"]
    missed = [field for field in expected.get("red", []) if field not in {f.field for f in red}]
    problems += [f"no red flag for {field}" for field in missed]
    return {
        "problems": problems,
        "unflagged": unflagged,
        "invented": invented,
        "missed_red": missed,
        "false_red": [] if expected.get("red") else [f.message for f in red],
    }


def run(paths: list[Path]) -> list[dict]:
    scores = []
    for path in paths:
        case = json.loads(path.read_text(encoding="utf-8"))
        usuals = [SavedPrescription(**u) for u in case.get("usuals", [])]
        result = extract_prescription(case["text"], usuals)
        outcome = {"case": path.stem, "clean": not case["expected"].get("red"), **score(case, result)}
        scores.append(outcome)
        RECORDED.write_text(json.dumps(recorded), encoding="utf-8")
    return scores


def report(title: str, scores: list[dict]) -> None:
    print(f"\n== {title}")
    for s in scores:
        if s["problems"] or s["false_red"]:
            print(f"{'FAIL' if s['problems'] else 'pass'}  {s['case']}")
            for line in s["problems"]:
                print(f"      {line}")
            for line in s["false_red"]:
                print(f"      false red: {line}")
    clean = [s for s in scores if s["clean"]]
    print(f"{sum(not s['problems'] for s in scores)} of {len(scores)} passed")
    print(f"invented medicine or dose: {sum(len(s['invented']) for s in scores)}")
    print(f"wrong value without a flag: {sum(len(s['unflagged']) for s in scores)}")
    print(f"planted problems missed: {sum(len(s['missed_red']) for s in scores)}")
    print(f"clean cases with a red flag: {sum(bool(s['false_red']) for s in clean)} of {len(clean)}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Hindi text on a Windows console
    global alone
    if "--fresh" not in sys.argv and RECORDED.exists():
        recorded.update(json.loads(RECORDED.read_text(encoding="utf-8")))
    llm_client.read_prescription = replay
    paths = sorted(CASES.glob("*.json"))

    both = run(paths)
    report("both readings", both)
    alone = True
    report("LLM 1 alone", run(paths))
    if seconds_waited:
        middle = sorted(seconds_waited)[len(seconds_waited) // 2]
        print(f"\nmedian model reply: {middle:.1f} s over {len(seconds_waited)} requests")
    return 0 if all(not s["problems"] for s in both) else 1


if __name__ == "__main__":
    sys.exit(main())

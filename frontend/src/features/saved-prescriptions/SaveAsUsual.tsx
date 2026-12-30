import { useState, type FormEvent } from "react";
import type { SavedPrescription } from "../../shared/types";
import type { Draft } from "../prescription/draft";

type Props = { draft: Draft; ready: boolean; onSave: (usual: SavedPrescription) => void };

export default function SaveAsUsual({ draft, ready, onSave }: Props) {
  const [name, setName] = useState("");
  const [ageMin, setAgeMin] = useState("");
  const [ageMax, setAgeMax] = useState("");
  const [saved, setSaved] = useState("");

  function save(event: FormEvent) {
    event.preventDefault();
    onSave(toUsual(draft, name.trim(), Number(ageMin), Number(ageMax)));
    setSaved(name.trim());
  }

  const valid = name.trim() && ageMin !== "" && ageMax !== "" && Number(ageMin) <= Number(ageMax);

  return (
    <>
      <button type="button" className="outline" popoverTarget="save-usual">
        Save as my usual
      </button>
      <div id="save-usual" popover="auto" className="sheet bottom">
      <h2>Save as my usual</h2>
      <p className="hint">
        Saves medicines, diagnosis, tests, advice and follow-up. Patient details and stopped
        medicines are not saved. Using the same name replaces the old one.
      </p>
      <form className="fields" onSubmit={save}>
        <label className="field wide">
          <span>Name</span>
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={60} />
        </label>
        <label className="field">
          <span>From age</span>
          <input type="number" min="0" step="1" value={ageMin} onChange={(e) => setAgeMin(e.target.value)} />
        </label>
        <label className="field">
          <span>To age</span>
          <input type="number" min="0" step="1" value={ageMax} onChange={(e) => setAgeMax(e.target.value)} />
        </label>
        <button type="submit" disabled={!ready || !valid}>Save</button>
      </form>
      {!ready && <p className="hint">Fix the red items first.</p>}
      {saved && <p role="status">Saved “{saved}”.</p>}
      </div>
    </>
  );
}

function toUsual(draft: Draft, name: string, ageMin: number, ageMax: number): SavedPrescription {
  const texts = (section: "diagnosis" | "tests" | "advice") =>
    draft[section].map((item) => item.text.trim()).filter(Boolean);

  return {
    id: crypto.randomUUID(),
    name,
    age_min: Math.round(ageMin),
    age_max: Math.round(ageMax),
    meds: draft.meds.flatMap((med, index) =>
      med.action === "start" || med.action === "continue"
        ? [{
            line_id: String(index + 1), name: med.name.slice(0, 100), action: med.action,
            strength_values: med.strength_values, strength_unit: med.strength_unit,
            dose_qty: med.dose_qty, dose_unit: med.dose_unit,
            times_per_day: med.times_per_day, every_n_days: med.every_n_days,
            as_needed: med.as_needed, food: med.food, duration_days: med.duration_days,
            note: med.note.slice(0, 300),
          }]
        : [],
    ),
    diagnosis: texts("diagnosis"),
    tests: texts("tests"),
    advice: texts("advice"),
    follow_up_days: draft.follow_up_days,
  };
}

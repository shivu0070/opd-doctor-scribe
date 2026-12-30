import { useEffect, useRef, useState, type ReactNode } from "react";
import Icon from "../../shared/Icon";
import { checkPrescription } from "../../shared/apiClient";
import type { ExtractResponse, Flag, SavedPrescription } from "../../shared/types";
import PrintPrescription from "../printing/PrintPrescription";
import SaveAsUsual from "../saved-prescriptions/SaveAsUsual";
import Transcript from "../transcript/Transcript";
import {
  SECTIONS, editedKeys, flagKey, fromUsual, newMed, toDraft, toItems,
  type Draft, type DraftMed,
} from "./draft";
import FlagList, { type FlagState } from "./FlagList";
import MedicineCard from "./MedicineCard";

const FIELD_NAMES: Record<string, string> = {
  name: "Medicine name", strength: "Strength", dose: "Dose", frequency: "Frequency",
  duration: "Days", food: "Food", allergy: "Allergy", duplicate: "Duplicate", reading: "Second reading", action: "Action", age: "Age", follow_up: "Follow up",
};

const NOTE_ICONS = {
  complaints: "chat", vitals: "heart", diagnosis: "steth", allergies: "asterisk",
  tests: "flask", advice: "list",
} as const;

type Props = {
  result: ExtractResponse & { rx: NonNullable<ExtractResponse["rx"]> };
  onSaveUsual: (usual: SavedPrescription) => void;
  play?: (at: number[]) => void; // only when the text came from a recording
  outdated: boolean; // the dictation box no longer matches this draft
  banners: ReactNode;
};

export default function PrescriptionEditor({ result, onSaveUsual, play, outdated, banners }: Props) {
  const { words, usual } = result;
  const [draft, setDraft] = useState<Draft>(() => toDraft(result.rx, words, usual, result.assumed_dose));
  const [leftOut, setLeftOut] = useState(usual?.left_out ?? []);
  // Flags belong to one version of the draft. Printing waits until they match.
  const [checked, setChecked] = useState<{ draft: Draft; flags: Flag[] }>({
    draft,
    flags: result.flags,
  });
  const [confirmed, setConfirmed] = useState<string[]>([]);
  const [checkFailed, setCheckFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [removed, setRemoved] = useState<DraftMed[]>([]);
  const nextId = useRef(result.rx.meds.length);

  const upToDate = checked.draft === draft;

  useEffect(() => {
    if (upToDate) return;
    let stale = false;
    const timer = setTimeout(async () => {
      try {
        const { flags } = await checkPrescription(
          words, draft, editedKeys(draft), usual?.age_range ?? null,
          draft.meds.flatMap((med, index) => (med.assumedDose ? [index] : [])),
        );
        if (!stale) {
          setChecked({ draft, flags });
          setCheckFailed(false);
        }
      } catch {
        if (!stale) setCheckFailed(true);
      }
    }, 300);
    return () => {
      stale = true;
      clearTimeout(timer);
    };
  }, [draft, words, usual, upToDate, attempt]);

  const codeFlags = checked.flags.map((flag) => ({
    flag,
    key: flagKey(checked.draft, flag),
    id: flag.med_index === null ? null : (checked.draft.meds[flag.med_index]?.id ?? null),
  }));
  // Differences between the two readings. They stay until that field or line is changed.
  const readingFlags = result.reading_flags.flatMap((flag) => {
    const id = flag.med_index; // a medicine's id is its first position
    const line = id === null ? draft : draft.meds.find((med) => med.id === id);
    if (!line || line.touched?.includes(flag.field)) return [];
    return [{ flag, key: `${id ?? "page"}|${flag.field}|two:${flag.message}`, id }];
  });
  const states: (FlagState & { id: number | null })[] = [...readingFlags, ...codeFlags]
    .map((entry) => ({ ...entry, confirmed: confirmed.includes(entry.key) }))
    .sort((a, b) => Number(a.flag.level !== "red") - Number(b.flag.level !== "red"));
  const toFix = states.filter((s) => s.flag.level === "red" && !s.confirmed).length;
  const ready = upToDate && toFix === 0 && !outdated;
  const openFields = [
    ...new Set(states.filter((s) => s.flag.level === "red" && !s.confirmed).map((s) => s.flag.field)),
  ].map((field) => FIELD_NAMES[field] ?? field.replace(/_/g, " "));
  const confirm = (key: string) => setConfirmed((keys) => [...keys, key]);
  const forget = (prefix: string) =>
    setConfirmed((keys) => keys.filter((key) => !key.startsWith(prefix)));

  function changeMed(id: number, field: string, patch: Partial<DraftMed>) {
    forget(`${id}|`); // a changed line has to be confirmed again
    setDraft((d) => ({
      ...d,
      meds: d.meds.map((med) =>
        med.id === id
          ? {
              ...med,
              ...patch,
              // Typing only a unit neither backs the number nor settles a doubt about it.
              edited: field === "unit" ? med.edited : [...new Set([...med.edited, field])],
              touched: field === "unit" ? med.touched : [...(med.touched ?? []), field],
              assumedDose: med.assumedDose && field !== "dose",
            }
          : med,
      ),
    }));
  }

  function change(field: string, patch: Partial<Draft>) {
    forget(`page|${field}|`);
    setDraft((d) => ({
      ...d,
      ...patch,
      edited: [...new Set([...d.edited, field])],
      touched: [...(d.touched ?? []), field],
    }));
  }

  const allergies = draft.allergies.map((item) => item.text).filter((text) => text.trim());

  return (
    <>
      <section className="col rx" id="draft">
        <div className="col-head">
          <h2><Icon name="pill" /> Prescription</h2>
          <p>Review and complete the prescription from your dictation.</p>
        </div>
        {banners}
        <Transcript words={words} unused={result.unused_words} play={play} />
        {allergies.length > 0 && <p className="flag yellow">Allergy: {allergies.join(", ")}</p>}
        {draft.meds.length === 0 && <p className="hint">No medicines heard.</p>}
        {draft.meds.map((med) => (
          <MedicineCard
            key={med.id}
            med={med}
            words={words}
            flags={states.filter((s) => s.id === med.id)}
            onChange={(field, patch) => changeMed(med.id, field, patch)}
            onRemove={() => {
              setRemoved((list) => [...list, med]);
              setDraft((d) => ({ ...d, meds: d.meds.filter((m) => m.id !== med.id) }));
            }}
            onConfirm={confirm}
            play={play}
          />
        ))}
        {removed.map((med) => (
          <p key={med.id} className="leftout">
            <span>Removed: <s>{med.name || "medicine"}</s></span>
            <button
              type="button"
              onClick={() => {
                setRemoved((list) => list.filter((m) => m.id !== med.id));
                setDraft((d) => ({ ...d, meds: [...d.meds, med] }));
              }}
            >
              Undo
            </button>
          </p>
        ))}
        {leftOut.map((entry, index) => (
          <p key={entry.med.usual_line_id} className="leftout">
            <span>
              Left out today: <s>{entry.med.name}</s>
              {entry.origin.heard && ` (you said “${entry.origin.heard}”)`}
            </span>
            <button
              type="button"
              onClick={() => {
                const back = fromUsual(entry.med, entry.origin, nextId.current++);
                setDraft((d) => ({ ...d, meds: [...d.meds, back] }));
                setLeftOut((list) => list.filter((_, i) => i !== index));
              }}
            >
              Add back
            </button>
          </p>
        ))}
        <button
          type="button"
          className="outline add"
          onClick={() => {
            const added = newMed(nextId.current++);
            setDraft((d) => ({ ...d, meds: [...d.meds, added] }));
          }}
        >
          <Icon name="plus" /> Add medicine
        </button>
      </section>

      <aside className="col notes">
        <div className="col-head">
          <h2><Icon name="notes" /> Visit notes</h2>
          <p>Structured notes for this visit.</p>
        </div>
        <FlagList flags={states.filter((s) => s.id === null)} onConfirm={confirm} />
        <div className="pair">
          <label className="field">
            <span><Icon name="calendar" /> Age (years)</span>
            <input
              type="number" min="0"
              defaultValue={draft.patient_age_years ?? ""}
              onChange={(e) =>
                change("age", { patient_age_years: e.target.value ? Number(e.target.value) : null })
              }
            />
          </label>
          <label className="field">
            <span><Icon name="clock" /> Follow up (days)</span>
            <input
              type="number" min="1" step="1"
              defaultValue={draft.follow_up_days ?? ""}
              onChange={(e) =>
                change("follow_up", {
                  follow_up_days: e.target.value ? Math.round(Number(e.target.value)) : null,
                })
              }
            />
          </label>
        </div>
        {SECTIONS.map(([section, title]) => (
          <label key={section} className="field">
            <span><Icon name={NOTE_ICONS[section]} /> {title}</span>
            <textarea
              rows={1}
              value={draft[section].map((item) => item.text).join("\n")}
              onChange={(e) => change(section, { [section]: toItems(e.target.value) })}
            />
          </label>
        ))}
      </aside>

      <footer className="actionbar">
        <div className="status" role="status">
          {checkFailed && !upToDate ? (
            <>
              <strong>Could not check your changes.</strong>
              <button type="button" onClick={() => setAttempt((n) => n + 1)}>Retry</button>
            </>
          ) : !upToDate ? (
            <strong>Checking…</strong>
          ) : toFix > 0 ? (
            <>
              <strong className="bad">
                <Icon name="warn" /> {toFix} {toFix === 1 ? "item" : "items"} to review
              </strong>
              <span className="required">Check: {openFields.join(", ")}</span>
            </>
          ) : (
            <strong className="good">No red items left</strong>
          )}
          <small>Allergies and duplicates are checked only for medicines in our small table.</small>
        </div>
        <SaveAsUsual draft={draft} ready={ready} onSave={onSaveUsual} />
        <button type="button" className="primary" disabled={!ready} onClick={() => window.print()}>
          <Icon name="print" /> Approve &amp; print
        </button>
      </footer>

      <PrintPrescription draft={draft} ready={ready} />
    </>
  );
}

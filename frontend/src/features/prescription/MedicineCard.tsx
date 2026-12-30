import type { ReactNode } from "react";
import Icon from "../../shared/Icon";
import { said, type DraftMed } from "./draft";
import FlagList, { type FlagState } from "./FlagList";

type Props = {
  med: DraftMed;
  words: string[];
  flags: FlagState[];
  onChange: (field: string, patch: Partial<DraftMed>) => void;
  onRemove: () => void;
  onConfirm: (key: string) => void;
  play?: (at: number[]) => void;
};

// Flags about these are shown under their box. All others are listed above the boxes.
const INLINE = ["strength", "dose", "frequency", "food", "duration", "note"];

const toNumber = (text: string) => (text.trim() === "" ? null : Number(text));
const toWhole = (text: string) => (text.trim() === "" ? null : Math.round(Number(text)));

export default function MedicineCard({ med, words, flags, onChange, onRemove, onConfirm, play }: Props) {
  const open = flags.filter((f) => !f.confirmed);
  const level = open.some((f) => f.flag.level === "red") ? "red" : open.length ? "yellow" : "";

  /** A labelled control, with the words it was taken from until the doctor changes it. */
  // `second` is a box that shares a flag with the one before it, such as a unit.
  function field(
    label: string, name: string, at: number[], control: ReactNode, wide = false, second = false,
  ) {
    const mine = second ? [] : flags.filter((f) => f.flag.field === name);
    const bad = mine.find((f) => !f.confirmed);
    const source = med.edited.includes(name) ? "" : said(words, at);
    const today = med.origin?.changed.includes(name);
    const classes = [wide && "wide", bad && `has-${bad.flag.level}`, today && "today"];
    return (
      <div className={`field ${classes.filter(Boolean).join(" ")}`}>
        <label>
          <span>
            {label}
            {today && <b> · changed today</b>}
          </span>
          {control}
        </label>
        {source && (
          <small>
            heard “{source}”
            {play && (
              <button
                type="button"
                className="play"
                aria-label={`Play what was heard for ${label}`}
                onClick={() => play(at)}
              >
                <Icon name="play" />
              </button>
            )}
          </small>
        )}
        <FlagList flags={mine} onConfirm={onConfirm} />
      </div>
    );
  }

  return (
    <article className={`med ${level}`}>
      <header>
        <textarea
          rows={Math.max(1, Math.ceil(med.name.length / 28))}
          className="med-name"
          aria-label="Medicine name"
          placeholder="Medicine name"
          value={med.name}
          onChange={(e) => onChange("name", { name: e.target.value.replace(/\n/g, " ") })}
        />
        <select
          aria-label="Action"
          value={med.action}
          onChange={(e) => onChange("action", { action: e.target.value as DraftMed["action"] })}
        >
          <option value="start">Start</option>
          <option value="continue">Continue</option>
          <option value="stop">Stop</option>
          <option value="avoid">Avoid</option>
        </select>
        <button type="button" className="ghost" onClick={onRemove}>
          Remove
        </button>
      </header>
      {med.origin?.from_usual && (
        <p className="origin">
          <span className="tag">From your usual</span>
          {med.origin.heard && ` you said “${med.origin.heard}”`}
        </p>
      )}
      <FlagList flags={flags.filter((f) => !INLINE.includes(f.flag.field))} onConfirm={onConfirm} />
      <div className="fields">
        {field("Strength", "strength", med.strength_at,
          <input
            inputMode="decimal"
            defaultValue={med.strength_values.join(" + ")}
            onChange={(e) => {
              e.target.value = e.target.value.replace(/[^0-9.,+ ]/g, "");
              // "1,000" is a thousand; "2,5" is two and a half.
              const typed = e.target.value.replace(/,(?=\d{3}(\D|$))/g, "").replace(/,/g, ".");
              const values = typed.split("+").map(Number).filter((v) => v > 0);
              onChange("strength", { strength_values: values });
            }}
          />)}
        {field("Unit", "strength", [],
          <input
            placeholder="mg"
            value={med.strength_unit ?? ""}
            onChange={(e) => onChange("unit", { strength_unit: e.target.value || null })}
          />, false, true)}
        {field("Dose each time", "dose", med.dose_at,
          <input
            type="number" min="0" step="0.5"
            defaultValue={med.dose_qty ?? ""}
            onChange={(e) => onChange("dose", { dose_qty: toNumber(e.target.value) })}
          />)}
        {field("Dose unit", "dose", [],
          <input
            placeholder="tablet"
            value={med.dose_unit ?? ""}
            onChange={(e) => onChange("unit", { dose_unit: e.target.value || null })}
          />, false, true)}
        {field("Times a day", "frequency", med.freq_at,
          <input
            type="number" min="0" step="1"
            defaultValue={med.times_per_day ?? ""}
            onChange={(e) => onChange("frequency", { times_per_day: toNumber(e.target.value) })}
          />)}
        {field("Every … days", "frequency", [],
          <input
            type="number" min="1" step="1"
            defaultValue={med.every_n_days ?? ""}
            onChange={(e) => onChange("frequency", { every_n_days: toWhole(e.target.value) })}
          />, false, true)}
        {field("Food", "food", med.food_at,
          <select
            value={med.food ?? ""}
            onChange={(e) => onChange("food", { food: (e.target.value || null) as DraftMed["food"] })}
          >
            <option value="">—</option>
            <option value="before">Before food</option>
            <option value="after">After food</option>
            <option value="with">With food</option>
          </select>)}
        {field("Days", "duration", med.duration_at,
          <input
            type="number" min="1" step="1"
            defaultValue={med.duration_days ?? ""}
            onChange={(e) => onChange("duration", { duration_days: toWhole(e.target.value) })}
          />)}
        {field("Note (printed)", "note", med.other_at,
          <input value={med.note} maxLength={300} onChange={(e) => onChange("note", { note: e.target.value })} />, true)}
      </div>
      <label className="check">
        <input
          type="checkbox"
          checked={med.as_needed}
          onChange={(e) => onChange("frequency", { as_needed: e.target.checked })}
        />
        Only when needed
      </label>
    </article>
  );
}

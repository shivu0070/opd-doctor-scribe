// The draft the doctor edits: the model's reading plus what the doctor changed.
import type { AppliedUsual, Flag, Item, Med, Origin, Rx } from "../../shared/types";

export type DraftMed = Med & {
  id: number;
  note: string;
  edited: string[]; // fields that need no words: typed by the doctor or copied
  added?: boolean;
  origin?: Origin;
  assumedDose?: boolean; // "1" filled in by the app, not said
  touched?: string[]; // fields the doctor changed on screen
};
export type Section = "complaints" | "vitals" | "diagnosis" | "allergies" | "tests" | "advice";
export type Draft = Omit<Rx, "meds"> & { meds: DraftMed[]; edited: string[]; touched?: string[] };

export const SECTIONS: [Section, string][] = [
  ["complaints", "Complaints"],
  ["vitals", "Vitals"],
  ["diagnosis", "Diagnosis"],
  ["allergies", "Allergies"],
  ["tests", "Tests"],
  ["advice", "Advice"],
];

export function said(words: string[], at: number[]): string {
  return at.length === 2 ? words.slice(at[0], at[1] + 1).join(" ") : "";
}

export function toDraft(
  rx: Rx,
  words: string[],
  usual: AppliedUsual | null,
  assumedDose: number[],
): Draft {
  return {
    ...rx,
    edited: usual?.exempt ?? [],
    meds: rx.meds.map((med, id) => {
      const origin = usual?.origins[id];
      const line = origin?.from_usual
        ? fromUsual(med, origin, id)
        : { ...med, id, note: said(words, med.other_at), edited: [] as string[] };
      return { ...line, assumedDose: assumedDose.includes(id) };
    }),
  };
}

export function fromUsual(med: Med, origin: Origin, id: number): DraftMed {
  return { ...med, id, origin, note: origin.note, edited: [...origin.inherited] };
}

export function newMed(id: number): DraftMed {
  return {
    id, note: "", edited: [], added: true,
    name_at: [], name: "", action_at: [], action: "start", usual_line_id: null,
    strength_at: [], strength_values: [], strength_unit: null,
    dose_at: [], dose_qty: null, dose_unit: null,
    freq_at: [], times_per_day: null, every_n_days: null, as_needed: false,
    food_at: [], food: null, duration_at: [], duration_days: null, other_at: [],
  };
}

/** What the server should not ask evidence for. */
export function editedKeys(draft: Draft): string[] {
  const meds = draft.meds.flatMap((med, index) =>
    med.added ? [`${index}.*`] : med.edited.map((field) => `${index}.${field}`),
  );
  return [...draft.edited, ...meds];
}

export function toItems(text: string): Item[] {
  return text.split("\n").map((line) => ({ at: [], text: line }));
}

/** Identifies a flag so a confirmation stays with its line, even if other lines are removed. */
export function flagKey(draft: Draft, flag: Flag): string {
  const line = flag.med_index === null ? "page" : draft.meds[flag.med_index]?.id;
  return `${line}|${flag.field}|${flag.message}`;
}

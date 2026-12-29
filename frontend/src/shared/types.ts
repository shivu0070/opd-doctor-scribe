// Mirrors backend/models.

export type Med = {
  name_at: number[];
  name: string;
  action_at: number[];
  action: "start" | "continue" | "stop" | "avoid";
  usual_line_id: string | null;
  strength_at: number[];
  strength_values: number[];
  strength_unit: string | null;
  dose_at: number[];
  dose_qty: number | null;
  dose_unit: string | null;
  freq_at: number[];
  times_per_day: number | null;
  every_n_days: number | null;
  as_needed: boolean;
  food_at: number[];
  food: "before" | "after" | "with" | null;
  duration_at: number[];
  duration_days: number | null;
  other_at: number[];
};

export type Item = { at: number[]; text: string };

export type Rx = {
  usual_at: number[];
  usual_id: string | null;
  patient_age_at: number[];
  patient_age_years: number | null;
  vitals: Item[];
  allergies: Item[];
  complaints: Item[];
  diagnosis: Item[];
  meds: Med[];
  tests: Item[];
  advice: Item[];
  follow_up_at: number[];
  follow_up_days: number | null;
  unclear_at: number[][];
};

export type Flag = {
  level: "red" | "yellow";
  message: string;
  med_index: number | null;
  field: string;
};

export type SavedLine = Pick<
  Med,
  | "name" | "strength_values" | "strength_unit" | "dose_qty" | "dose_unit"
  | "times_per_day" | "every_n_days" | "as_needed" | "food" | "duration_days"
> & { line_id: string; action: "start" | "continue"; note: string };

export type SavedPrescription = {
  id: string;
  name: string;
  age_min: number;
  age_max: number;
  meds: SavedLine[];
  diagnosis: string[];
  tests: string[];
  advice: string[];
  follow_up_days: number | null;
};

export type AgeRange = { name: string; age_min: number; age_max: number };

export type Origin = {
  from_usual: boolean;
  heard: string;
  inherited: string[];
  changed: string[];
  note: string;
};

export type AppliedUsual = {
  id: string;
  age_range: AgeRange;
  said: string;
  origins: Origin[];
  left_out: { med: Med; origin: Origin }[];
  exempt: string[];
};

export type HeardWord = { text: string; start: number | null; end: number | null };

export type ExtractResponse = {
  words: string[];
  rx: Rx | null;
  flags: Flag[];
  unused_words: number[];
  usual: AppliedUsual | null;
  usual_missing: boolean;
  assumed_dose: number[];
  reading_flags: Flag[];
};

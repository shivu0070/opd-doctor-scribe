// Saved prescriptions stay in this browser. They are sent with a dictation so it can be read.
import type { SavedPrescription } from "../../shared/types";

const KEY = "doctor-scribe.usuals";

export function loadUsuals(): SavedPrescription[] {
  try {
    const stored = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(stored) ? stored.filter(isUsual) : [];
  } catch {
    return [];
  }
}

// A damaged entry is dropped, so it cannot blank the whole page.
function isUsual(entry: SavedPrescription | null): boolean {
  return (
    typeof entry?.id === "string" &&
    typeof entry.name === "string" &&
    [entry.meds, entry.diagnosis, entry.tests, entry.advice].every(Array.isArray)
  );
}

export function storeUsuals(usuals: SavedPrescription[]): boolean {
  try {
    localStorage.setItem(KEY, JSON.stringify(usuals));
    return true;
  } catch {
    return false;
  }
}

/** Made-up example so the feature can be tried at once. It is added only on a tap. */
export const EXAMPLE_USUAL: SavedPrescription = {
  id: "example-viral-fever",
  name: "Viral fever",
  age_min: 12,
  age_max: 60,
  meds: [
    {
      line_id: "1", name: "Paracetamol", action: "start", strength_values: [650],
      strength_unit: "mg", dose_qty: 1, dose_unit: "tablet", times_per_day: 3,
      every_n_days: null, as_needed: false, food: "after", duration_days: 3, note: "",
    },
    {
      line_id: "2", name: "Cough syrup", action: "start", strength_values: [],
      strength_unit: null, dose_qty: 10, dose_unit: "ml", times_per_day: 3,
      every_n_days: null, as_needed: false, food: null, duration_days: 3, note: "",
    },
  ],
  diagnosis: ["Viral fever"],
  tests: [],
  advice: ["Drink plenty of fluids"],
  follow_up_days: 3,
};

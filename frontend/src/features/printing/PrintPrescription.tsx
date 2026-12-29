import { createPortal } from "react-dom";
import { SECTIONS, type Draft, type DraftMed } from "../prescription/draft";
import "./print.css";

/** Only visible on paper. It prints nothing clinical while red items are open. */
export default function PrintPrescription({ draft, ready }: { draft: Draft; ready: boolean }) {
  return createPortal(
    <div className="print-sheet">
      {ready ? <Sheet draft={draft} /> : <p>Not approved. Fix the red items before printing.</p>}
    </div>,
    document.body,
  );
}

function Sheet({ draft }: { draft: Draft }) {
  const taking = draft.meds.filter((m) => m.action === "start" || m.action === "continue");
  const not = draft.meds.filter((m) => m.action === "stop" || m.action === "avoid");

  return (
    <>
      <header>
        <h1>Prescription</h1>
        <p>Date: {new Date().toLocaleDateString("en-IN")}</p>
      </header>
      <p>
        Patient: ______________________ &nbsp; Age: {draft.patient_age_years ?? "______"}
      </p>
      {SECTIONS.filter(([key]) => key !== "tests" && key !== "advice").map(([key, title]) => (
        <Line key={key} title={title} text={join(draft, key)} />
      ))}

      {taking.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>Medicine</th><th>Dose</th><th>How often</th><th>Duration</th>
            </tr>
          </thead>
          <tbody>
            {taking.map((med) => (
              <tr key={med.id}>
                <td>
                  <strong>{med.name}</strong> {strength(med)}
                  {med.action === "continue" && " (continue)"}
                  {med.note && <div>{med.note}</div>}
                </td>
                <td>{[med.dose_qty, med.dose_unit].filter((v) => v !== null).join(" ")}</td>
                <td>{[frequency(med), med.food && `${med.food} food`].filter(Boolean).join(", ")}</td>
                <td>{med.duration_days !== null && `${med.duration_days} days`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {not.map((med) => (
        <p key={med.id}>
          <strong>{med.action === "stop" ? "STOP" : "DO NOT TAKE"}:</strong> {med.name}{" "}
          {strength(med)} {med.note}
        </p>
      ))}

      <Line title="Tests" text={join(draft, "tests")} />
      <Line title="Advice" text={join(draft, "advice")} />
      {draft.follow_up_days !== null && (
        <Line title="Follow up" text={`after ${draft.follow_up_days} days`} />
      )}
      <p className="signature">Doctor's signature</p>
      <footer>Demo printout. Not a valid prescription.</footer>
    </>
  );
}

function join(draft: Draft, key: (typeof SECTIONS)[number][0]) {
  return draft[key].map((item) => item.text.trim()).filter(Boolean).join("; ");
}

function Line({ title, text }: { title: string; text: string }) {
  return text ? (
    <p>
      <strong>{title}:</strong> {text}
    </p>
  ) : null;
}

function strength(med: DraftMed) {
  // Brand names like "Dolo 650" already carry the number, so it is not printed twice.
  const inName = med.name.split(/\s+/);
  if (!med.strength_unit && med.strength_values.every((v) => inName.includes(String(v)))) return "";
  return [med.strength_values.join(" + "), med.strength_unit].filter(Boolean).join(" ");
}

function frequency(med: DraftMed) {
  const parts: string[] = [];
  if (med.times_per_day !== null) parts.push(`${med.times_per_day} times a day`);
  if (med.every_n_days !== null && med.every_n_days > 1) parts.push(`every ${med.every_n_days} days`);
  if (med.as_needed) parts.push("when needed");
  return parts.join(", ");
}

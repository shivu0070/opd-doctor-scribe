import type { SavedPrescription } from "../../shared/types";

type Props = {
  usuals: SavedPrescription[];
  onDelete: (id: string) => void;
  onAddExample: () => void;
};

export default function SavedPrescriptions({ usuals, onDelete, onAddExample }: Props) {
  return (
    <div id="usuals" popover="auto" className="sheet top">
      <h2>My usuals ({usuals.length})</h2>
      {usuals.length === 0 && (
        <>
          <p className="hint">Make a prescription, then save it. Or try a made-up one.</p>
          <button type="button" onClick={onAddExample}>Add example “Viral fever”</button>
        </>
      )}
      <ul className="usuals">
        {usuals.map((usual) => (
          <li key={usual.id}>
            <span>
              <strong>{usual.name}</strong> <small>ages {usual.age_min}–{usual.age_max}</small>
              <small>{usual.meds.map((med) => med.name).join(", ") || "No medicines"}</small>
            </span>
            <button type="button" className="ghost" onClick={() => onDelete(usual.id)}>Delete</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

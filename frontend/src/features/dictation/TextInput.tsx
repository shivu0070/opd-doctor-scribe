import type { ReactNode } from "react";
import { SAMPLE_CASES } from "./sampleCases";

type Props = {
  text: string;
  setText: (text: string) => void;
  busy: boolean;
  locked: boolean; // while recording, so typing and sample buttons are not overwritten
  onSubmit: (text: string) => void;
  children?: ReactNode; // the recorder
};

export default function TextInput({ text, setText, busy, locked, onSubmit, children }: Props) {

  return (
    <section className="card">
      <h2>
        <label htmlFor="dictation">Dictation</label>
      </h2>
      {children}
      <textarea
        id="dictation"
        rows={4}
        maxLength={6000}
        readOnly={locked}
        placeholder="Type or paste, for example: Dolo 650 din mein do baar, teen din."
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <div className="chips">
        <span>Try:</span>
        {SAMPLE_CASES.map((sample) => (
          <button key={sample.label} type="button" className="chip" disabled={locked} onClick={() => setText(sample.text)}>
            {sample.label}
          </button>
        ))}
      </div>
      <button className="primary block" disabled={busy || locked || !text.trim()} onClick={() => onSubmit(text)}>
        {busy ? "Reading…" : "Make prescription"}
      </button>
    </section>
  );
}

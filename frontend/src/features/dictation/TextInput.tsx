import type { ReactNode } from "react";
import Icon from "../../shared/Icon";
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
    <section className="col dictate">
      <div className="col-head">
        <h2><Icon name="mic" /> Dictation</h2>
        <p>Record or type a prescription, then generate it.</p>
      </div>
      {children}
      <div className="transcript">
        <label htmlFor="dictation">Transcript</label>
        <textarea
          id="dictation"
          rows={3}
          maxLength={6000}
          readOnly={locked}
          placeholder="Type or paste, for example: Dolo 650 din mein do baar, teen din."
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <Icon name="edit" />
      </div>
      <div className="chips">
        {SAMPLE_CASES.map((sample) => (
          <button key={sample.label} type="button" className="chip" disabled={locked} onClick={() => setText(sample.text)}>
            {sample.label}
          </button>
        ))}
      </div>
      <button className="primary block" disabled={busy || locked || !text.trim()} onClick={() => onSubmit(text)}>
        <Icon name="sparkle" /> {busy ? "Reading…" : "Generate prescription"}
      </button>
    </section>
  );
}

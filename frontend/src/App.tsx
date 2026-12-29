import { useRef, useState } from "react";
import Recorder, { type Clip } from "./features/dictation/Recorder";
import TextInput from "./features/dictation/TextInput";
import { joinWords, playSpan, playWhole } from "./features/dictation/audio";
import PrescriptionEditor from "./features/prescription/PrescriptionEditor";
import SavedPrescriptions from "./features/saved-prescriptions/SavedPrescriptions";
import { EXAMPLE_USUAL, loadUsuals, storeUsuals } from "./features/saved-prescriptions/storage";
import { extractPrescription } from "./shared/apiClient";
import type { ExtractResponse, SavedPrescription } from "./shared/types";

export default function App() {
  const [result, setResult] = useState<ExtractResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [usuals, setUsuals] = useState(loadUsuals);
  const reading = useRef(0); // gives each new draft a fresh editor
  const lastText = useRef("");
  const [text, setText] = useState("");
  const [clips, setClips] = useState<Clip[]>([]);

  async function read(text: string, useUsualId: string | null = null, saved = usuals) {
    lastText.current = text;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await extractPrescription(text, saved, useUsualId);
      reading.current += 1;
      setResult(response);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  function keep(next: SavedPrescription[]) {
    setUsuals(next);
    if (!storeUsuals(next)) setError("This browser would not store it. It lasts until you close the page.");
  }

  const recorded = joinWords(clips.flatMap((clip) => clip.words));
  // Times only fit the draft if its words are exactly the recorded ones.
  const fromAudio = clips.length > 0 && result?.words.join(" ") === recorded;

  function heard(clip: Clip, addMore: boolean) {
    const next = addMore ? [...clips, clip] : [clip];
    const transcript = joinWords(next.flatMap((c) => c.words));
    setClips(next);
    setText(transcript);
    if (transcript) read(transcript);
    else {
      setResult(null);
      setError("Nothing clinical heard. Try again or type.");
    }
  }

  const applied = result?.usual && usuals.find((u) => u.id === result.usual?.id);

  return (
    <>
      <header className="topbar">
        <span className="logo" aria-hidden="true">℞</span>
        <div>
          <h1>OPD Doctor Scribe</h1>
          <p>Say what is different. Check. Print.</p>
        </div>
      </header>
      <main>
        <p className="demo">Demo only. Do not enter real patient details.</p>
        <TextInput text={text} setText={setText} busy={busy} onSubmit={(value) => read(value)}>
          <Recorder busy={busy} canAddMore={clips.length > 0 && text === recorded} onHeard={heard} />
          {clips.length > 0 && text === recorded && (
            <div className="chips">
              {clips.map((clip, index) => (
                <button key={index} type="button" className="chip" onClick={() => playWhole(clip)}>
                  ▶ Play recording{clips.length > 1 ? ` ${index + 1}` : ""}
                </button>
              ))}
            </div>
          )}
        </TextInput>
        <SavedPrescriptions
          usuals={usuals}
          onDelete={(id) => keep(usuals.filter((u) => u.id !== id))}
          onAddExample={() => keep([...usuals, EXAMPLE_USUAL])}
        />
        {error && <p className="error" role="alert">{error}</p>}
        {result && !result.rx && <p className="card">Nothing clinical heard.</p>}

        {result?.usual && (
          <p className="banner">
            <span>
              Using your usual <strong>{applied ? applied.name : result.usual.age_range.name}</strong>
              {result.usual.said && ` because you said “${result.usual.said}”`}.
            </span>
            <button type="button" onClick={() => read(lastText.current, null, [])}>
              Don't use it
            </button>
          </p>
        )}
        {result?.usual_missing && (
          <div className="banner">
            <span>
              You asked for a saved prescription, but none matched.
              {usuals.length === 0 && " You have none saved yet."}
            </span>
            {usuals.map((usual) => (
              <button key={usual.id} type="button" onClick={() => read(lastText.current, usual.id)}>
                Use {usual.name}
              </button>
            ))}
          </div>
        )}

        {result?.rx && (
          <PrescriptionEditor
            key={reading.current}
            result={{ ...result, rx: result.rx }}
            play={fromAudio ? (at) => playSpan(clips, at) : undefined}
            onSaveUsual={(usual) =>
              keep([...usuals.filter((u) => u.name.toLowerCase() !== usual.name.toLowerCase()), usual])
            }
          />
        )}
      </main>
    </>
  );
}

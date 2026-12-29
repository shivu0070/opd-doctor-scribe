import { useEffect, useRef, useState } from "react";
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
  const [recording, setRecording] = useState(false); // from the mic opening until the words are back
  const latest = useRef(0); // only the newest request may change the screen
  const draftColumn = useRef<HTMLDivElement>(null);
  const [usuals, setUsuals] = useState(loadUsuals);
  const reading = useRef(0); // gives each new draft a fresh editor
  const lastText = useRef("");
  const [text, setText] = useState("");
  const [clips, setClips] = useState<Clip[]>([]);

  async function read(text: string, useUsualId: string | null = null, saved = usuals) {
    const request = ++latest.current;
    lastText.current = text;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const response = await extractPrescription(text, saved, useUsualId);
      if (request !== latest.current) return; // a newer dictation replaced this one
      reading.current += 1;
      setResult(response);
    } catch (failure) {
      if (request !== latest.current) return;
      setError(failure instanceof Error ? failure.message : "Something went wrong.");
    } finally {
      if (request === latest.current) setBusy(false);
    }
  }

  function keep(next: SavedPrescription[]) {
    setUsuals(next);
    if (!storeUsuals(next)) setError("This browser would not store it. It lasts until you close the page.");
  }

  const recorded = joinWords(clips.flatMap((clip) => clip.words));
  // Times only fit the draft if its words are exactly the recorded ones.
  const fromAudio = clips.length > 0 && result?.words.join(" ") === recorded;

  // On a phone the result is below the input, so bring it into view.
  useEffect(() => {
    if ((result || error) && window.matchMedia("(max-width: 59.99rem)").matches) {
      draftColumn.current?.scrollIntoView({ block: "start", behavior: "smooth" });
    }
  }, [result, error]);

  // A draft made from other words must not be printed as if it were these.
  const outdated = result !== null && text !== lastText.current;

  function heard(clip: Clip, addMore: boolean) {
    const next = addMore ? [...clips, clip] : [clip];
    const transcript = joinWords(next.flatMap((c) => c.words));
    if (!transcript) {
      setError("Nothing clinical heard. Try again or type.");
      return;
    }
    setClips(next);
    setText(transcript);
    read(transcript);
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
        <p className="demo">Demo only. Do not enter real patient details.</p>
      </header>
      <main>
        <div className="input-col">
        <TextInput text={text} setText={setText} busy={busy} locked={recording} onSubmit={(value) => read(value)}>
          <Recorder busy={busy} canAddMore={clips.length > 0 && text === recorded} onHeard={heard} onActive={setRecording} />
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
        </div>
        <div className="draft-col" ref={draftColumn}>
        {outdated && (
          <p className="error" role="alert">
            The dictation changed after this draft was made. Make the prescription again to print.
          </p>
        )}
        {!result && !error && (
          <div className="card empty" role="status">
            <strong>{busy ? "Reading the dictation…" : "The prescription appears here"}</strong>
            {busy ? "Two readings are being compared." : "Record, type or pick an example, then check the draft."}
          </div>
        )}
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
            outdated={outdated}
            play={fromAudio ? (at) => playSpan(clips, at) : undefined}
            onSaveUsual={(usual) =>
              keep([...usuals.filter((u) => u.name.toLowerCase() !== usual.name.toLowerCase()), usual])
            }
          />
        )}
        </div>
      </main>
    </>
  );
}

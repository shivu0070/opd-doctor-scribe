import { useEffect, useRef, useState } from "react";
import { transcribeAudio } from "../../shared/apiClient";
import type { HeardWord } from "../../shared/types";

export type Clip = { audio: Blob; words: HeardWord[] };

// The speech service takes at most 30 seconds in one request.
const MAX_SECONDS = 28;

type Props = {
  busy: boolean;
  canAddMore: boolean;
  onHeard: (clip: Clip, addMore: boolean) => void;
  onActive: (active: boolean) => void;
};

export default function Recorder({ busy, canAddMore, onHeard, onActive }: Props) {
  const [state, setState] = useState<"idle" | "starting" | "recording" | "transcribing">("idle");
  const [seconds, setSeconds] = useState(0);
  const [problem, setProblem] = useState("");
  const [failed, setFailed] = useState<{ audio: Blob; addMore: boolean } | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const report = useRef(onHeard);
  report.current = onHeard;

  useEffect(() => onActive(state !== "idle"), [state, onActive]);

  useEffect(() => {
    if (state !== "recording") return;
    const started = Date.now();
    const timer = setInterval(() => {
      const passed = Math.floor((Date.now() - started) / 1000);
      setSeconds(passed);
      if (passed >= MAX_SECONDS) recorder.current?.stop();
    }, 250);
    return () => clearInterval(timer);
  }, [state]);

  async function start(addMore: boolean) {
    setProblem("");
    setFailed(null);
    setSeconds(0);
    setState("starting");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const type = ["audio/webm", "audio/mp4"].find((t) => MediaRecorder.isTypeSupported(t));
      const next = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
      const parts: Blob[] = [];
      next.ondataavailable = (event) => parts.push(event.data);
      next.onstop = () => {
        stream.getTracks().forEach((track) => track.stop()); // releases the mic
        const audioType = (next.mimeType || type || "audio/webm").split(";")[0];
        transcribe(new Blob(parts, { type: audioType }), addMore);
      };
      next.start();
      recorder.current = next;
      setState("recording");
    } catch {
      setState("idle");
      setProblem("The mic is not available. Allow it in the browser, or type below.");
    }
  }

  async function transcribe(audio: Blob, addMore: boolean) {
    setState("transcribing");
    setProblem("");
    try {
      const { words } = await transcribeAudio(audio);
      setFailed(null);
      report.current({ audio, words }, addMore);
    } catch (failure) {
      setFailed({ audio, addMore }); // keep the audio so nothing has to be said again
      setProblem(failure instanceof Error ? failure.message : "Could not transcribe.");
    } finally {
      setState("idle");
    }
  }

  return (
    <div className="recorder">
      {state === "recording" ? (
        <button type="button" className="mic live" onClick={() => recorder.current?.stop()}>
          ■ Stop · {seconds}s of {MAX_SECONDS}s
        </button>
      ) : (
        <>
          <button type="button" className="mic" disabled={busy || state !== "idle"} onClick={() => start(false)}>
            {state === "transcribing" ? "Transcribing…" : "🎤 Record"}
          </button>
          {canAddMore && (
            <button type="button" disabled={busy || state !== "idle"} onClick={() => start(true)}>
              + Add more
            </button>
          )}
        </>
      )}
      {problem && (
        <p className="error" role="alert">
          {problem}{" "}
          {failed && (
            <button type="button" onClick={() => transcribe(failed.audio, failed.addMore)}>
              Try again
            </button>
          )}
        </p>
      )}
      {canAddMore && (
        <p className="hint">“Add more” reads everything again, so edit the draft after you finish.</p>
      )}
    </div>
  );
}

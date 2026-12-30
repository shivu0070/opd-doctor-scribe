import { useEffect, useRef, useState } from "react";
import Icon from "../../shared/Icon";
import { transcribeAudio } from "../../shared/apiClient";
import type { HeardWord } from "../../shared/types";

export type Clip = { audio: Blob; words: HeardWord[] };

// The speech service takes at most 30 seconds in one request.
const MAX_SECONDS = 28;
const BARS = 18;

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
  const [level, setLevel] = useState(0); // how many bars the voice lights
  const stopMeter = useRef(() => {});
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

  // Shows the doctor that the mic is picking up sound. Recording works without it.
  function meter(stream: MediaStream) {
    try {
      const context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 256;
      context.createMediaStreamSource(stream).connect(analyser);
      const samples = new Uint8Array(analyser.fftSize);
      const timer = setInterval(() => {
        analyser.getByteTimeDomainData(samples);
        const peak = Math.max(...samples.map((s) => Math.abs(s - 128))) / 128;
        setLevel(Math.round(Math.min(peak * 2.5, 1) * BARS));
      }, 100);
      stopMeter.current = () => {
        stopMeter.current = () => {};
        clearInterval(timer);
        context.close();
        setLevel(0);
      };
    } catch {
      // no meter on this browser
    }
  }

  useEffect(() => () => stopMeter.current(), []);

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
        stopMeter.current();
        stream.getTracks().forEach((track) => track.stop()); // releases the mic
        const audioType = (next.mimeType || type || "audio/webm").split(";")[0];
        transcribe(new Blob(parts, { type: audioType }), addMore);
      };
      next.start();
      recorder.current = next;
      meter(stream);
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

  const live = state === "recording";
  const idle = state === "idle";

  return (
    <div className="recorder">
      {canAddMore && (
        <button type="button" className="add-more" disabled={busy || !idle} onClick={() => start(true)}>
          <Icon name="plus" /> Add more
        </button>
      )}
      <div className={`rings ${live ? "live" : ""}`}>
        <button
          type="button"
          className="mic"
          aria-label={live ? "Stop recording" : "Record"}
          disabled={!live && (busy || !idle)}
          onClick={() => (live ? recorder.current?.stop() : start(false))}
        >
          <Icon name={live ? "stop" : "mic"} />
        </button>
      </div>
      <p className="mic-label" role="status">
        {live ? "Tap to stop" : state === "transcribing" ? "Transcribing…" : "Tap to record"}
      </p>
      <div className="meter">
        <span className="bars" aria-hidden="true">
          {Array.from({ length: BARS }, (_, i) => (
            <i key={i} className={i < level ? "on" : ""} />
          ))}
        </span>
        <span>
          00:{String(seconds).padStart(2, "0")} / 00:{MAX_SECONDS}
        </span>
      </div>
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

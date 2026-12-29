// Playback of a recording. It stays in this page's memory and is never saved.
import type { HeardWord } from "../../shared/types";
import type { Clip } from "./Recorder";

const PADDING_SECONDS = 0.25;
let context: AudioContext | null = null;
let playing: AudioBufferSourceNode | null = null;

export const joinWords = (words: HeardWord[]) => words.map((w) => w.text).join(" ");

// Decoding first makes seeking work for both WebM (Android) and MP4 (iPhone).
async function play(audio: Blob, from = 0, to?: number) {
  context ??= new AudioContext();
  await context.resume();
  const buffer = await context.decodeAudioData(await audio.arrayBuffer());
  playing?.stop();
  playing = context.createBufferSource();
  playing.buffer = buffer;
  playing.connect(context.destination);
  const start = Math.max(from - PADDING_SECONDS, 0);
  playing.start(0, start, to === undefined ? undefined : to + PADDING_SECONDS - start);
}

export function playWhole(clip: Clip) {
  play(clip.audio);
}

/** Plays words [first, last], counted across all clips. */
export function playSpan(clips: Clip[], at: number[]) {
  let before = 0;
  for (const clip of clips) {
    if (at[0] < before + clip.words.length) {
      const first = clip.words[at[0] - before];
      const last = clip.words[Math.min(at[1] - before, clip.words.length - 1)];
      if (first?.start != null && last?.end != null) play(clip.audio, first.start, last.end);
      else play(clip.audio);
      return;
    }
    before += clip.words.length;
  }
}

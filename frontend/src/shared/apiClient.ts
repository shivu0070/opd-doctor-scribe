import type { AgeRange, ExtractResponse, Flag, HeardWord, Rx, SavedPrescription } from "./types";

export function extractPrescription(
  text: string,
  usuals: SavedPrescription[],
  useUsualId: string | null = null,
): Promise<ExtractResponse> {
  return post("/api/extract", { text, usuals, use_usual_id: useUsualId });
}

export function checkPrescription(
  words: string[],
  rx: Rx,
  edited: string[],
  ageRange: AgeRange | null,
  assumedDose: number[],
): Promise<{ flags: Flag[] }> {
  const body = { words, rx, edited, age_range: ageRange, assumed_dose: assumedDose };
  return post("/api/check", body);
}

export function transcribeAudio(audio: Blob): Promise<{ words: HeardWord[] }> {
  return send("/api/transcribe", audio.type, audio);
}

function post<T>(url: string, payload: unknown): Promise<T> {
  return send(url, "application/json", JSON.stringify(payload));
}

async function send<T>(url: string, type: string, body: BodyInit): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": type },
    body,
    signal: AbortSignal.timeout(45_000),
  }).catch((failure) => {
    if (failure?.name === "TimeoutError") throw new Error("The server took too long. Try again.");
    throw new Error("Could not reach the server.");
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${response.status}).`;
    throw new Error(detail);
  }
  return response.json().catch(() => {
    throw new Error("The server sent an unreadable reply. Try again.");
  });
}

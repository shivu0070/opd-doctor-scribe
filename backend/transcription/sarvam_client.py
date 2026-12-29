"""The only file that talks to Sarvam."""

import os

import httpx

from backend import config
from backend.models.requests import HeardWord


class TranscriptionError(Exception):
    """The audio could not be turned into text. The message is safe to show."""


ERROR_MESSAGES = {
    402: "The speech service's free credit is used up.",
    403: "The speech key was rejected.",
    429: "The speech service is busy. Try again in a minute.",
}


def transcribe(audio: bytes, content_type: str) -> list[HeardWord]:
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        raise TranscriptionError("No speech key is set on the server.")

    media_type = content_type.split(";")[0].strip()
    extension = media_type.split("/")[-1]
    for attempt in (1, 2):  # one retry
        try:
            response = httpx.post(
                config.SARVAM_STT_URL,
                headers={"api-subscription-key": key},
                files={"file": (f"dictation.{extension}", audio, media_type)},
                data={
                    "model": config.SARVAM_STT_MODEL,
                    # Numbers come as digits and English words in Latin letters.
                    "mode": "codemix",
                    "language_code": "unknown",
                    "timestamp_granularity": "word",
                },
                timeout=config.STT_TIMEOUT_SECONDS,
            )
        except httpx.HTTPError as error:
            if attempt == 2:
                raise TranscriptionError("Could not reach the speech service.") from error
            continue
        if response.status_code < 500 and response.status_code != 429:
            break

    if response.status_code != 200:
        print(f"Sarvam {response.status_code}: {response.text[:500]}")
        raise TranscriptionError(
            ERROR_MESSAGES.get(
                response.status_code, f"The speech service returned error {response.status_code}."
            )
        )
    try:
        reply = response.json()
        words = [
            # One entry is one word, so that word numbers stay lined up with the times.
            HeardWord(text="".join(w["text"].split()), start=w["start"], end=w["end"])
            for w in reply.get("words") or []
        ]
        if not words:
            words = [HeardWord(text=text) for text in (reply.get("transcript") or "").split()]
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise TranscriptionError("The speech reply was not understood.") from error
    return [word for word in words if word.text]

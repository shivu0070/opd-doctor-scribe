"""POST /api/transcribe: the request body is the audio. Nothing is stored."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from backend.config import MAX_AUDIO_BYTES
from backend.models.requests import TranscribeResponse
from backend.transcription import sarvam_client

router = APIRouter()


@router.post("/transcribe")
async def transcribe(request: Request) -> TranscribeResponse:
    content_type = request.headers.get("content-type", "")
    if not content_type.startswith("audio/"):
        raise HTTPException(status_code=415, detail="Send audio.")
    audio = await request.body()
    if not audio:
        raise HTTPException(status_code=400, detail="The recording is empty.")
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="The recording is too long.")
    try:
        words = await run_in_threadpool(sarvam_client.transcribe, audio, content_type)
    except sarvam_client.TranscriptionError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    return TranscribeResponse(words=words)

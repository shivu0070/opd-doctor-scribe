"""POST /api/extract"""

from fastapi import APIRouter, HTTPException

from backend.extraction.extract_prescription import extract_prescription
from backend.extraction.llm_client import LLMError
from backend.models.requests import ExtractRequest, ExtractResponse

router = APIRouter()


@router.post("/extract")
def extract(request: ExtractRequest) -> ExtractResponse:
    try:
        return extract_prescription(request.text, request.usuals, request.use_usual_id)
    except LLMError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

"""POST /api/check: re-runs the checks after the doctor edits the draft."""

from fastapi import APIRouter

from backend.models.requests import CheckRequest, CheckResponse
from backend.safety_checks.run_all_checks import run_all_checks

router = APIRouter()


@router.post("/check")
def check(request: CheckRequest) -> CheckResponse:
    flags = run_all_checks(
        request.words,
        request.rx,
        frozenset(request.edited),
        request.age_range,
        request.assumed_dose,
    )
    return CheckResponse(flags=flags)

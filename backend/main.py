"""Creates the FastAPI app."""

from fastapi import FastAPI

from backend.routes import check, extract, transcribe

app = FastAPI(title="OPD Doctor Scribe")
app.include_router(extract.router, prefix="/api")
app.include_router(check.router, prefix="/api")
app.include_router(transcribe.router, prefix="/api")

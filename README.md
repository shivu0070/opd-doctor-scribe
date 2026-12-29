# OPD Doctor Scribe

Turns a doctor's dictation into a draft prescription that can be edited and printed. Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Assumptions and limits: [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md).

**Demo only. Do not enter real patient details.** Two AI readings are compared and code flags problems. Allergies and duplicates are checked only for medicines in a small table that no doctor has reviewed.

## Run locally (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # then add your Gemini and Sarvam keys
.venv\Scripts\python -m uvicorn backend.main:app --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

## Test

```powershell
.venv\Scripts\python -m pytest                                      # free
.venv\Scripts\python -m tests.consultations.run_consultations       # real LLM calls
```

## Deploy

Import the folder into Vercel and set `GEMINI_API_KEY` and `SARVAM_API_KEY` in the project's environment
settings. There is no rate limit yet, so anyone with the link can use up the free limit.

## Test results (28 December 2026)

30 made-up typed consultations, one run after the fixes. The prompts were tuned
on these same cases, so this is not a measure of how it does on new dictation.
Voice is not covered.

| Measure | Both readings | LLM 1 alone |
|---|---|---|
| Passed | 29 of 30 | 29 of 30 |
| Invented medicine or dose | 1 | 1 |
| Wrong value shown without a flag | 0 | 0 |
| Planted problems missed | 0 | 0 |
| Clean cases with a red flag | 2 of 24 | 1 of 24 |

The failure: a medicine a relative asked for and the doctor refused is still listed
as "avoid". With both readings it is red; with LLM 1 alone it is not flagged.

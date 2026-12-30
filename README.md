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

## Test results (30 December 2026)

72 made-up typed consultations, one run. The prompts and checks were changed
after earlier failures on many of these cases, so this is not a measure of how it
does on new dictation.

| Measure | Both readings | LLM 1 alone |
|---|---|---|
| Passed | 68 of 72 | 68 of 72 |
| Invented medicine or dose | 2 | 0 |
| Wrong value shown without a flag | 2 | 3 |
| Planted problems missed | 1 | 1 |
| Clean cases with a red flag | 10 of 60 | 5 of 60 |

With both readings, the four failures: two "do not take" instructions ("no
antibiotics", "no painkillers like brufen") left out without a flag, two
medicines from pharmacy counter talk with no doctor (flagged red), and one
expected warning that was not raised. Check that anything you told the patient to
avoid is on the draft.

Voice was tried only with computer-generated speech. In noise, speech-to-text
turned two medicine names into other real medicines, marked only yellow. Read the
"Heard" text and play the audio back before approving.

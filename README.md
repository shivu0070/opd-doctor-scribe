# Dr. Scribble: an OPD doctor scribe

A doctor says the prescription in Hinglish or English. The app drafts it, marks what is doubtful, and prints it after the doctor has checked it.

**Live demo:** https://opd-doctor-scribe-theta.vercel.app/

**Demo only. Do not enter real patient details.**

## Try it

1. Tap the mic and dictate, type in the Transcript box, or pick an example.
2. Press **Generate prescription**.
3. Fix or confirm everything marked red.
4. Press **Approve & print**.

Things worth trying:

- `Paracetamol 500, nahi, 650, ek goli din mein do baar, teen din.` (a correction)
- `Penicillin se allergy hai. Augmentin 625 ek goli din mein do baar paanch din.` (an allergy)
- `Augmentin rehne do, uski jagah Azithral 500 din mein ek baar teen din.` (a change of mind)
- `Azithromycin de do.` (missing details are left blank, not guessed)

## How it works

```mermaid
flowchart TD
    A[Voice] --> B[Speech to text: Sarvam saaras v4]
    T[Typed text] --> C[Numbered words]
    B --> C
    C --> D[Reading 1: gemini-3.5-flash-lite]
    C --> E[Reading 2: gemini-3.1-flash-lite]
    D --> F[Code checks and compares]
    E --> F
    F --> G[Editable draft with red and yellow flags]
    G --> H[Doctor fixes, confirms and prints]
```

1. **Every word is numbered.** Both AI models must say which words each value came from, so code can check it against what was actually said.
2. **Two models read separately.** If they disagree on a medicine, strength, dose, frequency, duration or follow-up, it turns red.
3. **Code checks the result.** No AI is used for these checks:
   - a value with no words behind it, or a strength that differs from the spoken digits
   - a missing dose or frequency
   - an unlikely strength or daily dose
   - a stated allergy against a small medicine table (41 entries), and the same ingredient twice
4. **The doctor decides.** Red blocks printing until it is edited or confirmed. Yellow only warns. No flag means "no problem found", not "correct".

One value is filled in without being said: a strength with no dose ("500 mg twice a day") means one tablet, marked yellow.

**Built for repeat use:** an approved prescription can be saved as "my usual" for an age range. Next time, "viral fever, my usual, no cough syrup" copies it and applies only the changes. It is stored in the browser.

## Accuracy

Measured on 30 December 2026 with made-up consultations, not real patients.

### 72 test cases (in this repo)

The prompts and checks were changed after earlier failures on many of these cases, so this is not a measure of how it does on new dictation.

| Measure | Both readings | Reading 1 alone |
|---|---|---|
| Passed | 68 of 72 | 68 of 72 |
| Invented medicine or dose | 2 | 0 |
| Wrong value shown without a flag | 2 | 3 |
| Planted problems missed | 1 | 1 |
| Clean cases with a red flag | 10 of 60 | 5 of 60 |

The four failures with both readings: two "do not take" instructions left out without a flag, two medicines taken from pharmacy counter talk with no doctor (flagged red), and one expected warning that was not raised.

### 22 harder cases, written before the last prompt change

A stricter check of each model on its own, run once. These cases and their scorer are not in the repo, and one fix was informed by one of them.

| Model | Old prompt | Current prompt |
|---|---|---|
| gemini-3.5-flash-lite | 15 of 22 | 21 of 22 |
| gemini-3.1-flash-lite | 14 of 22 | 20 of 22 |

### Not measured

- Speech-to-text on real voices, Indian accents or a noisy clinic. Voice was tried only with computer-generated speech.
- Whether a real doctor finds it quicker than writing.

A draft usually took 4 to 10 seconds on the live app, and about 25 seconds when the free AI service was busy.

## Known limits

- A "do not take" instruction can be left out without any warning.
- Allergies and duplicates are checked only for medicines in the table, which no doctor or pharmacist has reviewed.
- Half-tablet doses and units (mg, g, ml) are checked less strictly than other values.
- If speech-to-text hears a different real medicine, both readings will agree on it. Read the "Heard" text before approving.
- Free AI services can be busy or hit their limit. With one reading, each medicine must be confirmed.
- No login, patient records, drug-interaction checks, dose suggestions or rate limit.

More in [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md). The plan written before building is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and parts of it differ from what was built.

## Code

| Folder | What is in it |
|---|---|
| `backend/extraction/` | Prompt, AI calls, combining the two readings |
| `backend/safety_checks/` | The code checks and the comparison |
| `backend/transcription/` | Speech-to-text and word numbering |
| `frontend/src/` | React screen and printing |
| `tests/` | Unit tests and the 72 consultation cases |

FastAPI backend that keeps no patient data, React and TypeScript frontend, hosted on Vercel.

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
.venv\Scripts\python -m pytest                                      # no AI calls
.venv\Scripts\python -m tests.consultations.run_consultations       # saved AI replies
.venv\Scripts\python -m tests.consultations.run_consultations --fresh  # asks the models again
```

## Deploy

Import the folder into Vercel and set `GEMINI_API_KEY` and `SARVAM_API_KEY` in the project's environment settings. Redeploy after changing a key.

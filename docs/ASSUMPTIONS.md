# Assumptions and limits

Written on 30 December 2026.

## About the doctor

- A general physician in a busy OPD dictates a short note (under 30 seconds per recording, more can be added) at the end of a visit. No doctor has been asked yet.
- They speak Hinglish or English, change their mind mid-sentence, and are sometimes interrupted.
- They will come back after day one only if checking the draft is quicker than writing it. So the draft is editable, doubtful items are marked where they are, and repeat prescriptions can be saved as "my usual".
- They read the draft before printing. The app drafts, the doctor decides.
- The patient's name is written by hand on the printout. The app does not ask for it.

## Choices the app makes

- A strength with no dose ("500 mg twice a day") means one tablet or capsule. It is marked yellow. This is the only value filled in without being said.
- A correction ("500, nahi, 650") means the last value.
- "Rehne do" (drop it) means the medicine is left off. It is not printed as "do not take".
- Two AI readings are compared and code checks their values against the words heard. A red item blocks printing until it is fixed or confirmed.
- No red item means "no problem found", not "correct".

## Known gaps

- A "do not take" instruction can be left out without any warning. It happened twice in 72 test cases.
- Allergies and duplicates are checked only for 41 medicines in a table that no doctor or pharmacist has reviewed. A brand outside it is not matched to an allergy.
- Check doses of half a tablet and units (mg, g, ml). They are checked less strictly than other values.
- If speech-to-text hears a different real medicine, both readings will agree on the wrong one. Read the "Heard" text before approving.
- Tested on made-up typed cases (68 of 72 passed, and the prompts were tuned on many of them). Voice was tried only with computer-generated speech.

## Demo limits

- Free AI services: they can be slow or busy. With only one reading, each medicine must be confirmed. With none, try again or fill the draft by hand.
- Audio goes to Sarvam and text goes to Google, whose free tier may use what is sent. Do not enter real patient details.
- No login, patient records, drug-interaction checks, dose suggestions or rate limit.
- Saved prescriptions stay in the browser they were made in.

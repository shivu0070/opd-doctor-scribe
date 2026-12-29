# Assumptions and limits

Written on 29 December 2026.

## Assumptions about the user

- A general physician will dictate for 15-20 seconds at the end of a visit. No doctor has been asked yet.
- They dictate in Hinglish or English, in one clinic, on one phone or laptop with a printer.
- They read the draft before printing. Audio replay and approval are the protection against mistakes.

## Assumptions the app makes

- A spoken strength with no dose ("500 mg twice a day") means one tablet or capsule. It is marked yellow.
- "Two times a day" is a frequency, never a dose.
- A correction ("500, nahi, 650") means the last value.
- A medicine that is not in the table is kept as spoken. Allergies and duplicates are not checked for it.
- A match between the two AI readings means "no problem found", not "correct".

## What has not been checked

- **Medicine table:** 40 entries written from general knowledge. No doctor or pharmacist has reviewed it.
- **Speech-to-text:** accuracy on Indian brand names and in a noisy clinic has not been measured. If it hears the
  wrong medicine, both readings will agree on the wrong one.
- **Tests:** 72 made-up typed cases, and the prompts were tuned on many of them. Voice was tried only with
  computer-generated speech, not real people or real accents.
- **Phone:** layout checked in a 375 px wide emulated screen. Recording on a real Android phone or iPhone needs the
  live HTTPS link.

## Limits of the free services

- Either AI reading can be slow or busy. With one reading, each medicine line must be confirmed. With neither, the
  draft is blank and is filled by hand or tried again.
- Both readings come from Google, so they can fail together or make the same mistake.
- Audio goes to Sarvam and text goes to Google. Google's free tier terms allow it to use what is sent, so real
  patient details must not be entered.

## Not built

- Login, patient records, billing, dose suggestions and drug-interaction checks.
- A rate limit: anyone with the public link can use up the free limit.
- The Hindi patient slip.

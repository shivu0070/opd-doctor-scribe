"""Settings. Keys come from the environment, or from .env on a local machine."""

from dotenv import load_dotenv

load_dotenv()

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
STRONG_MODEL = "gemini-3.5-flash-lite"
STRONG_MODEL_THINKING = "minimal"
# Second, independent reading. Same company as the first until another free key is added.
SECOND_MODEL = "gemini-3.1-flash-lite"
LLM_MAX_TOKENS = 4096
# A normal reply takes about 2 s. The free tier is sometimes busy or stalls, so each
# reading gets a few short attempts inside one time limit.
LLM_TIMEOUT_SECONDS = 9.0  # one attempt
LLM_ATTEMPTS = 3
LLM_DEADLINE_SECONDS = 24.0  # all attempts of one reading
MAX_TRANSCRIPT_CHARS = 6000

SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
SARVAM_STT_MODEL = "saaras:v4"
STT_TIMEOUT_SECONDS = 20.0
MAX_AUDIO_BYTES = 4_000_000


import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)
GEMINI_MODEL2 = os.getenv("GEMINI_MODEL2", "").strip()

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing")

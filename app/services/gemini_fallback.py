import logging

from google.genai import errors

from app.config import GEMINI_MODEL, GEMINI_MODEL2

logger = logging.getLogger(__name__)


def generate_content(client, **kwargs):
    """Return the response and model used, retrying quota/capacity failures once."""
    try:
        return client.models.generate_content(model=GEMINI_MODEL, **kwargs), GEMINI_MODEL
    except errors.APIError as exc:
        if exc.code not in (429, 503) or not GEMINI_MODEL2 or GEMINI_MODEL2 == GEMINI_MODEL:
            raise
        logger.warning("Gemini model %s unavailable (HTTP %s); using fallback model %s", GEMINI_MODEL, exc.code, GEMINI_MODEL2)
        return client.models.generate_content(model=GEMINI_MODEL2, **kwargs), GEMINI_MODEL2

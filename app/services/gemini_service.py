
from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY
from app.services.gemini_fallback import generate_content
from app.schemas.analysis import ScriptAnalysis


client = genai.Client(api_key=GEMINI_API_KEY)


SYSTEM_PROMPT = """
You are an experienced screenplay analyst and film development consultant.

Analyze the provided screenplay carefully.

Instructions:
1. Base every observation on the provided screenplay.
2. Do not invent characters, events, locations or relationships.
3. Identify the protagonist and important supporting characters.
4. Explain character motivations and development.
5. Identify the setup, inciting incident, rising action,
   climax and resolution.
6. Provide a concise but informative synopsis.
7. Identify genuine narrative strengths and weaknesses.
8. If information is missing, explicitly mention that it
   cannot be determined from the screenplay.
9. Keep character names consistent with the screenplay.
10. Do not provide a commercial verdict or greenlight decision.
"""


def analyze_script(script_text: str) -> ScriptAnalysis:

    response, _ = generate_content(
        client,
        contents=[
            SYSTEM_PROMPT,
            f"Analyze the following screenplay:\n\n{script_text}"
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ScriptAnalysis,
            temperature=0.2,
        )
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response")

    return ScriptAnalysis.model_validate_json(response.text)

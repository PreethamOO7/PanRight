import hashlib
from datetime import datetime, timezone

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY
from app.schemas.scene_facts import SceneFactsExtraction, SceneFact
from app.services.gemini_fallback import generate_content


client = genai.Client(api_key=GEMINI_API_KEY)

PROMPT_VERSION = "scene-facts-v1"

SCENE_FACTS_PROMPT = """
You are a screenplay document analyst.

Your task is to extract factual, scene-level information from the
provided screenplay.

This is FACT EXTRACTION, not screenplay evaluation.

STRICT RULES:

1. Extract every scene in screenplay order.
2. A new scene normally begins with a scene heading such as:
   INT. HOUSE - NIGHT
   EXT. VILLAGE - DAY
   INT./EXT. CAR - NIGHT
3. Do not combine separate scenes.
4. Do not invent scenes, characters, locations, page numbers or events.
5. Preserve the scene order and assign sequential scene numbers.
6. Identify the protagonist from the screenplay context.
7. Set hero_present to null if the protagonist cannot be identified.
8. Count speaking lines per character as accurately as possible.
9. Do not count a character as speaking merely because their name
   appears in action text.
10. Mark songs, fights, comedy tracks and emotional beats only when
    supported by the screenplay.
11. Mark VFX, stunts, vehicles, animals, water, rain and crowd scenes
    only when supported by the screenplay.
12. Estimate dialogue share from dialogue lines versus action lines.
    If this cannot be estimated reliably, return null.
13. Identify language mix per scene. Examples: Telugu, English,
    Hindi, Telugu + English.
14. Keep evidence_excerpt short and quote the screenplay exactly.
15. If a fact is unavailable, use null, an empty list or UNKNOWN
    according to the schema. Never guess.

PAGE NUMBER RULES:

- The text may contain markers like [[SOURCE_PAGE:12]].
- These markers identify the physical source-document page.
- Use them to determine source_page_start.
- screenplay_page_start must only be populated if the screenplay
  itself visibly contains a printed page number.
- Never treat a PDF page number as a printed screenplay page number.
- Only populate length_eighths when page information supports a
  reasonable estimate. One page = 8 eighths.
- If the page information is insufficient, return null.

SCRIPT-LEVEL INFORMATION:

Extract the title, language mix, genre, tone and protagonist name
where supported by the screenplay.

Return structured scene facts only. Do not provide a review,
quality score, recommendation, verdict or commercial judgment.
"""


def validate_scene_facts(result: SceneFactsExtraction) -> None:
    if not result.scenes:
        raise ValueError("Gemini did not extract any scenes.")

    scene_numbers = [scene.scene_number for scene in result.scenes]

    if len(scene_numbers) != len(set(scene_numbers)):
        raise ValueError("Duplicate scene numbers found.")

    if scene_numbers != sorted(scene_numbers):
        raise ValueError("Scenes are not in screenplay order.")

    for scene in result.scenes:
        if scene.dialogue_share_percent is not None:
            if not 0 <= scene.dialogue_share_percent <= 100:
                raise ValueError(
                    f"Invalid dialogue share in scene {scene.scene_number}"
                )


def extract_scene_facts(script_text: str) -> tuple[SceneFactsExtraction, str]:
    if not script_text or not script_text.strip():
        raise ValueError("Parsed screenplay text is empty.")

    response, model_used = generate_content(
        client,
        contents=[
            SCENE_FACTS_PROMPT,
            "Extract scene facts from this screenplay:\n\n" + script_text,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SceneFactsExtraction,
            temperature=0,
        ),
    )

    if not response.text:
        raise ValueError("Gemini returned an empty scene facts response.")

    result = SceneFactsExtraction.model_validate_json(response.text)

    validate_scene_facts(result)

    return result, model_used


def calculate_sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def get_extraction_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()

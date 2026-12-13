
import json

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY
from app.services.gemini_fallback import generate_content
from app.schemas.evaluation import ScriptEvaluation


client = genai.Client(api_key=GEMINI_API_KEY)


RUBRIC = [
    {"name": "Story & Narrative", "weight": 20},
    {"name": "Character Development", "weight": 15},
    {"name": "Dialogue", "weight": 10},
    {"name": "Pacing", "weight": 10},
    {"name": "Emotional Impact", "weight": 15},
    {"name": "Conflict & Stakes", "weight": 10},
    {"name": "Structure", "weight": 10},
    {"name": "Cinematic Potential", "weight": 10},
]


def evaluate_script(script_text: str):

    prompt = f"""
    You are an experienced screenplay evaluation expert.

    Evaluate the screenplay using the following rubric:

    {json.dumps(RUBRIC, indent=2)}

    Instructions:

    1. Score every metric between 1 and 10.
    2. Follow the assigned metric names and weights exactly.
    3. Provide a clear explanation for every score.
    4. Provide scene-number evidence for every metric.
    5. Do not invent scenes or events.
    6. If evidence is insufficient, explicitly state that.
    7. Identify the major strengths and weaknesses.
    8. Do not make commercial assumptions without evidence.

    SCREENPLAY:

    {script_text}
    """

    response, _ = generate_content(
        client,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ScriptEvaluation,
            temperature=0.2,
        )
    )

    if not response.text:
        raise ValueError("Empty Gemini response")

    evaluation = ScriptEvaluation.model_validate_json(
        response.text
    )

    expected = {item["name"]: item["weight"] for item in RUBRIC}
    actual = {item.name: item for item in evaluation.metrics}

    if set(actual) != set(expected):
        raise ValueError("Gemini returned incomplete or unexpected metrics")

    for name, weight in expected.items():
        if actual[name].weight != weight:
            raise ValueError(f"Incorrect weight for {name}")

    overall_score = sum(
        actual[name].score * weight / 100
        for name, weight in expected.items()
    )

    return {
        "overall_score": round(overall_score, 2),
        "metrics": [
            metric.model_dump()
            for metric in evaluation.metrics
        ],
        "strengths": evaluation.strengths,
        "weaknesses": evaluation.weaknesses,
        "recommendation": evaluation.recommendation
    }

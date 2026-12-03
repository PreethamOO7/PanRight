from typing import Literal

from pydantic import BaseModel, Field


class CharacterFact(BaseModel):
    name: str
    speaking_line_count: int = Field(ge=0)
    is_present: bool = True


class SceneElements(BaseModel):
    song: bool = False
    fight: bool = False
    comedy_track: bool = False
    emotional_beat: bool = False
    emotional_beat_description: str | None = None

    crowd: bool = False
    crowd_size_estimate: int | None = Field(default=None, ge=0)

    vfx: bool = False
    stunts: bool = False
    vehicles: bool = False
    animals: bool = False
    water: bool = False
    rain: bool = False


class SceneFact(BaseModel):
    scene_number: int = Field(ge=1)
    scene_heading: str

    # Printed screenplay page and physical source page are kept separate.
    screenplay_page_start: int | None = Field(default=None, ge=1)
    source_page_start: int | None = Field(default=None, ge=1)

    # Number of eighths: 11 means 1 3/8 pages.
    length_eighths: int | None = Field(default=None, ge=1)

    interior_exterior: Literal["INT", "EXT", "INT/EXT", "UNKNOWN"] = "UNKNOWN"
    time_of_day: Literal[
        "DAY", "NIGHT", "DAWN", "DUSK", "CONTINUOUS", "UNKNOWN"
    ] = "UNKNOWN"

    location_name: str | None = None
    characters: list[CharacterFact] = Field(default_factory=list)

    # Null means the protagonist could not be identified reliably.
    hero_present: bool | None = None

    elements: SceneElements = Field(default_factory=SceneElements)

    dialogue_line_count: int | None = Field(default=None, ge=0)
    action_line_count: int | None = Field(default=None, ge=0)

    # An estimate from the extracted scene text, expressed as 0–100.
    dialogue_share_percent: float | None = Field(default=None, ge=0, le=100)

    language_mix: list[str] = Field(default_factory=list)

    # Short exact excerpt supporting the extracted facts.
    evidence_excerpt: str | None = None


class SceneFactsExtraction(BaseModel):
    script_title: str | None = None
    language_mix: list[str] = Field(default_factory=list)
    genre: str | None = None
    tone: str | None = None
    protagonist_name: str | None = None
    scenes: list[SceneFact]


class SceneFactsDocument(BaseModel):
    script_id: str
    source_file: str
    source_sha256: str

    model: str
    prompt_version: str
    temperature: float

    created_at: str
    extraction: SceneFactsExtraction
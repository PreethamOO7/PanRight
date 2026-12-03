
from pydantic import BaseModel, Field


class CharacterProfile(BaseModel):
    name: str
    description: str
    personality: list[str] = []
    motivation: str = ""
    character_arc: str = ""
    important_scenes: list[int] = []


class CharacterRelationship(BaseModel):
    character_1: str
    character_2: str
    relationship: str
    description: str


class StoryStructure(BaseModel):
    setup: str
    inciting_incident: str
    rising_action: str
    climax: str
    resolution: str


class ScriptAnalysis(BaseModel):
    title: str = "Unknown"
    language: str = "Unknown"
    genre: list[str] = []
    logline: str
    synopsis: str
    detailed_summary: str

    characters: list[CharacterProfile]
    relationships: list[CharacterRelationship]

    locations: list[str]
    story_structure: StoryStructure

    strengths: list[str]
    weaknesses: list[str]


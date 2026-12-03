
from pydantic import BaseModel, Field


class SceneReference(BaseModel):
    scene_number: int
    page: float | None = None


class ScriptFingerprintMetrics(BaseModel):
    total_scenes: int = 0

    hero_entry: SceneReference | None = None

    interval_point_estimate: SceneReference | None = None
    interval_estimation_method: str

    climax_start: SceneReference | None = None

    song_count: int = 0
    song_scene_numbers: list[int] = Field(default_factory=list)

    fight_count: int = 0
    fight_scene_numbers: list[int] = Field(default_factory=list)

    location_count: int = 0

    night_scene_count: int = 0
    night_scene_share_percent: float = 0

    vfx_crowd_scene_count: int = 0
    vfx_crowd_scene_numbers: list[int] = Field(default_factory=list)

    speaking_character_count: int = 0
    speaking_characters: list[str] = Field(default_factory=list)

    estimated_runtime_minutes: int | None = None


class ScriptFingerprintDocument(BaseModel):
    script_id: str
    run_id: str
    source_sha256: str
    created_at: str
    calculation_version: str
    metrics: ScriptFingerprintMetrics

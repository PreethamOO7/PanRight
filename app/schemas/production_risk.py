
from typing import Literal

from pydantic import BaseModel, Field


class ProductionMetrics(BaseModel):
    total_scenes: int = 0
    unique_locations: int = 0

    night_scenes: int = 0
    crowd_scenes: int = 0
    vfx_scenes: int = 0
    stunt_scenes: int = 0
    fight_scenes: int = 0
    song_scenes: int = 0

    vehicle_scenes: int = 0
    animal_scenes: int = 0
    water_scenes: int = 0
    rain_scenes: int = 0


class SceneProductionRisk(BaseModel):
    scene_number: int
    page: int | None = None

    severity: Literal["High", "Medium", "Low"]

    drivers: list[str] = Field(default_factory=list)

    reason: str


class ProductionDaysEstimate(BaseModel):
    minimum: int
    maximum: int
    estimation_method: str


class ProductionRiskResult(BaseModel):
    script_id: str

    risk_score: float = Field(ge=0, le=10)
    production_score: float = Field(ge=0, le=10)

    risk_level: Literal["High", "Medium", "Low"]

    estimated_production_days: ProductionDaysEstimate

    production_metrics: ProductionMetrics

    top_cost_driver_scenes: list[SceneProductionRisk]

    assumptions: list[str] = Field(default_factory=list)

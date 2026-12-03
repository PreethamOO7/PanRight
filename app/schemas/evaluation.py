
from pydantic import BaseModel, Field


class SceneEvidence(BaseModel):
    scene: int
    observation: str


class MetricScore(BaseModel):
    name: str
    weight: float
    score: float = Field(ge=1, le=10)
    reason: str
    evidence: list[SceneEvidence]


class ScriptEvaluation(BaseModel):
    metrics: list[MetricScore]
    strengths: list[str]
    weaknesses: list[str]
    recommendation: str

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, status
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1", tags=["Signup"])

FILES_DIR = Path("files") / "signups"


class Signup(BaseModel):
    mail: str
    role: str
    first_name: str
    last_name: str | None = None
    phone: int
    gender: str
    options1: str
    options2: list[str]
    options3: list[str]
    experience: float
    quantity1: float
    quantity2: float


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(details: Signup):
    signup_id = str(uuid4())
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    (FILES_DIR / f"{signup_id}.json").write_text(
        details.model_dump_json(indent=2), encoding="utf-8"
    )
    return {"signup_id": signup_id, "status": "created"}

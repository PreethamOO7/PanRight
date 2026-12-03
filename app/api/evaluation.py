
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.services.evaluation_service import evaluate_script

router = APIRouter(
    prefix="/api/v1/scripts",
    tags=["Script Evaluation"]
)

FILES_DIR = Path("files")


@router.post("/{script_id}/evaluate")
def evaluate_uploaded_script(script_id: UUID):

    script_dir = FILES_DIR / str(script_id)

    if not script_dir.exists():
        raise HTTPException(404, "Script not found")

    parsed_files = list(script_dir.glob("*.txt"))

    if not parsed_files:
        raise HTTPException(404, "Parsed script not found")

    script_text = parsed_files[0].read_text(
        encoding="utf-8"
    )

    try:
        result = evaluate_script(script_text)

        result["script_id"] = str(script_id)

        output_path = script_dir / "evaluation.json"

        import json

        output_path.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        return result

    except Exception as e:
        raise HTTPException(500, str(e))


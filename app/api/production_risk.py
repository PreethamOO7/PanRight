
import json
import uuid
from pathlib import Path
import logging
from fastapi import APIRouter, HTTPException

from app.schemas.scene_facts import SceneFactsDocument
from app.services.production_risk_service import (
    calculate_production_risk,
    CALCULATION_VERSION,
)

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/api/v1/scripts",
    tags=["Production Risk"],
)

FILES_DIR = Path("files")


@router.post("/{script_id}/production-risk")
def generate_production_risk(script_id: str):

    if (
        Path(script_id).name != script_id
        or script_id in {".", ".."}
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid script ID.",
        )

    script_dir = FILES_DIR / script_id

    if not script_dir.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Script not found.",
        )

    scene_facts_file = script_dir / "scene_facts.json"

    if not scene_facts_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Scene facts not found. Extract scene facts first.",
        )

    try:
        raw_data = json.loads(
            scene_facts_file.read_text(encoding="utf-8")
        )

        scene_facts_document = SceneFactsDocument.model_validate(
            raw_data
        )

        result = calculate_production_risk(
            script_id=script_id,
            extraction=scene_facts_document.extraction,
        )

        run_id = str(uuid.uuid4())

        result_data = result.model_dump(mode="json")

        result_data["run_id"] = run_id
        result_data["calculation_version"] = CALCULATION_VERSION
        result_data["source_sha256"] = (
            scene_facts_document.source_sha256
        )

        # Save individual run
        runs_dir = script_dir / "production_risk_runs"
        runs_dir.mkdir(parents=True, exist_ok=True)

        run_file = runs_dir / f"{run_id}.json"

        run_file.write_text(
            json.dumps(
                result_data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # Save latest result
        output_file = script_dir / "production_risk.json"

        output_file.write_text(
            json.dumps(
                result_data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return {
            "message": "Production risk calculated successfully.",
            "script_id": script_id,
            "run_id": run_id,
            "output_file": str(output_file),
            "data": result_data,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except Exception as exc:
        logger.exception("Production risk calculation failed")
        raise HTTPException(
            status_code=500,
            detail=f"Production risk calculation failed: {str(exc)}",
        )


import json
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.schemas.scene_facts import SceneFactsDocument
from app.schemas.fingerprint import ScriptFingerprintDocument

from app.services.fingerprint_service import (
    calculate_fingerprint,
    get_timestamp,
    CALCULATION_VERSION,
)


router = APIRouter(
    prefix="/api/v1/scripts",
    tags=["Script Fingerprint"],
)

FILES_DIR = Path("files")


@router.post("/{script_id}/generate-fingerprint")
def generate_script_fingerprint(script_id: str):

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

        metrics = calculate_fingerprint(
            scene_facts_document.extraction
        )

        run_id = str(uuid.uuid4())

        fingerprint = ScriptFingerprintDocument(
            script_id=script_id,
            run_id=run_id,
            source_sha256=scene_facts_document.source_sha256,
            created_at=get_timestamp(),
            calculation_version=CALCULATION_VERSION,
            metrics=metrics,
        )

        fingerprint_data = fingerprint.model_dump(mode="json")

        # Save run history
        runs_dir = script_dir / "fingerprint_runs"
        runs_dir.mkdir(parents=True, exist_ok=True)

        run_file = runs_dir / f"{run_id}.json"

        run_file.write_text(
            json.dumps(
                fingerprint_data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # Save latest fingerprint
        output_file = script_dir / "script_fingerprint.json"

        output_file.write_text(
            json.dumps(
                fingerprint_data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return {
            "message": "Script fingerprint generated successfully.",
            "script_id": script_id,
            "run_id": run_id,
            "output_file": str(output_file),
            "metrics": fingerprint_data["metrics"],
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Fingerprint generation failed.",
        )

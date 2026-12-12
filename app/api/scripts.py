
from pathlib import Path
from uuid import uuid4
from uuid import UUID

from app.services.gemini_service import analyze_script
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.document_parser import parse_document

router = APIRouter(prefix="/api/v1/scripts", tags=["Scripts"])

FILES_DIR = Path("files")
FILES_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx"}


@router.post("/upload")
async def upload_script(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and PPTX files are supported."
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    # Generate unique filename to avoid overwriting existing files
    script_id = str(uuid4())
    original_name = Path(file.filename).stem

    safe_name = "".join(
        c for c in original_name
        if c.isalnum() or c in ("-", "_", " ")
    ).strip()

    if not safe_name:
        safe_name = "script"

    script_dir = FILES_DIR / script_id
    script_dir.mkdir(parents=True, exist_ok=True)

    file_path = script_dir / f"{safe_name}{extension}"
    text_path = script_dir / f"{safe_name}.txt"

    try:
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        file_path.write_bytes(content)

        extracted_text = parse_document(file_path)

        if not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No text could be extracted from the document."
            )

        text_path.write_text(
            extracted_text,
            encoding="utf-8"
        )

        return {
            "script_id": script_id,
            "filename": file_path.name,
            "parsed_filename": text_path.name,
            "file_path": str(file_path),
            "parsed_text_path": str(text_path),
            "characters_extracted": len(extracted_text),
            "status": "parsed",
            "message": "File uploaded and parsed successfully."
        }

    except HTTPException:
        raise

    except Exception as e:
        if file_path.exists():
            file_path.unlink()

        if text_path.exists():
            text_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"File processing failed: {str(e)}"
        )

    finally:
        await file.close()



@router.post("/{script_id}/analyze")
def analyze_uploaded_script(script_id: UUID):

    script_dir = FILES_DIR / str(script_id)

    if not script_dir.exists():
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )

    parsed_files = list(script_dir.glob("*.txt"))

    if not parsed_files:
        raise HTTPException(
            status_code=404,
            detail="Parsed text file not found"
        )

    text_path = parsed_files[0]

    try:
        script_text = text_path.read_text(encoding="utf-8")

        if not script_text.strip():
            raise HTTPException(
                status_code=422,
                detail="Parsed script is empty"
            )

        analysis = analyze_script(script_text)

        analysis_path = script_dir / "analysis.json"

        analysis_path.write_text(
            analysis.model_dump_json(indent=2),
            encoding="utf-8"
        )

        return {
            "script_id": str(script_id),
            "status": "completed",
            "analysis_file": analysis_path.name,
            "analysis": analysis.model_dump()
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Script analysis failed: {str(e)}"
        )



from pathlib import Path
from uuid import UUID

from fastapi import HTTPException

FILES_DIR = Path("files")


@router.get("/{script_id}/content")
def get_script_content(script_id: str):

    # Validate UUID
    try:
        UUID(script_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid script ID"
        )

    script_dir = FILES_DIR / script_id

    if not script_dir.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Script not found"
        )

    # Find parsed text file
    txt_files = list(script_dir.glob("*.txt"))

    if not txt_files:
        raise HTTPException(
            status_code=404,
            detail="Parsed script content not found"
        )

    if len(txt_files) > 1:
        raise HTTPException(
            status_code=500,
            detail="Multiple parsed text files found"
        )

    parsed_file = txt_files[0]

    try:
        content = parsed_file.read_text(encoding="utf-8")
    except OSError:
        raise HTTPException(
            status_code=500,
            detail="Unable to read parsed script"
        )

    return {
        "script_id": script_id,
        "filename": parsed_file.name,
        "content": content,
        "character_count": len(content),
        "status": "success"
    }

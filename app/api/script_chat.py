
import json
import hashlib
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.script_chat_service import (
    build_script_index,
    retrieve_relevant_chunks,
    generate_script_answer,
    find_script_text_file,
)

router = APIRouter(
    prefix="/api/v1/scripts",
    tags=["Chat with Script"],
)

FILES_DIR = Path("files")


class ScriptChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)


@router.post("/{script_id}/build-chat-index")
def create_chat_index(script_id: str):
    if Path(script_id).name != script_id or script_id in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid script ID.")

    script_dir = FILES_DIR / script_id

    if not script_dir.is_dir():
        raise HTTPException(status_code=404, detail="Script not found.")

    try:
        result = build_script_index(script_id, script_dir)
        return {
            "message": "Script chat index created successfully.",
            "data": result,
        }

    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to build script chat index.",
        )


@router.post("/{script_id}/chat")
def chat_with_script(script_id: str, request: ScriptChatRequest):
    if Path(script_id).name != script_id or script_id in {".", ".."}:
        raise HTTPException(status_code=400, detail="Invalid script ID.")

    script_dir = FILES_DIR / script_id

    if not script_dir.is_dir():
        raise HTTPException(status_code=404, detail="Script not found.")

    index_file = script_dir / "chat_index.json"

    if not index_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Chat index not found. Build the chat index first.",
        )

    try:
        index_data = json.loads(
            index_file.read_text(encoding="utf-8")
        )

        if not index_data.get("overall_summary"):
            raise HTTPException(
                status_code=409,
                detail="Chat index has no overall summary. Rebuild the chat index.",
            )

        # Prevent using an index created from an older script version.
        text_file = find_script_text_file(script_dir)
        current_text = text_file.read_text(encoding="utf-8")
        current_hash = hashlib.sha256(
            current_text.encode("utf-8")
        ).hexdigest()

        if current_hash != index_data.get("source_sha256"):
            raise HTTPException(
                status_code=409,
                detail="Screenplay has changed. Rebuild the chat index.",
            )

        retrieved_chunks = retrieve_relevant_chunks(
            request.question,
            index_data,
        )

        answer = generate_script_answer(
            request.question,
            retrieved_chunks,
        )

        sources = [
            {
                "chunk_id": chunk["chunk_id"],
                "source_type": chunk["source_type"],
                "source_page": chunk["source_page"],
                "similarity": chunk["similarity"],
                "excerpt": chunk["text"][:300],
            }
            for chunk in retrieved_chunks
        ]

        return {
            "script_id": script_id,
            "question": request.question,
            "answer": answer,
            "sources": sources,
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Script chat failed.",
        )

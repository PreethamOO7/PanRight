
import json
import re
import hashlib
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5
CHUNK_SIZE = 1800
CHUNK_OVERLAP = 250

_embedding_model = None
_gemini_client = genai.Client(api_key=GEMINI_API_KEY)


def get_embedding_model():
    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL)

    return _embedding_model


def find_script_text_file(script_dir: Path):
    preferred_names = ["movie_script.txt", "script.txt"]

    for name in preferred_names:
        path = script_dir / name
        if path.is_file():
            return path

    candidates = list(script_dir.glob("*.txt"))

    if not candidates:
        raise FileNotFoundError("Parsed screenplay text file not found.")

    return max(candidates, key=lambda path: path.stat().st_size)


def split_script_into_chunks(text: str):
    chunks = []
    current_page = None

    # Keep page markers so each chunk can retain its source page.
    parts = re.split(r"(\[\[SOURCE_PAGE:\d+\]\])", text)

    current_text = ""

    for part in parts:
        page_match = re.fullmatch(r"\[\[SOURCE_PAGE:(\d+)\]\]", part)

        if page_match:
            if current_text.strip():
                chunks.extend(
                    create_text_chunks(current_text, current_page)
                )
                current_text = ""

            current_page = int(page_match.group(1))
        else:
            current_text += part

    if current_text.strip():
        chunks.extend(create_text_chunks(current_text, current_page))

    # Assign stable chunk IDs.
    for index, chunk in enumerate(chunks):
        chunk["chunk_id"] = index + 1

    return chunks


def create_text_chunks(text: str, source_page: int | None):
    chunks = []
    text = re.sub(r"\s+", " ", text).strip()

    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk_text = text[start:end].strip()

        if chunk_text:
            chunks.append({
                "text": chunk_text,
                "source_page": source_page,
            })

        if end >= len(text):
            break

        start = end - CHUNK_OVERLAP

    return chunks


def normalize_embeddings(embeddings):
    embeddings = np.asarray(embeddings, dtype=np.float32)
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    return embeddings / np.maximum(norms, 1e-12)


def generate_overall_summary(script_text: str) -> str:
    response = _gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[
            "Summarize the entire screenplay in story order for a question-answering "
            "assistant. Cover the main characters, their motivations, major events, "
            "turning points, and ending. Use only facts supported by the screenplay; "
            "do not invent details. Keep the summary concise.",
            script_text,
        ],
        config=types.GenerateContentConfig(temperature=0.2),
    )
    summary = (response.text or "").strip()
    if not summary:
        raise ValueError("Could not generate an overall screenplay summary.")
    return summary


def build_script_index(script_id: str, script_dir: Path):
    text_file = find_script_text_file(script_dir)
    script_text = text_file.read_text(encoding="utf-8")

    if not script_text.strip():
        raise ValueError("Screenplay text is empty.")

    chunks = split_script_into_chunks(script_text)

    if not chunks:
        raise ValueError("No text chunks could be created.")

    summary = generate_overall_summary(script_text)
    model = get_embedding_model()

    texts = [chunk["text"] for chunk in chunks] + [summary]

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    for chunk, embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding.tolist()

    source_sha256 = hashlib.sha256(
        script_text.encode("utf-8")
    ).hexdigest()

    index_data = {
        "script_id": script_id,
        "source_file": text_file.name,
        "source_sha256": source_sha256,
        "embedding_model": EMBEDDING_MODEL,
        "chunk_count": len(chunks),
        "chunks": chunks,
        "overall_summary": {
            "text": summary,
            "embedding": embeddings[-1].tolist(),
        },
    }

    index_file = script_dir / "chat_index.json"

    index_file.write_text(
        json.dumps(index_data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return {
        "script_id": script_id,
        "source_file": text_file.name,
        "embedding_model": EMBEDDING_MODEL,
        "chunk_count": len(chunks),
        "index_file": str(index_file),
    }


def retrieve_relevant_chunks(
    question: str,
    index_data: dict,
    top_k: int = TOP_K,
):
    model = get_embedding_model()

    query_embedding = model.encode(
        [question],
        convert_to_numpy=True,
        normalize_embeddings=True,
    )[0]

    chunks = index_data["chunks"]

    stored_embeddings = np.asarray(
        [chunk["embedding"] for chunk in chunks],
        dtype=np.float32,
    )

    scores = stored_embeddings @ query_embedding

    top_indices = np.argsort(scores)[::-1][:top_k]

    results = []

    for index in top_indices:
        chunk = chunks[int(index)]

        results.append({
            "source_type": "screenplay_chunk",
            "chunk_id": chunk["chunk_id"],
            "source_page": chunk.get("source_page"),
            "text": chunk["text"],
            "similarity": round(float(scores[index]), 4),
        })

    summary = index_data.get("overall_summary")
    if summary:
        summary_score = np.dot(
            np.asarray(summary["embedding"], dtype=np.float32), query_embedding
        )
        results.insert(0, {
            "source_type": "overall_summary",
            "chunk_id": "overall_summary",
            "source_page": None,
            "text": summary["text"],
            "similarity": round(float(summary_score), 4),
        })

    return results


def generate_script_answer(question: str, retrieved_chunks: list):
    def context_label(chunk):
        if chunk.get("source_type") == "overall_summary":
            return "Overall summary (derived from the screenplay)"
        return f"Chunk {chunk['chunk_id']}, Source page: {chunk.get('source_page') or 'Unknown'}"

    context = "\n\n".join(
        f"[{context_label(chunk)}]\n"
        f"{chunk['text']}"
        for chunk in retrieved_chunks
    )

    prompt = f"""
You are a screenplay analysis assistant.

Answer the user's question using only the screenplay context below.

Rules:
1. Do not invent screenplay events, characters, dialogue, or scenes.
2. If the answer is not available in the retrieved context, say so.
3. When possible, mention scene or source-page references.
4. Distinguish facts from interpretation.
5. Be clear and concise.
6. The overall summary is derived context, not a direct quotation. Use the
   screenplay chunks for specific details and citations when available.

SCREENPLAY CONTEXT:
{context}

USER QUESTION:
{question}
"""

    response = _gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
        ),
    )

    return response.text or "I couldn't generate an answer."

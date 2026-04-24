from __future__ import annotations

import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile

from db.metadata_store import metadata_store
from models.schemas import UploadResponse
from services.rag_service import ingest_book
from utils.parser import parse_file_bytes

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_book(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        text = parse_file_bytes(file.filename, raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text from upload.")

    book_id = str(uuid.uuid4())
    metadata_store.save_book_text(book_id, file.filename, text)
    chunks_count = ingest_book(book_id, text)

    return UploadResponse(
        book_id=book_id,
        filename=file.filename,
        chunks_count=chunks_count,
        text=text,
    )

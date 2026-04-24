from __future__ import annotations

from fastapi import APIRouter

from models.schemas import RetrieveRequest, RetrieveResponse
from services.rag_service import retrieve_context

router = APIRouter(tags=["rag"])


@router.post("/rag/retrieve", response_model=RetrieveResponse)
async def rag_retrieve(payload: RetrieveRequest) -> RetrieveResponse:
    chunks = retrieve_context(payload.query, top_k=payload.top_k)
    return RetrieveResponse(query=payload.query, chunks=chunks)

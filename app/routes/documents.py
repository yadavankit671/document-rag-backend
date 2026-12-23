from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db, get_qdrant_client
from app.schemas import ChunkingStrategy, DocumentUploadResponse
from app.services.document_service import DocumentService

router = APIRouter(tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    chunking_strategy: ChunkingStrategy = Form(...),
    db: Session = Depends(get_db),
):
    content = await file.read()
    record = DocumentService(db, get_qdrant_client()).ingest(file.filename or "", content, chunking_strategy)
    return DocumentUploadResponse(
        document_id=record.document_id,
        filename=record.filename,
        total_chunks=record.total_chunks,
        chunking_strategy=chunking_strategy,
        status="success",
    )

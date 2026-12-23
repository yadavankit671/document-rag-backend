from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import Any

import pymupdf
from fastapi import HTTPException, UploadFile, status
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import models as qmodels
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Document
from app.schemas import ChunkingStrategy


class DocumentService:
    def __init__(self, db: Session, qdrant: Any, settings: Settings | None = None):
        self.db = db
        self.qdrant = qdrant
        self.settings = settings or get_settings()
        self._encoder: SentenceTransformer | None = None

    @property
    def encoder(self) -> SentenceTransformer:
        if self._encoder is None:
            self._encoder = SentenceTransformer(self.settings.embedding_model)
        return self._encoder

    @staticmethod
    def fixed_chunking(text: str, chunk_size: int, overlap: int) -> list[str]:
        if overlap >= chunk_size:
            raise ValueError("chunk overlap must be smaller than chunk size")
        if not text:
            return []
        chunks = []
        start = 0
        while start < len(text):
            if chunks and len(text) - start <= overlap:
                break
            chunks.append(text[start : start + chunk_size])
            start += chunk_size - overlap
        return chunks

    def recursive_chunking(self, text: str) -> list[str]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
            separators=["\n\n", "\n", " ", ""],
        )
        return splitter.split_text(text)

    @staticmethod
    def extract_text(filename: str, content: bytes) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix == ".pdf":
            try:
                with pymupdf.open(stream=content, filetype="pdf") as document:
                    return "\n".join(page.get_text() for page in document).strip()
            except Exception as exc:
                raise ValueError("Could not read the PDF document") from exc
        if suffix == ".txt":
            try:
                return content.decode("utf-8").strip()
            except UnicodeDecodeError as exc:
                raise ValueError("TXT files must use UTF-8 encoding") from exc
        raise ValueError("Only PDF and TXT files are supported")

    def _ensure_collection(self) -> None:
        collections = {item.name for item in self.qdrant.get_collections().collections}
        if "documents" not in collections:
            self.qdrant.create_collection(
                collection_name="documents",
                vectors_config=qmodels.VectorParams(size=384, distance=qmodels.Distance.COSINE),
            )

    def ingest(self, filename: str, content: bytes, strategy: ChunkingStrategy) -> Document:
        if len(content) > self.settings.max_file_size:
            raise HTTPException(status_code=413, detail="File exceeds the maximum allowed size")
        try:
            text = self.extract_text(filename, content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not text:
            raise HTTPException(status_code=400, detail="The document contains no readable text")

        chunks = (
            self.fixed_chunking(text, self.settings.chunk_size, self.settings.chunk_overlap)
            if strategy == ChunkingStrategy.fixed
            else self.recursive_chunking(text)
        )
        if not chunks:
            raise HTTPException(status_code=400, detail="The document produced no chunks")

        document_id = f"doc_{uuid.uuid4().hex}"
        try:
            vectors = self.encoder.encode(chunks, normalize_embeddings=True).tolist()
            self._ensure_collection()
            points = [
                qmodels.PointStruct(
                    id=str(uuid.uuid4()),
                    vector=vector,
                    payload={"document_id": document_id, "filename": filename, "chunk_index": i, "text": chunk},
                )
                for i, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
            ]
            self.qdrant.upsert(collection_name="documents", points=points)
            record = Document(
                document_id=document_id,
                filename=filename,
                file_type=Path(filename).suffix.lower().lstrip("."),
                chunking_strategy=strategy.value,
                total_chunks=len(chunks),
            )
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
            return record
        except Exception:
            self.db.rollback()
            try:
                self.qdrant.delete(collection_name="documents", points_selector=qmodels.FilterSelector(filter=qmodels.Filter(must=[qmodels.FieldCondition(key="document_id", match=qmodels.MatchValue(value=document_id))])))
            except Exception:
                pass
            raise

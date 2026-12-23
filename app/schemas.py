from datetime import date, time
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ChunkingStrategy(str, Enum):
    fixed = "fixed"
    recursive = "recursive"


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=10_000)


class ChatResponse(BaseModel):
    session_id: str
    response: str
    intent: str
    booking_id: int | None = None


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    total_chunks: int
    chunking_strategy: ChunkingStrategy
    status: str


class BookingData(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    interview_date: date | None = None
    interview_time: time | None = None

    @field_validator("name")
    @classmethod
    def non_empty_name(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("name must not be empty")
        return value.strip() if value else value


class BookingExtraction(BaseModel):
    intent: str = "rag"
    name: str | None = None
    email: str | None = None
    interview_date: date | None = None
    interview_time: time | None = None


class BookingState(BookingData):
    status: str = "collecting"

    model_config = ConfigDict(extra="ignore")



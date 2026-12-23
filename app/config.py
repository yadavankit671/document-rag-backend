from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="Document RAG Backend", validation_alias="APP_NAME")
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/document_rag",
        validation_alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", validation_alias="REDIS_URL")
    qdrant_url: str = Field(default="http://localhost:6333", validation_alias="QDRANT_URL")
    qdrant_api_key: str | None = Field(default=None, validation_alias="QDRANT_API_KEY")
    gemini_api_key: str | None = Field(default=None, validation_alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-3.5-flash-lite", validation_alias="GEMINI_MODEL")
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2", validation_alias="EMBEDDING_MODEL"
    )
    chunk_size: int = Field(default=500, ge=1, validation_alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=100, ge=0, validation_alias="CHUNK_OVERLAP")
    top_k: int = Field(default=5, ge=1, validation_alias="TOP_K")
    max_file_size: int = Field(default=10 * 1024 * 1024, ge=1, validation_alias="MAX_FILE_SIZE")
    redis_ttl_seconds: int = Field(default=86400, ge=60, validation_alias="REDIS_TTL_SECONDS")
    max_history_messages: int = Field(default=20, ge=2, validation_alias="MAX_HISTORY_MESSAGES")

    
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

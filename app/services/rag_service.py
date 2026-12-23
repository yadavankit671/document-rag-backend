from __future__ import annotations

import json
from typing import Any

from sentence_transformers import SentenceTransformer

from app.config import Settings, get_settings
from app.prompts import CONTEXTUALIZE_PROMPT, INTENT_PROMPT, RAG_PROMPT
from app.services.booking_service import BookingService


class RagService:
    def __init__(self, redis_client: Any, qdrant: Any, llm: Any, booking: BookingService, settings: Settings | None = None):
        self.redis = redis_client
        self.qdrant = qdrant
        self.llm = llm
        self.booking = booking
        self.settings = settings or get_settings()
        self._encoder: SentenceTransformer | None = None

    @property
    def encoder(self) -> SentenceTransformer:
        if self._encoder is None:
            self._encoder = SentenceTransformer(self.settings.embedding_model)
        return self._encoder

    def _history_key(self, session_id: str) -> str:
        return f"chat:{session_id}"

    def _history(self, session_id: str) -> list[dict[str, str]]:
        values = self.redis.lrange(self._history_key(session_id), 0, -1)
        return [json.loads(value) for value in values]

    def _save_turn(self, session_id: str, role: str, content: str) -> None:
        key = self._history_key(session_id)
        self.redis.rpush(key, json.dumps({"role": role, "content": content}))
        self.redis.ltrim(key, -self.settings.max_history_messages, -1)
        self.redis.expire(key, self.settings.redis_ttl_seconds)

    @staticmethod
    def _history_text(history: list[dict[str, str]]) -> str:
        return "\n".join(f"{item['role']}: {item['content']}" for item in history)

    def _intent(self, message: str) -> str:
        result = self.llm.generate(INTENT_PROMPT.format(message=message))
        return str(result).strip().lower()

    def _search(self, query: str) -> list[dict[str, Any]]:
        vector = self.encoder.encode(query, normalize_embeddings=True).tolist()
        # qdrant-client 1.16+ replaced `search` with `query_points`.
        if hasattr(self.qdrant, "query_points"):
            result = self.qdrant.query_points(
                collection_name="documents",
                query=vector,
                limit=self.settings.top_k,
                with_payload=True,
            )
            hits = result.points
        else:  # Compatibility with older qdrant-client releases.
            hits = self.qdrant.search(
                collection_name="documents", query_vector=vector, limit=self.settings.top_k
            )
        return [hit.payload for hit in hits if hit.payload]

    def answer(self, session_id: str, message: str) -> tuple[str, str, int | None]:
        history = self._history(session_id)
        active_booking = self.booking.get_state(session_id)
        if active_booking or self._intent(message) == "booking":
            response, booking_id = self.booking.handle(session_id, message)
            intent = "booking"
        else:
            history_text = self._history_text(history)
            query = message
            if history:
                query = str(self.llm.generate(CONTEXTUALIZE_PROMPT.format(history=history_text, question=message))).strip()
            payloads = self._search(query)
            context = "\n\n".join(item.get("text", "") for item in payloads)
            if not context:
                response = "I could not find relevant information in the uploaded documents."
            else:
                response = str(self.llm.generate(RAG_PROMPT.format(history=history_text, context=context, question=message))).strip()
            intent, booking_id = "rag", None
        self._save_turn(session_id, "user", message)
        self._save_turn(session_id, "assistant", response)
        return response, intent, booking_id

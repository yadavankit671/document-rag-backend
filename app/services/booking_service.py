from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Booking
from app.prompts import BOOKING_EXTRACTION_PROMPT
from app.schemas import BookingExtraction, BookingState


class BookingService:
    def __init__(self, db: Session, redis_client: Any, llm: Any, settings: Settings | None = None):
        self.db = db
        self.redis = redis_client
        self.llm = llm
        self.settings = settings or get_settings()

    def _key(self, session_id: str) -> str:
        return f"booking:{session_id}"

    def get_state(self, session_id: str) -> BookingState | None:
        value = self.redis.get(self._key(session_id))
        return BookingState.model_validate(json.loads(value)) if value else None

    def save_state(self, session_id: str, state: BookingState) -> None:
        self.redis.setex(self._key(session_id), self.settings.redis_ttl_seconds, state.model_dump_json())

    def clear_state(self, session_id: str) -> None:
        self.redis.delete(self._key(session_id))

    def _extract(self, message: str, current: BookingState | None) -> BookingExtraction:
        state = current.model_dump_json() if current else "{}"
        result = self.llm.generate(BOOKING_EXTRACTION_PROMPT.format(state=state, message=message), json_mode=True)
        if isinstance(result, str):
            result = json.loads(result)
        return BookingExtraction.model_validate(result)

    @staticmethod
    def _merge(current: BookingState | None, extracted: BookingExtraction) -> BookingState:
        old = current or BookingState()
        values = old.model_dump()
        for key in ("name", "email", "interview_date", "interview_time"):
            value = getattr(extracted, key)
            if value is not None:
                values[key] = value
        return BookingState(**values)

    def handle(self, session_id: str, message: str) -> tuple[str, int | None]:
        current = self.get_state(session_id)
        if current and current.status == "awaiting_confirmation":
            normalized = re.sub(r"[^a-z ]", "", message.strip().lower())
            if normalized in {
                "yes",
                "y",
                "confirm",
                "confirmed",
                "yes confirm it",
                "yes confirm the booking",
                "yes confirm booking",
                "confirm the booking",
            }:
                booking = Booking(
                    name=current.name or "",
                    email=str(current.email),
                    interview_date=current.interview_date,
                    interview_time=current.interview_time,
                )
                self.db.add(booking)
                self.db.commit()
                self.db.refresh(booking)
                self.clear_state(session_id)
                return "Your interview has been booked successfully.", booking.id
            if normalized in {"no", "n", "cancel", "cancel it", "cancel the booking"}:
                self.clear_state(session_id)
                return "The booking was cancelled.", None

        try:
            state = self._merge(current, self._extract(message, current))
        except (ValidationError, ValueError, json.JSONDecodeError):
            return "I could not understand those booking details. Please provide your name, email, date, and time.", None

        missing = []
        if not state.name:
            missing.append("full name")
        if not state.email:
            missing.append("email address")
        if not state.interview_date:
            missing.append("interview date")
        if not state.interview_time:
            missing.append("interview time")
        if state.interview_date and state.interview_date < date.today():
            state.interview_date = None
            missing.append("a future interview date")
        if missing:
            state.status = "collecting"
            self.save_state(session_id, state)
            return f"Please provide your {', '.join(missing)}.", None

        state.status = "awaiting_confirmation"
        self.save_state(session_id, state)
        return (f"Please confirm your interview booking:\nName: {state.name}\nEmail: {state.email}\n"
                f"Date: {state.interview_date.isoformat()}\nTime: {state.interview_time.strftime('%H:%M')}\n"
                "Should I confirm this booking?"), None

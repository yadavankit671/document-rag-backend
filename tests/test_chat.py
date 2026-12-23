from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas import BookingData, ChatRequest


def test_chat_request_requires_message():
    with pytest.raises(ValidationError):
        ChatRequest(session_id="s1", message="")


def test_booking_email_is_validated():
    with pytest.raises(ValidationError):
        BookingData(name="Ankit", email="invalid", interview_date=date(2030, 1, 1))


def test_chat_request_accepts_session_and_message():
    request = ChatRequest(session_id="s1", message="What is the leave policy?")
    assert request.session_id == "s1"

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db, get_qdrant_client, get_redis_client
from app.schemas import ChatRequest, ChatResponse
from app.services.booking_service import BookingService
from app.services.rag_service import RagService
from app.services.llm_service import GeminiClient

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    booking = BookingService(db, get_redis_client(), GeminiClient())
    service = RagService(get_redis_client(), get_qdrant_client(), GeminiClient(), booking)
    response, intent, booking_id = service.answer(request.session_id, request.message)
    return ChatResponse(session_id=request.session_id, response=response, intent=intent, booking_id=booking_id)

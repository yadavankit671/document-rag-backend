# Document RAG Backend

A FastAPI backend for PDF/TXT document ingestion, conversational RAG, and multi-turn interview booking.

## Run locally

1. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
2. Start PostgreSQL, Redis, and Qdrant:

```bash
docker compose up -d
```

3. Install dependencies and start the API:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`; interactive documentation is at `/docs`.

## Endpoints

- `POST /api/v1/documents/upload`: multipart form fields `file` and `chunking_strategy` (`fixed` or `recursive`).
- `POST /api/v1/chat`: JSON `{ "session_id": "session_001", "message": "..." }`.
- `GET /health`: service health check.

The embedding model runs locally. PostgreSQL stores metadata and confirmed bookings, Qdrant stores vectors and chunks, and Redis stores chat/booking state.

## Tests

```bash
pytest
```

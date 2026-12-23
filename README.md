# Document RAG Backend

A FastAPI backend that lets users upload company documents, ask conversational questions about them, and book interviews using natural-language messages.

The project has no frontend. The APIs can be tested with Postman or the interactive Swagger documentation.

## Features

- PDF and TXT document ingestion
- Fixed-size and recursive text chunking
- Local Sentence Transformer embeddings
- Semantic search with Qdrant
- Custom Retrieval-Augmented Generation pipeline
- Gemini-powered answer generation
- Redis conversation memory with session isolation
- Natural-language interview booking
- Booking validation with Pydantic and Python
- PostgreSQL persistence for document metadata and confirmed bookings

## Architecture

```text
Postman / HTTP Client
          |
          v
       FastAPI
       /     \
      /       \
Documents    Chat
    |          |
    v          v
 Qdrant    RAG + Booking
              |
        -----------------
        |       |       |
     Redis  Gemini  PostgreSQL
```

Storage responsibilities:

- PostgreSQL stores document metadata and confirmed bookings.
- Qdrant stores document embeddings and searchable text chunks.
- Redis stores conversation history and temporary booking state.
- Gemini generates grounded answers and extracts booking details.

## Project structure

```text
document-rag-backend/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── prompts.py
│   ├── routes/
│   │   ├── documents.py
│   │   └── chat.py
│   └── services/
│       ├── document_service.py
│       ├── rag_service.py
│       ├── booking_service.py
│       └── llm_service.py
├── tests/
├── uploads/
├── .env.example
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10 or newer
- Docker Desktop
- A Gemini API key

The embedding model runs locally and may download model files the first time it is used. CPU inference is supported.

## Configuration

Create a `.env` file in the project root. You can copy the template:

```powershell
Copy-Item .env.example .env
```

Set your Gemini key:

```env
GEMINI_API_KEY=your_gemini_api_key
```

The important default settings are:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/document_rag
REDIS_URL=redis://localhost:6379/0
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=500
CHUNK_OVERLAP=100
TOP_K=5
MAX_FILE_SIZE=10485760
```

For local Qdrant, `QDRANT_API_KEY` should remain empty. A Qdrant API key is only required when using Qdrant Cloud.

Never commit `.env` because it contains secrets. `.env.example` is safe to commit because it contains only configuration names and examples.

## Installation and startup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Python dependencies

```powershell
pip install -r requirements.txt
```

### 3. Start PostgreSQL, Redis, and Qdrant

```powershell
docker compose up -d
```

Check the running containers:

```powershell
docker compose ps
```

### 4. Start the FastAPI server

Make sure the command uses `app`, not `ap`:

```powershell
uvicorn app.main:app --reload
```

The server runs at `http://127.0.0.1:8000`.

Swagger documentation is available at `http://127.0.0.1:8000/docs`.

## API endpoints

### Upload a document

```http
POST /api/v1/documents/upload
```

In Postman:

1. Select **Body**.
2. Select **form-data**.
3. Add a `file` field with type **File**.
4. Add a `chunking_strategy` field with type **Text**.
5. Use `fixed` or `recursive` as the strategy value.

Example form-data:

| Key                   | Type | Value           |
| --------------------- | ---- | --------------- |
| `file`              | File | `company.pdf` |
| `chunking_strategy` | Text | `recursive`   |

Example response:

```json
{
  "document_id": "doc_123",
  "filename": "company.pdf",
  "total_chunks": 25,
  "chunking_strategy": "recursive",
  "status": "success"
}
```

Supported file types are `.pdf` and `.txt`.

### Ask a question

```http
POST /api/v1/chat
```

In Postman, select **Body → raw → JSON**:

```json
{
  "session_id": "session_001",
  "message": "What services does the company provide?"
}
```

Example response:

```json
{
  "session_id": "session_001",
  "response": "The company provides software development services.",
  "intent": "rag",
  "booking_id": null
}
```

Use the same `session_id` for follow-up questions. Redis stores conversation history for approximately 24 hours by default.

## Interview booking flow

Interview booking uses the same `/api/v1/chat` endpoint. Use one session ID for the entire booking conversation.

### Start the booking

```json
{
  "session_id": "booking_001",
  "message": "I want to book an interview."
}
```

### Provide booking details

```json
{
  "session_id": "booking_001",
  "message": "My name is Ankit Kumar Yadav."
}
```

```json
{
  "session_id": "booking_001",
  "message": "My email is ankit@example.com."
}
```

```json
{
  "session_id": "booking_001",
  "message": "I want the interview on January 15, 2027 at 11 AM."
}
```

The API will show the collected details and ask for confirmation.

### Confirm the booking

```json
{
  "session_id": "booking_001",
  "message": "Yes, confirm the booking."
}
```

Example response:

```json
{
  "session_id": "booking_001",
  "response": "Your interview has been booked successfully.",
  "intent": "booking",
  "booking_id": 1
}
```

The booking is saved in PostgreSQL only after explicit confirmation and validation.

To cancel instead:

```json
{
  "session_id": "booking_001",
  "message": "Cancel the booking."
}
```

## RAG workflow

1. A PDF or TXT file is uploaded.
2. Text is extracted and split into chunks.
3. Chunks are embedded using Sentence Transformers.
4. Embeddings and text are stored in Qdrant.
5. A user sends a question.
6. The question is embedded and searched against Qdrant.
7. Relevant chunks are added to the Gemini prompt.
8. Gemini generates an answer grounded in the retrieved context.
9. The conversation is saved in Redis.

The system is instructed to say when information cannot be found in the uploaded documents rather than inventing an answer.

## Testing

Run the automated tests:

```powershell
python -m pytest -q
```

The tests cover basic chunking, text extraction, request validation, and email validation.

## Troubleshooting

### Gemini model not found

Check `GEMINI_MODEL` in `.env`. The current project default is:

```env
GEMINI_MODEL=gemini-3.5-flash-lite
```

Restart Uvicorn after changing `.env`.

### Qdrant connection error

Start the local services:

```powershell
docker compose up -d qdrant
```

Local Qdrant uses:

```env
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=
```

### PostgreSQL or Redis connection error

Check service status:

```powershell
docker compose ps
```

Start all services if necessary:

```powershell
docker compose up -d postgres redis qdrant
```

### No relevant document information

Upload at least one PDF or TXT file before asking document questions. Make sure the upload request returns `"status": "success"`.

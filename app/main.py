from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database import initialize_database
from app.routes import chat, documents


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(documents.router, prefix="/api/v1/documents")
app.include_router(chat.router, prefix="/api/v1")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

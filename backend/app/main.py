import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from pymongo import MongoClient
from pymongo.errors import PyMongoError


load_dotenv(Path(__file__).with_name(".env"), override=False)


class HealthResponse(BaseModel):
    status: str
    service: str
    database: str


class MessageResponse(BaseModel):
    message: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required to start the backend.")

    mongo_client = MongoClient(database_url, serverSelectionTimeoutMS=8000)
    try:
        database = mongo_client["db"]
        database.command("ping")
    except Exception:
        mongo_client.close()
        raise

    app.state.mongo_client = mongo_client
    app.state.database = database
    try:
        yield
    finally:
        mongo_client.close()


app = FastAPI(title="Test2 Backend", version="0.1.0", lifespan=lifespan)


@app.get("/api/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    try:
        request.app.state.database.command("ping")
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail="MongoDB is unavailable.") from exc

    return HealthResponse(status="ok", service="backend", database="connected")


@app.get("/api/hello", response_model=MessageResponse)
def hello() -> MessageResponse:
    return MessageResponse(message="Hello from the Test2 backend.")

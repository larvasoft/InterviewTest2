import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine as sqlalchemy_create_engine
from sqlalchemy.engine import Engine


load_dotenv(Path(__file__).with_name(".env"), override=False)


def create_database_engine(database_url: str | None = None) -> Engine:
    resolved_url = database_url or os.getenv("DATABASE_URL")
    if not resolved_url:
        raise RuntimeError("DATABASE_URL is required to start the wallet API.")

    if resolved_url.startswith("postgres://"):
        resolved_url = resolved_url.replace("postgres://", "postgresql://", 1)

    return sqlalchemy_create_engine(resolved_url, pool_pre_ping=True)

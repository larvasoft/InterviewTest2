from contextlib import asynccontextmanager
from decimal import Decimal
from typing import AsyncIterator, Literal

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from .database import create_database_engine
from .ledger import InsufficientFunds, apply_transaction, get_account_balance, get_transactions
from .models import Base


class MoneyRequest(BaseModel):
    amount: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    description: str = Field(default="", max_length=200)


class BalanceResponse(BaseModel):
    account_id: str
    balance: Decimal


class TransactionResponse(BaseModel):
    id: int
    type: Literal["credit", "debit"]
    amount: Decimal
    balance_after: Decimal
    description: str
    created_at: str


class HealthResponse(BaseModel):
    status: str
    service: str
    database: str


def to_money(cents: int) -> Decimal:
    return (Decimal(cents) / Decimal(100)).quantize(Decimal("0.01"))


def create_app(*, database_url: str | None = None, engine: Engine | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database_engine = engine or create_database_engine(database_url)
        app.state.engine = database_engine
        app.state.session_factory = sessionmaker(
            bind=database_engine,
            autoflush=False,
            expire_on_commit=False,
        )
        with database_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        Base.metadata.create_all(database_engine)
        try:
            yield
        finally:
            if engine is None:
                database_engine.dispose()

    app = FastAPI(title="Simple Wallet API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:7000", "http://localhost:7000"],
        allow_methods=["GET", "POST"],
        allow_headers=["content-type"],
    )

    @app.get("/api/health", response_model=HealthResponse)
    def health(request: Request) -> HealthResponse:
        with request.app.state.session_factory() as session:
            session.execute(text("SELECT 1"))
        return HealthResponse(status="ok", service="backend", database="connected")

    @app.get("/api/accounts/{account_id}/balance", response_model=BalanceResponse)
    def balance(
        request: Request,
        account_id: str = Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$"),
    ) -> BalanceResponse:
        with request.app.state.session_factory() as session:
            balance_cents = get_account_balance(session, account_id)
        return BalanceResponse(account_id=account_id, balance=to_money(balance_cents))

    def make_transaction(
        request: Request,
        account_id: str,
        payload: MoneyRequest,
        transaction_type: Literal["credit", "debit"],
    ) -> TransactionResponse:
        try:
            transaction = apply_transaction(
                request.app.state.session_factory,
                account_id,
                transaction_type,
                int(payload.amount * 100),
                payload.description.strip(),
            )
        except InsufficientFunds as exc:
            raise HTTPException(status_code=409, detail="Insufficient funds for this debit.") from exc

        return TransactionResponse(
            id=transaction.id,
            type=transaction.transaction_type,
            amount=to_money(transaction.amount_cents),
            balance_after=to_money(transaction.balance_after_cents),
            description=transaction.description,
            created_at=transaction.created_at.isoformat(),
        )

    @app.post("/api/accounts/{account_id}/credit", response_model=TransactionResponse, status_code=201)
    def credit(
        request: Request,
        payload: MoneyRequest,
        account_id: str = Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$"),
    ) -> TransactionResponse:
        return make_transaction(request, account_id, payload, "credit")

    @app.post("/api/accounts/{account_id}/debit", response_model=TransactionResponse, status_code=201)
    def debit(
        request: Request,
        payload: MoneyRequest,
        account_id: str = Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$"),
    ) -> TransactionResponse:
        return make_transaction(request, account_id, payload, "debit")

    @app.get("/api/accounts/{account_id}/transactions", response_model=list[TransactionResponse])
    def history(
        request: Request,
        account_id: str = Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$"),
    ) -> list[TransactionResponse]:
        with request.app.state.session_factory() as session:
            transactions = get_transactions(session, account_id)
        return [
            TransactionResponse(
                id=transaction.id,
                type=transaction.transaction_type,
                amount=to_money(transaction.amount_cents),
                balance_after=to_money(transaction.balance_after_cents),
                description=transaction.description,
                created_at=transaction.created_at.isoformat(),
            )
            for transaction in transactions
        ]

    return app


app = create_app()

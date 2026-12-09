from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from backend.app.main import create_app


@pytest.fixture
def client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    with TestClient(create_app(engine=engine)) as test_client:
        yield test_client
    engine.dispose()


def test_credit_updates_balance_and_history(client: TestClient) -> None:
    response = client.post(
        "/api/accounts/test-wallet/credit",
        json={"amount": "120.50", "description": "Opening credit"},
    )

    assert response.status_code == 201
    assert response.json()["balance_after"] == "120.50"
    assert client.get("/api/accounts/test-wallet/balance").json()["balance"] == "120.50"

    history = client.get("/api/accounts/test-wallet/transactions").json()
    assert len(history) == 1
    assert history[0]["type"] == "credit"
    assert history[0]["description"] == "Opening credit"


def test_debit_records_transaction_and_new_balance(client: TestClient) -> None:
    client.post("/api/accounts/debit-demo/credit", json={"amount": "50.00"})
    response = client.post("/api/accounts/debit-demo/debit", json={"amount": "12.35"})

    assert response.status_code == 201
    assert response.json()["balance_after"] == "37.65"
    history = client.get("/api/accounts/debit-demo/transactions").json()
    assert [transaction["type"] for transaction in history] == ["debit", "credit"]


def test_overdraft_is_rejected_without_changing_balance(client: TestClient) -> None:
    client.post("/api/accounts/overdraft/credit", json={"amount": "10.00"})
    response = client.post("/api/accounts/overdraft/debit", json={"amount": "10.01"})

    assert response.status_code == 409
    assert Decimal(client.get("/api/accounts/overdraft/balance").json()["balance"]) == Decimal("10.00")
    history = client.get("/api/accounts/overdraft/transactions").json()
    assert len(history) == 1


@pytest.mark.parametrize("amount", ["0", "-1.00", "1.001"])
def test_invalid_amount_is_rejected(client: TestClient, amount: str) -> None:
    response = client.post("/api/accounts/invalid/credit", json={"amount": amount})

    assert response.status_code == 422

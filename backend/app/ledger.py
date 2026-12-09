from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, sessionmaker

from .models import WalletAccount, WalletTransaction


class InsufficientFunds(Exception):
    pass


def get_account_balance(session: Session, account_id: str) -> int:
    account = session.get(WalletAccount, account_id)
    return account.balance_cents if account is not None else 0


def apply_transaction(
    session_factory: sessionmaker,
    account_id: str,
    transaction_type: Literal["credit", "debit"],
    amount_cents: int,
    description: str,
) -> WalletTransaction:
    if amount_cents <= 0:
        raise ValueError("Transaction amount must be positive.")

    with session_factory.begin() as session:
        if transaction_type == "credit":
            if session.bind.dialect.name == "postgresql":
                insert_account = pg_insert(WalletAccount).values(account_id=account_id, balance_cents=0)
                session.execute(
                    insert_account.on_conflict_do_nothing(index_elements=[WalletAccount.account_id])
                )
            elif session.get(WalletAccount, account_id) is None:
                session.add(WalletAccount(account_id=account_id, balance_cents=0))
                session.flush()

        account = session.scalar(
            select(WalletAccount)
            .where(WalletAccount.account_id == account_id)
            .with_for_update()
        )
        if account is None or (transaction_type == "debit" and account.balance_cents < amount_cents):
            raise InsufficientFunds

        new_balance_cents = account.balance_cents + (
            amount_cents if transaction_type == "credit" else -amount_cents
        )
        account.balance_cents = new_balance_cents
        transaction = WalletTransaction(
            account_id=account_id,
            transaction_type=transaction_type,
            amount_cents=amount_cents,
            balance_after_cents=new_balance_cents,
            description=description,
            created_at=datetime.now(timezone.utc),
        )
        session.add(transaction)
        session.flush()
        return transaction


def get_transactions(session: Session, account_id: str) -> list[WalletTransaction]:
    statement = (
        select(WalletTransaction)
        .where(WalletTransaction.account_id == account_id)
        .order_by(WalletTransaction.created_at.desc(), WalletTransaction.id.desc())
        .limit(100)
    )
    return list(session.scalars(statement))

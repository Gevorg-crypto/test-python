from decimal import Decimal

from sanic import Blueprint, Request
from sanic.response import json
from sqlalchemy import select

from app.auth import require_auth
from app.database import AsyncSessionLocal
from app.models import Account, Payment, User

user_bp = Blueprint("users", url_prefix="/api/users")


def _account_to_dict(account: Account) -> dict:
    return {
        "id": account.id,
        "balance": str(account.balance),
        "created_at": account.created_at.isoformat(),
    }


def _payment_to_dict(payment: Payment) -> dict:
    return {
        "id": payment.id,
        "transaction_id": payment.transaction_id,
        "account_id": payment.account_id,
        "amount": str(payment.amount),
        "created_at": payment.created_at.isoformat(),
    }


@user_bp.get("/me")
async def get_me(request: Request):
    """Return the currently authenticated user's profile."""
    payload = require_auth(request)
    user_id = int(payload["sub"])

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

    if not user:
        return json({"error": "User not found."}, status=404)

    return json(
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
        }
    )


@user_bp.get("/me/accounts")
async def get_my_accounts(request: Request):
    """Return the list of accounts (with balances) for the authenticated user."""
    payload = require_auth(request)
    user_id = int(payload["sub"])

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Account).where(Account.user_id == user_id)
        )
        accounts = result.scalars().all()

    return json({"accounts": [_account_to_dict(a) for a in accounts]})


@user_bp.get("/me/payments")
async def get_my_payments(request: Request):
    """Return all payments for the authenticated user."""
    payload = require_auth(request)
    user_id = int(payload["sub"])

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Payment).where(Payment.user_id == user_id).order_by(Payment.created_at.desc())
        )
        payments = result.scalars().all()

    return json({"payments": [_payment_to_dict(p) for p in payments]})

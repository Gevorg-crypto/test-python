from decimal import Decimal

from sanic import Blueprint, Request
from sanic.response import json
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.database import AsyncSessionLocal
from app.models import Account, Payment, User
from app.security import compute_signature

payment_bp = Blueprint("payments", url_prefix="/api/payments")


@payment_bp.post("/webhook")
async def payment_webhook(request: Request):
    """
    Emulate a payment webhook from a third-party payment system.

    Expected JSON body:
        transaction_id  - unique transaction ID from the payment system
        account_id      - user's account ID
        user_id         - user's ID
        amount          - amount to credit
        signature       - SHA256 of {account_id}{amount}{transaction_id}{user_id}{secret_key}
    """
    data = request.json or {}

    # --- Validate required fields ---
    required = ("transaction_id", "account_id", "user_id", "amount", "signature")
    missing = [f for f in required if f not in data]
    if missing:
        return json({"error": f"Missing fields: {', '.join(missing)}"}, status=400)

    transaction_id = str(data["transaction_id"]).strip()
    account_id = data["account_id"]
    user_id = data["user_id"]
    amount = data["amount"]
    signature = str(data["signature"]).strip()

    # Basic type checks
    try:
        account_id = int(account_id)
        user_id = int(user_id)
        amount = Decimal(str(amount))
    except (ValueError, TypeError):
        return json({"error": "account_id and user_id must be integers, amount must be numeric."}, status=400)

    if amount <= 0:
        return json({"error": "amount must be positive."}, status=400)

    # --- Verify signature ---
    expected_signature = compute_signature(transaction_id, user_id, account_id, amount)
    if signature != expected_signature:
        return json({"error": "Invalid signature."}, status=400)

    async with AsyncSessionLocal() as session:
        # --- Verify user exists ---
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if not user:
            return json({"error": f"User {user_id} does not exist."}, status=404)

        # --- Check if transaction already processed (idempotency) ---
        existing_payment = await session.execute(
            select(Payment).where(Payment.transaction_id == transaction_id)
        )
        if existing_payment.scalar_one_or_none():
            return json(
                {"error": "Transaction already processed.", "transaction_id": transaction_id},
                status=409,
            )

        # --- Find or create account ---
        account_result = await session.execute(
            select(Account).where(Account.id == account_id, Account.user_id == user_id)
        )
        account = account_result.scalar_one_or_none()

        if account is None:
            # Create account with the specified ID (external system dictates it).
            # Use raw SQL INSERT so we can specify the PK directly.
            await session.execute(
                text(
                    "INSERT INTO accounts (id, user_id, balance) "
                    "VALUES (:id, :user_id, 0.00) "
                    "ON CONFLICT (id) DO NOTHING"
                ),
                {"id": account_id, "user_id": user_id},
            )
            # Advance the sequence past the manually inserted ID to avoid future collisions.
            await session.execute(
                text("SELECT setval('accounts_id_seq', GREATEST(nextval('accounts_id_seq'), :new_val))")
                , {"new_val": account_id}
            )
            await session.flush()
            # Reload the account row
            account_result = await session.execute(
                select(Account).where(Account.id == account_id)
            )
            account = account_result.scalar_one()

        # --- Record payment ---
        payment = Payment(
            transaction_id=transaction_id,
            account_id=account.id,
            user_id=user_id,
            amount=amount,
        )
        session.add(payment)

        # --- Credit account balance ---
        account.balance = account.balance + amount

        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            return json(
                {"error": "Transaction already processed.", "transaction_id": transaction_id},
                status=409,
            )

        await session.refresh(account)

    return json(
        {
            "message": "Payment processed successfully.",
            "transaction_id": transaction_id,
            "account_id": account.id,
            "user_id": user_id,
            "amount": str(amount),
            "new_balance": str(account.balance),
        },
        status=200,
    )

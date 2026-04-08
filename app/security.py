import hashlib

import bcrypt

from app.config import config


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


def compute_signature(transaction_id: str, user_id: int, account_id: int, amount) -> str:
    """
    Compute SHA256 signature for a payment webhook.

    Keys in alphabetical order: account_id, amount, transaction_id, user_id
    Concatenated as: {account_id}{amount}{transaction_id}{user_id}{secret_key}
    """
    amount_str = str(int(amount)) if float(amount) == int(float(amount)) else str(amount)
    raw = (
        f"{account_id}"
        f"{amount_str}"
        f"{transaction_id}"
        f"{user_id}"
        f"{config.PAYMENT_SECRET_KEY}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

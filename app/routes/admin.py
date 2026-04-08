from sanic import Blueprint, Request
from sanic.response import json
from sqlalchemy import select

from app.auth import require_admin
from app.database import AsyncSessionLocal
from app.models import Account, User
from app.security import hash_password

admin_bp = Blueprint("admin", url_prefix="/api/admin")


def _user_to_dict(user: User, include_accounts: bool = False) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat(),
    }
    if include_accounts:
        data["accounts"] = [
            {"id": a.id, "balance": str(a.balance), "created_at": a.created_at.isoformat()}
            for a in user.accounts
        ]
    return data


@admin_bp.get("/me")
async def admin_me(request: Request):
    """Return the currently authenticated admin's profile."""
    payload = require_admin(request)
    user_id = int(payload["sub"])

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

    if not user:
        return json({"error": "Admin not found."}, status=404)

    return json({"id": user.id, "email": user.email, "full_name": user.full_name})


@admin_bp.get("/users")
async def list_users(request: Request):
    """Return all users with their accounts and balances."""
    require_admin(request)

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.is_admin == False))
        users = result.scalars().all()

    return json({"users": [_user_to_dict(u, include_accounts=True) for u in users]})


@admin_bp.post("/users")
async def create_user(request: Request):
    """Create a new user."""
    require_admin(request)
    data = request.json or {}

    email = data.get("email", "").strip().lower()
    full_name = data.get("full_name", "").strip()
    password = data.get("password", "")

    if not email or not full_name or not password:
        return json({"error": "email, full_name, and password are required."}, status=400)

    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            return json({"error": "A user with this email already exists."}, status=409)

        user = User(
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
            is_admin=False,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    return json(_user_to_dict(user), status=201)


@admin_bp.put("/users/<user_id:int>")
async def update_user(request: Request, user_id: int):
    """Update an existing user's data."""
    require_admin(request)
    data = request.json or {}

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return json({"error": "User not found."}, status=404)

        if "email" in data:
            new_email = data["email"].strip().lower()
            if new_email != user.email:
                dup = await session.execute(select(User).where(User.email == new_email))
                if dup.scalar_one_or_none():
                    return json({"error": "Email already in use."}, status=409)
            user.email = new_email

        if "full_name" in data:
            user.full_name = data["full_name"].strip()

        if "password" in data and data["password"]:
            user.hashed_password = hash_password(data["password"])

        if "is_active" in data:
            user.is_active = bool(data["is_active"])

        await session.commit()
        await session.refresh(user)

    return json(_user_to_dict(user))


@admin_bp.delete("/users/<user_id:int>")
async def delete_user(request: Request, user_id: int):
    """Delete a user."""
    require_admin(request)

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return json({"error": "User not found."}, status=404)

        await session.delete(user)
        await session.commit()

    return json({"message": f"User {user_id} deleted successfully."})

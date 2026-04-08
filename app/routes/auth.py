from sanic import Blueprint, Request
from sanic.response import json
from sqlalchemy import select

from app.auth import create_access_token, require_admin, require_auth
from app.database import AsyncSessionLocal
from app.models import User
from app.security import hash_password, verify_password

auth_bp = Blueprint("auth", url_prefix="/api/auth")


@auth_bp.post("/login")
async def login(request: Request):
    """
    Authenticate a user or admin by email/password.
    Returns a JWT access token.
    """
    data = request.json or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return json({"error": "email and password are required."}, status=400)

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.hashed_password):
        return json({"error": "Invalid email or password."}, status=401)

    if not user.is_active:
        return json({"error": "Account is disabled."}, status=403)

    token = create_access_token(user.id, user.is_admin)
    return json(
        {
            "access_token": token,
            "token_type": "Bearer",
            "user": {
                "id": user.id,
                "email": user.email,
                "full_name": user.full_name,
                "is_admin": user.is_admin,
            },
        }
    )

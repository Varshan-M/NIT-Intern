"""Firebase Authentication token verification & Role-Based Access Control (RBAC)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

from fastapi import Depends, Header, HTTPException, status
from firebase_admin import auth as firebase_auth

from app.core.config import get_settings
from app.core.db import get_db, init_firebase

VALID_ROLES = {"admin", "salesman", "production", "accountant", "auditor", "owner"}


@dataclass
class CurrentUser:
    uid: str
    email: str
    name: str
    role: str


def _resolve_user_role(uid: str, email: str, token_role: str | None = None) -> tuple[str, str]:
    db = get_db()
    snap = db.collection("users").document(uid).get()
    if snap.exists:
        data = snap.to_dict() or {}
        return data.get("role", token_role or "salesman"), data.get("name", email.split("@")[0])
    if token_role and token_role in VALID_ROLES:
        return token_role, email.split("@")[0]
    return "salesman", email.split("@")[0]


def get_current_user(
    authorization: str | None = Header(default=None),
    x_mock_user_id: str | None = Header(default=None),
    x_mock_role: str | None = Header(default=None),
) -> CurrentUser:
    settings = get_settings()

    # If a real Firebase Bearer token is provided, verify it; otherwise allow mock headers when AUTH_MODE == "mock"
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
        try:
            init_firebase()
            decoded = firebase_auth.verify_id_token(token)
            uid = decoded["uid"]
            email = decoded.get("email", "")
            role, name = _resolve_user_role(uid, email, decoded.get("role"))
            return CurrentUser(uid=uid, email=email, name=name, role=role)
        except Exception as exc:
            if settings.AUTH_MODE != "mock":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"Invalid Firebase ID token: {exc}",
                ) from exc

    # Deterministic mock auth mode for automated testing & local dev without Firebase tokens
    if settings.AUTH_MODE == "mock":
        uid = x_mock_user_id or "test-admin"
        role = x_mock_role or "admin"
        if role not in VALID_ROLES:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Invalid role: {role}")
        db = get_db()
        snap = db.collection("users").document(uid).get()
        name = (snap.to_dict() or {}).get("name", uid) if snap.exists else uid
        email = (snap.to_dict() or {}).get("email", f"{uid}@snacks.local") if snap.exists else f"{uid}@snacks.local"
        return CurrentUser(uid=uid, email=email, name=name, role=role)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid Authorization Bearer token",
    )


def require_roles(*allowed_roles: str) -> Callable[[CurrentUser], CurrentUser]:
    allowed = set(allowed_roles)

    def _checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' is not permitted for this action. Required: {sorted(allowed)}",
            )
        return user

    return _checker

from __future__ import annotations

from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.db import get_db
from app.core.money import rupees_to_paise
from app.core.security import CurrentUser, get_current_user, require_roles

router = APIRouter(tags=["Auth & Audit"])


class RegisterProfileInput(BaseModel):
    name: str = Field(..., min_length=2)
    phone: str = Field(..., min_length=6)
    accountType: Literal["salesman", "customer"] = "salesman"
    customerType: Literal["retailer", "distributor"] = "retailer"
    state: str = "Tamil Nadu"
    stateCode: str = "33"
    gstin: str = ""
    address: str = ""


@router.post("/auth/register-profile")
def register_profile(payload: RegisterProfileInput, user: CurrentUser = Depends(get_current_user)):
    """Save signed-up Firebase user profile to Firestore (and create customer record if customer)."""
    db = get_db()
    role = "salesman"
    user_doc = {
        "id": user.uid,
        "name": payload.name,
        "email": user.email,
        "phone": payload.phone,
        "role": role,
        "accountType": payload.accountType,
    }
    db.collection("users").document(user.uid).set(user_doc, merge=True)

    if payload.accountType == "customer":
        db.collection("customers").document(user.uid).set(
            {
                "id": user.uid,
                "name": payload.name,
                "customerType": payload.customerType,
                "state": payload.state,
                "stateCode": payload.stateCode,
                "gstin": payload.gstin,
                "phone": payload.phone,
                "address": payload.address,
                "creditLimitRupees": 50000.0,
                "creditLimitPaise": rupees_to_paise(50000.0),
                "isActive": True,
            },
            merge=True,
        )
    return user_doc


@router.get("/auth/me")
def get_me(user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    snap = db.collection("users").document(user.uid).get()
    data = snap.to_dict() or {} if snap.exists else {}
    return {
        "uid": user.uid,
        "email": user.email,
        "name": data.get("name", user.name),
        "role": user.role,
        "accountType": data.get("accountType", "salesman"),
    }


@router.get("/audit/logs")
def list_audit_logs(user: CurrentUser = Depends(require_roles("admin", "auditor", "accountant", "owner"))):
    db = get_db()
    logs = [d.to_dict() for d in db.collection("auditLogs").stream()]
    logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return logs

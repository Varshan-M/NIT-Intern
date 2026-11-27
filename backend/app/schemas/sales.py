from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class OrderItemInput(BaseModel):
    productId: str
    quantity: int = Field(..., gt=0)
    unitPriceRupees: Optional[float] = Field(default=None, gt=0)


class OrderCreate(BaseModel):
    customerId: str
    items: list[OrderItemInput] = Field(..., min_length=1)
    notes: str = ""
    clientOfflineId: Optional[str] = None


class OrderApproveInput(BaseModel):
    items: Optional[list[OrderItemInput]] = None
    notes: str = ""


class OrderRejectInput(BaseModel):
    reason: str = Field(..., min_length=3)


class PaymentCreate(BaseModel):
    invoiceId: str
    amountRupees: float = Field(..., gt=0)
    method: Literal["cash", "upi", "neft", "cheque"] = "upi"
    referenceNo: str = ""
    notes: str = ""


class CreditNoteCreate(BaseModel):
    reason: str = Field(..., min_length=3)

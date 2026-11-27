from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class PurchaseCreate(BaseModel):
    supplierId: str
    materialId: str
    quantity: float = Field(..., gt=0)
    unit: str
    rateRupees: float = Field(..., gt=0)
    invoiceRef: str = ""
    batchNo: str = ""
    expiryDate: str = ""


class PurchaseOut(BaseModel):
    id: str
    supplierId: str
    supplierName: str
    materialId: str
    materialName: str
    quantity: float
    unit: str
    rateRupees: float
    ratePaise: int
    totalRupees: float
    totalPaise: int
    invoiceRef: str
    batchNo: str
    expiryDate: str
    timestamp: str
    createdBy: str


class StockAdjustmentCreate(BaseModel):
    itemId: str
    itemType: Literal["raw", "packaging", "finished"]
    deltaQty: float = Field(..., ne=0)
    unit: str
    reason: str = Field(..., min_length=3)


class StockLedgerEntryOut(BaseModel):
    id: str
    itemId: str
    itemName: str
    itemType: Literal["raw", "packaging", "finished"]
    movementType: str
    quantity: float
    unit: str
    balanceAfter: float
    sourceDocType: str
    sourceDocId: str
    userId: str
    userName: str
    reason: str
    timestamp: str


class StockBalanceOut(BaseModel):
    itemId: str
    itemName: str
    itemType: Literal["raw", "packaging", "finished"]
    unit: str
    quantity: float
    reorderLevel: float
    lowStock: bool
    wacRupees: float
    totalValueRupees: float

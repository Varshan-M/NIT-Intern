from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class MaterialConsumptionInput(BaseModel):
    materialId: str
    actualQty: float = Field(..., ge=0)
    unit: str


class ProductionRunCreate(BaseModel):
    productId: str
    batchMultiplier: float = Field(default=1.0, gt=0)
    rawConsumptions: list[MaterialConsumptionInput] = Field(default_factory=list)
    goodPackets: int = Field(..., ge=0)
    damagedPouches: int = Field(default=0, ge=0)
    cartonsUsed: int = Field(default=0, ge=0)
    labourCostRupees: float = Field(default=0.0, ge=0)
    gasPowerCostRupees: float = Field(default=0.0, ge=0)
    batchNumber: str = ""
    expiryDate: str = ""
    notes: str = ""


class OverheadUpdate(BaseModel):
    labourCostRupees: float = Field(..., ge=0)
    gasPowerCostRupees: float = Field(..., ge=0)


class MaterialVarianceOut(BaseModel):
    materialId: str
    materialName: str
    materialCategory: str
    unit: str
    plannedQty: float
    actualQty: float
    varianceQty: float
    variancePct: float
    isFlagged: bool
    unitCostRupees: float
    totalCostRupees: float


class ProductionRunOut(BaseModel):
    id: str
    batchNumber: str
    productId: str
    productName: str
    batchMultiplier: float
    expectedPackets: int
    goodPackets: int
    damagedPouches: int
    cartonsUsed: int
    yieldPct: float
    yieldVariancePct: float
    isYieldFlagged: bool
    materials: list[MaterialVarianceOut]
    materialCostRupees: float
    labourCostRupees: float
    gasPowerCostRupees: float
    totalCostRupees: float
    costPerPacketRupees: float
    sellingPriceRupees: float
    marginPerPacketRupees: float
    marginPct: float
    expiryDate: str
    notes: str
    timestamp: str
    createdBy: str

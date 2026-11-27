from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=40)
    name: str = Field(..., min_length=2, max_length=120)
    packSizeGrams: int = Field(..., gt=0)
    unit: str = "packet"
    sellingPriceRupees: float = Field(..., gt=0)
    gstRatePct: float = Field(default=5.0, ge=0, le=28)
    hsnCode: str = "21069099"
    packetsPerCarton: int = Field(default=20, gt=0)
    expectedYieldPackets: int = Field(default=200, gt=0)


class ProductOut(ProductCreate):
    id: str
    sellingPricePaise: int
    isActive: bool = True


class MaterialCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    category: Literal["raw", "packaging"]
    unit: str = Field(..., min_length=1, max_length=20)
    currentWacRupees: float = Field(default=0.0, ge=0)
    reorderLevel: float = Field(default=0.0, ge=0)
    openingQty: float = Field(default=0.0, ge=0)


class MaterialOut(MaterialCreate):
    id: str
    currentWacPaise: int
    isActive: bool = True


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    customerType: Literal["retailer", "distributor"] = "retailer"
    state: str = "Tamil Nadu"
    stateCode: str = "33"
    gstin: str = ""
    phone: str = ""
    address: str = ""
    creditLimitRupees: float = Field(default=100000.0, ge=0)


class CustomerOut(CustomerCreate):
    id: str
    creditLimitPaise: int
    isActive: bool = True


class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    state: str = "Tamil Nadu"
    stateCode: str = "33"
    gstin: str = ""
    phone: str = ""


class SupplierOut(SupplierCreate):
    id: str
    isActive: bool = True


class BomItemInput(BaseModel):
    materialId: str
    qtyPerBatch: float = Field(..., gt=0)
    unit: str


class BomItemOut(BomItemInput):
    materialName: str
    materialCategory: Literal["raw", "packaging"]


class BomCreate(BaseModel):
    productId: str
    expectedYieldPackets: int = Field(..., gt=0)
    items: list[BomItemInput] = Field(..., min_length=1)


class BomOut(BaseModel):
    id: str
    productId: str
    productName: str
    expectedYieldPackets: int
    items: list[BomItemOut]

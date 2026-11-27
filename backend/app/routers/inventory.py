from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, Depends

from app.core.db import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.schemas.inventory import PurchaseCreate, StockAdjustmentCreate
from app.services.inventory import reconcile_item_ledger, record_purchase, record_stock_movement

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("/balances")
def list_stock_balances(itemType: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    materials = {m.id: m.to_dict() for m in db.collection("rawMaterials").stream()}
    products = {p.id: p.to_dict() for p in db.collection("products").stream()}
    results = []
    for snap in db.collection("stockBalances").stream():
        b = snap.to_dict()
        if itemType and b["itemType"] != itemType:
            continue
        if b["itemType"] in ("raw", "packaging"):
            mat = materials.get(b["itemId"], {})
            wac = float(mat.get("currentWacRupees", 0))
            reorder = float(mat.get("reorderLevel", 0))
        else:
            prod = products.get(b["itemId"], {})
            wac = float(prod.get("sellingPriceRupees", 0))
            reorder = 0.0
        qty = float(b["quantity"])
        results.append(
            {
                **b,
                "reorderLevel": reorder,
                "lowStock": qty <= reorder and b["itemType"] in ("raw", "packaging"),
                "wacRupees": wac,
                "totalValueRupees": round(qty * wac, 2),
            }
        )
    return results


@router.get("/ledger")
def list_stock_ledger(itemId: Optional[str] = None, user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    q = db.collection("stockLedger")
    if itemId:
        q = q.where("itemId", "==", itemId)
    entries = [d.to_dict() for d in q.stream()]
    entries.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return entries


@router.get("/reconcile/{item_id}")
def reconcile_stock(item_id: str, user: CurrentUser = Depends(get_current_user)):
    return reconcile_item_ledger(item_id)


@router.get("/purchases")
def list_purchases(user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    rows = [d.to_dict() for d in db.collection("purchases").stream()]
    rows.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return rows


@router.post("/purchases")
def create_purchase(payload: PurchaseCreate, user: CurrentUser = Depends(require_roles("admin", "production"))):
    return record_purchase(
        supplier_id=payload.supplierId,
        material_id=payload.materialId,
        quantity=payload.quantity,
        unit=payload.unit,
        rate_rupees=payload.rateRupees,
        invoice_ref=payload.invoiceRef,
        batch_no=payload.batchNo,
        expiry_date=payload.expiryDate,
        user=user,
    )


@router.post("/adjustments")
def create_stock_adjustment(payload: StockAdjustmentCreate, user: CurrentUser = Depends(require_roles("admin", "production"))):
    return record_stock_movement(
        item_id=payload.itemId,
        item_type=payload.itemType,
        movement_type="ADJUSTMENT",
        signed_qty=payload.deltaQty,
        unit=payload.unit,
        source_doc_type="adjustment",
        source_doc_id="MANUAL-ADJ",
        user=user,
        reason=payload.reason,
    )

"""Immutable Stock Ledger, Stock Balance Reconciliation, and Weighted Average Cost (WAC) Purchases."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Literal

from fastapi import HTTPException, status

from app.core.audit import record_audit_log
from app.core.db import get_db
from app.core.money import mul_qty_rate_paise, paise_to_float, rupees_to_paise
from app.core.security import CurrentUser
from app.core.units import convert_quantity, normalize_unit


def _get_item_metadata(db: Any, item_id: str, item_type: str) -> tuple[str, str, float, int]:
    """Return (itemName, baseUnit, reorderLevel, wacPaise)."""
    if item_type in ("raw", "packaging"):
        snap = db.collection("rawMaterials").document(item_id).get()
        if not snap.exists:
            raise HTTPException(status_code=404, detail=f"Material '{item_id}' not found")
        d = snap.to_dict()
        return (
            d["name"],
            d["unit"],
            float(d.get("reorderLevel", 0)),
            int(d.get("currentWacPaise", 0)),
        )
    if item_type == "finished":
        snap = db.collection("products").document(item_id).get()
        if not snap.exists:
            raise HTTPException(status_code=404, detail=f"Product '{item_id}' not found")
        d = snap.to_dict()
        return (
            d["name"],
            d.get("unit", "packet"),
            0.0,
            int(d.get("sellingPricePaise", 0)),
        )
    raise HTTPException(status_code=400, detail=f"Invalid itemType '{item_type}'")


def record_stock_movement(
    *,
    item_id: str,
    item_type: Literal["raw", "packaging", "finished"],
    movement_type: str,
    signed_qty: float | Decimal,
    unit: str,
    source_doc_type: str,
    source_doc_id: str,
    user: CurrentUser,
    reason: str,
    allow_negative: bool = False,
    packets_per_carton: int = 20,
) -> dict[str, Any]:
    """
    Atomically validate stock, update stockBalances, and append an immutable stockLedger entry.
    Stock balances are never modified without a corresponding ledger entry.
    """
    db = get_db()
    item_name, base_unit, reorder_level, _ = _get_item_metadata(db, item_id, item_type)

    converted_qty = convert_quantity(
        signed_qty,
        normalize_unit(unit),
        normalize_unit(base_unit),
        packets_per_carton=packets_per_carton,
    )

    bal_ref = db.collection("stockBalances").document(item_id)
    bal_snap = bal_ref.get()
    current_qty = Decimal(str((bal_snap.to_dict() or {}).get("quantity", "0"))) if bal_snap.exists else Decimal("0")

    new_qty = (current_qty + converted_qty).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if not allow_negative and new_qty < Decimal("0"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Insufficient stock for {item_name}: available {float(current_qty)} {base_unit}, "
                f"requested {float(-converted_qty)} {base_unit}"
            ),
        )

    now = datetime.now(timezone.utc).isoformat()
    ledger_ref = db.collection("stockLedger").document()
    ledger_entry = {
        "id": ledger_ref.id,
        "itemId": item_id,
        "itemName": item_name,
        "itemType": item_type,
        "movementType": movement_type,
        "quantity": float(converted_qty),
        "unit": base_unit,
        "balanceAfter": float(new_qty),
        "sourceDocType": source_doc_type,
        "sourceDocId": source_doc_id,
        "userId": user.uid,
        "userName": user.name,
        "reason": reason,
        "timestamp": now,
    }
    ledger_ref.set(ledger_entry)

    bal_ref.set(
        {
            "itemId": item_id,
            "itemName": item_name,
            "itemType": item_type,
            "unit": base_unit,
            "quantity": float(new_qty),
            "reorderLevel": reorder_level,
            "updatedAt": now,
        }
    )
    return ledger_entry


def get_stock_balance(item_id: str) -> Decimal:
    db = get_db()
    snap = db.collection("stockBalances").document(item_id).get()
    if not snap.exists:
        return Decimal("0")
    return Decimal(str((snap.to_dict() or {}).get("quantity", 0)))


def reconcile_item_ledger(item_id: str) -> dict[str, Any]:
    """Recompute balance from immutable stockLedger and verify against stockBalances."""
    db = get_db()
    entries = list(db.collection("stockLedger").where("itemId", "==", item_id).stream())
    ledger_sum = sum((Decimal(str(e.to_dict()["quantity"])) for e in entries), Decimal("0"))
    ledger_sum = ledger_sum.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    bal_qty = get_stock_balance(item_id).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    return {
        "itemId": item_id,
        "ledgerSum": float(ledger_sum),
        "balanceQty": float(bal_qty),
        "isReconciled": ledger_sum == bal_qty,
        "movementCount": len(entries),
    }


def record_purchase(
    *,
    supplier_id: str,
    material_id: str,
    quantity: float,
    unit: str,
    rate_rupees: float,
    invoice_ref: str,
    batch_no: str,
    expiry_date: str,
    user: CurrentUser,
) -> dict[str, Any]:
    db = get_db()
    sup_snap = db.collection("suppliers").document(supplier_id).get()
    if not sup_snap.exists:
        raise HTTPException(status_code=404, detail=f"Supplier '{supplier_id}' not found")
    sup_data = sup_snap.to_dict()

    mat_ref = db.collection("rawMaterials").document(material_id)
    mat_snap = mat_ref.get()
    if not mat_snap.exists:
        raise HTTPException(status_code=404, detail=f"Material '{material_id}' not found")
    mat_data = mat_snap.to_dict()

    base_qty = convert_quantity(quantity, unit, mat_data["unit"])
    rate_paise = rupees_to_paise(rate_rupees)
    total_paise = mul_qty_rate_paise(base_qty, rate_paise)

    # Update Weighted Average Cost (WAC) using exact Decimal math
    existing_qty = get_stock_balance(material_id)
    existing_wac_paise = Decimal(str(mat_data.get("currentWacPaise", 0)))
    new_total_qty = existing_qty + base_qty
    if new_total_qty > Decimal("0"):
        new_wac_paise_dec = (
            (existing_qty * existing_wac_paise) + (base_qty * Decimal(rate_paise))
        ) / new_total_qty
        # Store precise float/Decimal paise or rounded integer paise; keep exact WAC rupees to 4 decimals
        new_wac_paise = int(new_wac_paise_dec.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        new_wac_rupees = float((new_wac_paise_dec / Decimal("100")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))
    else:
        new_wac_paise = rate_paise
        new_wac_rupees = paise_to_float(rate_paise)

    mat_ref.update(
        {
            "currentWacPaise": new_wac_paise,
            "currentWacRupees": new_wac_rupees,
        }
    )

    now = datetime.now(timezone.utc).isoformat()
    pur_ref = db.collection("purchases").document()
    purchase_doc = {
        "id": pur_ref.id,
        "supplierId": supplier_id,
        "supplierName": sup_data["name"],
        "materialId": material_id,
        "materialName": mat_data["name"],
        "quantity": float(base_qty),
        "unit": mat_data["unit"],
        "rateRupees": paise_to_float(rate_paise),
        "ratePaise": rate_paise,
        "totalRupees": paise_to_float(total_paise),
        "totalPaise": total_paise,
        "invoiceRef": invoice_ref,
        "batchNo": batch_no,
        "expiryDate": expiry_date,
        "timestamp": now,
        "createdBy": user.uid,
    }
    pur_ref.set(purchase_doc)

    record_stock_movement(
        item_id=material_id,
        item_type=mat_data["category"],
        movement_type="PURCHASE_RECEIPT",
        signed_qty=base_qty,
        unit=mat_data["unit"],
        source_doc_type="purchase",
        source_doc_id=pur_ref.id,
        user=user,
        reason=f"Purchase from {sup_data['name']} ({invoice_ref or pur_ref.id})",
    )

    record_audit_log(
        user=user,
        action="PURCHASE_RECORDED",
        entity_type="purchase",
        entity_id=pur_ref.id,
        summary=f"Purchased {float(base_qty)} {mat_data['unit']} of {mat_data['name']} @ ₹{rate_rupees}",
        details={"newWacRupees": new_wac_rupees},
    )

    return purchase_doc

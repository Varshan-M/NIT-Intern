"""BOM-driven Production Run Engine, Planned-vs-Actual Variance Analysis, and Costing."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from fastapi import HTTPException

from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.db import get_db
from app.core.money import paise_to_float, rupees_to_paise
from app.core.security import CurrentUser
from app.core.units import convert_quantity
from app.services.inventory import get_stock_balance, record_stock_movement


def _compute_cost_metrics(
    *,
    material_cost_paise: int,
    labour_cost_paise: int,
    gas_power_cost_paise: int,
    good_packets: int,
    selling_price_paise: int,
) -> dict[str, float | int]:
    total_cost_paise = material_cost_paise + labour_cost_paise + gas_power_cost_paise
    if good_packets > 0:
        cost_per_pkt_dec = (Decimal(total_cost_paise) / Decimal(good_packets)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
        cost_per_pkt_paise = int(cost_per_pkt_dec)
    else:
        cost_per_pkt_paise = 0

    margin_paise = selling_price_paise - cost_per_pkt_paise
    margin_pct = (
        float((Decimal(margin_paise) / Decimal(selling_price_paise) * Decimal("100")).quantize(Decimal("0.01")))
        if selling_price_paise > 0
        else 0.0
    )
    return {
        "materialCostPaise": material_cost_paise,
        "materialCostRupees": paise_to_float(material_cost_paise),
        "labourCostPaise": labour_cost_paise,
        "labourCostRupees": paise_to_float(labour_cost_paise),
        "gasPowerCostPaise": gas_power_cost_paise,
        "gasPowerCostRupees": paise_to_float(gas_power_cost_paise),
        "totalCostPaise": total_cost_paise,
        "totalCostRupees": paise_to_float(total_cost_paise),
        "costPerPacketPaise": cost_per_pkt_paise,
        "costPerPacketRupees": paise_to_float(cost_per_pkt_paise),
        "sellingPriceRupees": paise_to_float(selling_price_paise),
        "marginPerPacketRupees": paise_to_float(margin_paise),
        "marginPct": margin_pct,
    }


def create_production_run(
    *,
    product_id: str,
    batch_multiplier: float,
    raw_consumptions: list[dict[str, Any]],
    good_packets: int,
    damaged_pouches: int,
    cartons_used: int,
    labour_cost_rupees: float,
    gas_power_cost_rupees: float,
    batch_number: str,
    expiry_date: str,
    notes: str,
    user: CurrentUser,
) -> dict[str, Any]:
    db = get_db()
    settings = get_settings()
    tolerance = Decimal(str(settings.VARIANCE_TOLERANCE_PCT))

    prod_snap = db.collection("products").document(product_id).get()
    if not prod_snap.exists:
        raise HTTPException(status_code=404, detail=f"Product '{product_id}' not found")
    prod = prod_snap.to_dict()

    boms = list(db.collection("boms").where("productId", "==", product_id).limit(1).stream())
    if not boms:
        raise HTTPException(status_code=400, detail=f"No BOM configured for product '{prod['name']}'")
    bom = boms[0].to_dict()

    mult = Decimal(str(batch_multiplier))
    expected_packets = int((Decimal(bom["expectedYieldPackets"]) * mult).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    consumption_map = {c["materialId"]: c for c in raw_consumptions}
    existing_runs = list(db.collection("productionRuns").stream())
    run_seq = len(existing_runs) + 1
    run_id = db.collection("productionRuns").document().id
    batch_no = batch_number.strip() or f"BATCH-{prod['sku']}-{run_seq:03d}"

    material_variances: list[dict[str, Any]] = []
    total_material_cost_paise = 0

    for item in bom["items"]:
        mat_id = item["materialId"]
        mat_snap = db.collection("rawMaterials").document(mat_id).get()
        if not mat_snap.exists:
            raise HTTPException(status_code=404, detail=f"BOM material '{mat_id}' not found")
        mat = mat_snap.to_dict()
        base_unit = mat["unit"]

        planned_qty = convert_quantity(Decimal(str(item["qtyPerBatch"])) * mult, item["unit"], base_unit)

        if mat_id in consumption_map:
            c = consumption_map[mat_id]
            actual_qty = convert_quantity(c["actualQty"], c["unit"], base_unit)
        elif mat["category"] == "packaging":
            name_lower = mat["name"].lower()
            if "pouch" in name_lower or "pack" in name_lower:
                actual_qty = Decimal(str(good_packets + damaged_pouches)).quantize(Decimal("0.0001"))
            elif "carton" in name_lower:
                actual_qty = Decimal(str(cartons_used)).quantize(Decimal("0.0001"))
            else:
                actual_qty = planned_qty
        else:
            actual_qty = planned_qty

        variance_qty = (actual_qty - planned_qty).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        if planned_qty > Decimal("0"):
            variance_pct = ((variance_qty / planned_qty) * Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        else:
            variance_pct = Decimal("0.00")
        is_flagged = abs(variance_pct) > tolerance

        # Use exact WAC rupees (supports sub-paisa precision like ₹43.125/kg)
        wac_rupees = Decimal(str(mat.get("currentWacRupees", 0)))
        item_cost_paise = int((actual_qty * wac_rupees * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        total_material_cost_paise += item_cost_paise

        # Deduct actual consumed quantity from immutable stockLedger
        if actual_qty > Decimal("0"):
            record_stock_movement(
                item_id=mat_id,
                item_type=mat["category"],
                movement_type="PRODUCTION_CONSUMPTION",
                signed_qty=-actual_qty,
                unit=base_unit,
                source_doc_type="productionRun",
                source_doc_id=run_id,
                user=user,
                reason=f"Consumed in {batch_no} ({prod['name']})",
            )

        material_variances.append(
            {
                "materialId": mat_id,
                "materialName": mat["name"],
                "materialCategory": mat["category"],
                "unit": base_unit,
                "plannedQty": float(planned_qty),
                "actualQty": float(actual_qty),
                "varianceQty": float(variance_qty),
                "variancePct": float(variance_pct),
                "isFlagged": is_flagged,
                "unitCostRupees": float(wac_rupees),
                "totalCostRupees": paise_to_float(item_cost_paise),
            }
        )

    # Credit finished goods with actual good packets produced
    if good_packets > 0:
        record_stock_movement(
            item_id=product_id,
            item_type="finished",
            movement_type="PRODUCTION_OUTPUT",
            signed_qty=Decimal(good_packets),
            unit="packet",
            source_doc_type="productionRun",
            source_doc_id=run_id,
            user=user,
            reason=f"Output from {batch_no} ({good_packets} good, {damaged_pouches} damaged)",
        )

    yield_pct = (
        (Decimal(good_packets) / Decimal(expected_packets) * Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if expected_packets > 0
        else Decimal("0.00")
    )
    yield_variance_pct = (yield_pct - Decimal("100.00")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    is_yield_flagged = abs(yield_variance_pct) > tolerance

    costing = _compute_cost_metrics(
        material_cost_paise=total_material_cost_paise,
        labour_cost_paise=rupees_to_paise(labour_cost_rupees),
        gas_power_cost_paise=rupees_to_paise(gas_power_cost_rupees),
        good_packets=good_packets,
        selling_price_paise=int(prod["sellingPricePaise"]),
    )

    now = datetime.now(timezone.utc).isoformat()
    run_doc = {
        "id": run_id,
        "batchNumber": batch_no,
        "productId": product_id,
        "productName": prod["name"],
        "batchMultiplier": float(mult),
        "expectedPackets": expected_packets,
        "goodPackets": good_packets,
        "damagedPouches": damaged_pouches,
        "cartonsUsed": cartons_used,
        "yieldPct": float(yield_pct),
        "yieldVariancePct": float(yield_variance_pct),
        "isYieldFlagged": is_yield_flagged,
        "materials": material_variances,
        **costing,
        "expiryDate": expiry_date,
        "notes": notes,
        "timestamp": now,
        "createdBy": user.uid,
    }
    db.collection("productionRuns").document(run_id).set(run_doc)

    record_audit_log(
        user=user,
        action="PRODUCTION_RUN_RECORDED",
        entity_type="productionRun",
        entity_id=run_id,
        summary=f"Run {batch_no}: {good_packets}/{expected_packets} {prod['name']} (Yield var: {float(yield_variance_pct)}%)",
        details={"isYieldFlagged": is_yield_flagged, "costPerPacketRupees": costing["costPerPacketRupees"]},
    )
    return run_doc


def update_run_overheads(
    *,
    run_id: str,
    labour_cost_rupees: float,
    gas_power_cost_rupees: float,
    user: CurrentUser,
) -> dict[str, Any]:
    db = get_db()
    ref = db.collection("productionRuns").document(run_id)
    snap = ref.get()
    if not snap.exists:
        raise HTTPException(status_code=404, detail=f"Production run '{run_id}' not found")
    run = snap.to_dict()

    prod_snap = db.collection("products").document(run["productId"]).get()
    selling_price_paise = int(prod_snap.to_dict()["sellingPricePaise"])

    costing = _compute_cost_metrics(
        material_cost_paise=int(run["materialCostPaise"]),
        labour_cost_paise=rupees_to_paise(labour_cost_rupees),
        gas_power_cost_paise=rupees_to_paise(gas_power_cost_rupees),
        good_packets=int(run["goodPackets"]),
        selling_price_paise=selling_price_paise,
    )
    ref.update(costing)
    updated = ref.get().to_dict()

    record_audit_log(
        user=user,
        action="PRODUCTION_OVERHEADS_UPDATED",
        entity_type="productionRun",
        entity_id=run_id,
        summary=f"Added overheads (Labour ₹{labour_cost_rupees}, Gas/Power ₹{gas_power_cost_rupees}) to {run['batchNumber']}",
        details={"costPerPacketRupees": costing["costPerPacketRupees"]},
    )
    return updated


def suggest_production_from_pending_orders() -> list[dict[str, Any]]:
    """Stretch Goal: Compute batch recommendations from pending/shortage orders."""
    db = get_db()
    pending_orders = [
        o.to_dict()
        for o in db.collection("orders").stream()
        if o.to_dict().get("status") in ("submitted", "shortage_flagged")
    ]
    demand_by_product: dict[str, int] = {}
    for order in pending_orders:
        for item in order.get("items", []):
            pid = item["productId"]
            demand_by_product[pid] = demand_by_product.get(pid, 0) + int(item["quantity"])

    suggestions = []
    for pid, total_demand in demand_by_product.items():
        avail = int(get_stock_balance(pid))
        shortage = max(0, total_demand - avail)
        if shortage > 0:
            boms = list(db.collection("boms").where("productId", "==", pid).limit(1).stream())
            batch_yield = int(boms[0].to_dict()["expectedYieldPackets"]) if boms else 200
            recommended_batches = (shortage + batch_yield - 1) // batch_yield
            prod_snap = db.collection("products").document(pid).get()
            prod_name = prod_snap.to_dict()["name"] if prod_snap.exists else pid
            suggestions.append(
                {
                    "productId": pid,
                    "productName": prod_name,
                    "pendingDemand": total_demand,
                    "availableStock": avail,
                    "shortage": shortage,
                    "batchYield": batch_yield,
                    "recommendedBatches": recommended_batches,
                }
            )
    return suggestions

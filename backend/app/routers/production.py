from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.db import get_db
from app.core.security import CurrentUser, get_current_user, require_roles
from app.schemas.production import OverheadUpdate, ProductionRunCreate
from app.services.production import create_production_run, suggest_production_from_pending_orders, update_run_overheads

router = APIRouter(prefix="/production", tags=["Production"])


@router.get("/runs")
def list_production_runs(user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    runs = [d.to_dict() for d in db.collection("productionRuns").stream()]
    runs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return runs


@router.post("/runs")
def start_production_run(payload: ProductionRunCreate, user: CurrentUser = Depends(require_roles("admin", "production"))):
    return create_production_run(
        product_id=payload.productId,
        batch_multiplier=payload.batchMultiplier,
        raw_consumptions=[c.model_dump() for c in payload.rawConsumptions],
        good_packets=payload.goodPackets,
        damaged_pouches=payload.damagedPouches,
        cartons_used=payload.cartonsUsed,
        labour_cost_rupees=payload.labourCostRupees,
        gas_power_cost_rupees=payload.gasPowerCostRupees,
        batch_number=payload.batchNumber,
        expiry_date=payload.expiryDate,
        notes=payload.notes,
        user=user,
    )


@router.post("/runs/{run_id}/overheads")
def add_overheads(run_id: str, payload: OverheadUpdate, user: CurrentUser = Depends(require_roles("admin", "production"))):
    return update_run_overheads(
        run_id=run_id,
        labour_cost_rupees=payload.labourCostRupees,
        gas_power_cost_rupees=payload.gasPowerCostRupees,
        user=user,
    )


@router.get("/plan-suggestions")
def get_plan_suggestions(user: CurrentUser = Depends(get_current_user)):
    return suggest_production_from_pending_orders()

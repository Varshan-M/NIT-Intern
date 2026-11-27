"""Auditor Dashboard Aggregations and Section 4.6 Monthly Audit Reports."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from app.core.db import get_db
from app.core.money import paise_to_float


def _in_date_range(ts: str, start_date: Optional[str], end_date: Optional[str]) -> bool:
    if not ts:
        return True
    day = ts[:10]
    if start_date and day < start_date:
        return False
    if end_date and day > end_date:
        return False
    return True


def _stream_col(db: Any, name: str) -> list[Any]:
    return list(db.collection(name).stream())


def get_auditor_dashboard_summary() -> dict[str, Any]:
    db = get_db()

    with ThreadPoolExecutor(max_workers=7) as pool:
        f_bal = pool.submit(_stream_col, db, "stockBalances")
        f_mat = pool.submit(_stream_col, db, "rawMaterials")
        f_runs = pool.submit(_stream_col, db, "productionRuns")
        f_ord = pool.submit(_stream_col, db, "orders")
        f_inv = pool.submit(_stream_col, db, "invoices")
        f_pur = pool.submit(_stream_col, db, "purchases")

        balances = [b.to_dict() for b in f_bal.result()]
        materials = {m.id: m.to_dict() for m in f_mat.result()}
        raw_runs = f_runs.result()
        raw_orders = f_ord.result()
        raw_invoices = f_inv.result()
        raw_purchases = f_pur.result()

    raw_stock_value_paise = 0
    finished_goods_packets = 0
    low_stock_alerts = []

    for b in balances:
        qty = Decimal(str(b["quantity"]))
        if b["itemType"] in ("raw", "packaging"):
            mat = materials.get(b["itemId"], {})
            wac = Decimal(str(mat.get("currentWacRupees", 0)))
            raw_stock_value_paise += int((qty * wac * Decimal("100")).quantize(Decimal("1")))
            if float(qty) <= float(mat.get("reorderLevel", 0)):
                low_stock_alerts.append(
                    {
                        "itemId": b["itemId"],
                        "itemName": b["itemName"],
                        "quantity": float(qty),
                        "reorderLevel": float(mat.get("reorderLevel", 0)),
                        "unit": b["unit"],
                    }
                )
        elif b["itemType"] == "finished":
            finished_goods_packets += int(qty)

    runs = [r.to_dict() for r in raw_runs]
    total_good_produced = sum(int(r["goodPackets"]) for r in runs)
    total_expected_produced = sum(int(r["expectedPackets"]) for r in runs)
    total_damaged = sum(int(r["damagedPouches"]) for r in runs)
    avg_yield_pct = round((total_good_produced / total_expected_produced) * 100, 2) if total_expected_produced else 0.0
    variance_alerts = []
    for r in runs:
        if r.get("isYieldFlagged"):
            variance_alerts.append(
                {
                    "runId": r["id"],
                    "batchNumber": r["batchNumber"],
                    "type": "YIELD_VARIANCE",
                    "message": f"Yield variance {r['yieldVariancePct']}% ({r['goodPackets']}/{r['expectedPackets']} pkts)",
                    "variancePct": r["yieldVariancePct"],
                }
            )
        for m in r.get("materials", []):
            if m.get("isFlagged"):
                variance_alerts.append(
                    {
                        "runId": r["id"],
                        "batchNumber": r["batchNumber"],
                        "type": "MATERIAL_VARIANCE",
                        "message": f"{m['materialName']} variance {m['variancePct']}% ({m['actualQty']} vs {m['plannedQty']} {m['unit']})",
                        "variancePct": m["variancePct"],
                    }
                )

    orders = [o.to_dict() for o in raw_orders]
    pending_orders = [o for o in orders if o["status"] == "submitted"]
    shortage_orders = [o for o in orders if o.get("hasStockShortage")]

    invoices = [i.to_dict() for i in raw_invoices if i.to_dict().get("status") == "posted"]
    total_sales_paise = sum(int(i["totalPaise"]) for i in invoices)
    total_taxable_paise = sum(int(i["taxablePaise"]) for i in invoices)
    total_cgst_paise = sum(int(i["cgstPaise"]) for i in invoices)
    total_sgst_paise = sum(int(i["sgstPaise"]) for i in invoices)
    total_igst_paise = sum(int(i["igstPaise"]) for i in invoices)
    total_outstanding_paise = sum(int(i["outstandingPaise"]) for i in invoices)
    total_paid_paise = sum(int(i["paidPaise"]) for i in invoices)
    pending_dispatches = [i for i in invoices if i["dispatchStatus"] == "pending"]

    purchases = [p.to_dict() for p in raw_purchases]
    total_purchases_paise = sum(int(p["totalPaise"]) for p in purchases)
    total_overheads_paise = sum(int(r.get("labourCostPaise", 0)) + int(r.get("gasPowerCostPaise", 0)) for r in runs)

    return {
        "kpis": {
            "rawStockValueRupees": paise_to_float(raw_stock_value_paise),
            "finishedGoodsPackets": finished_goods_packets,
            "todayProductionPackets": total_good_produced,
            "totalSalesRupees": paise_to_float(total_sales_paise),
            "pendingOrdersCount": len(pending_orders),
            "pendingDispatchesCount": len(pending_dispatches),
            "outstandingPaymentsRupees": paise_to_float(total_outstanding_paise),
            "collectedPaymentsRupees": paise_to_float(total_paid_paise),
            "avgYieldPct": avg_yield_pct,
            "totalDamagedPouches": total_damaged,
            "varianceAlertsCount": len(variance_alerts),
            "lowStockAlertsCount": len(low_stock_alerts),
            "shortageOrdersCount": len(shortage_orders),
            "totalPurchasesRupees": paise_to_float(total_purchases_paise),
            "totalOverheadsRupees": paise_to_float(total_overheads_paise),
        },
        "gstSummary": {
            "taxableRupees": paise_to_float(total_taxable_paise),
            "cgstRupees": paise_to_float(total_cgst_paise),
            "sgstRupees": paise_to_float(total_sgst_paise),
            "igstRupees": paise_to_float(total_igst_paise),
            "totalGstRupees": paise_to_float(total_cgst_paise + total_sgst_paise + total_igst_paise),
        },
        "alerts": {
            "variances": variance_alerts,
            "lowStock": low_stock_alerts,
            "shortages": [
                {
                    "orderId": o["id"],
                    "orderNumber": o["orderNumber"],
                    "customerName": o["customerName"],
                    "items": [i for i in o["items"] if i.get("shortageQty", 0) > 0],
                }
                for o in shortage_orders
            ],
        },
        "charts": {
            "stockLevels": [
                {"name": b["itemName"], "quantity": b["quantity"], "unit": b["unit"], "type": b["itemType"]}
                for b in balances
            ],
            "productionTrend": [
                {
                    "batch": r["batchNumber"],
                    "expected": r["expectedPackets"],
                    "actual": r["goodPackets"],
                    "damaged": r["damagedPouches"],
                    "costPerPacket": r["costPerPacketRupees"],
                }
                for r in runs
            ],
            "salesByCustomer": [
                {
                    "customer": i["customerName"],
                    "total": i["totalRupees"],
                    "paid": i["paidRupees"],
                    "outstanding": i["outstandingRupees"],
                }
                for i in invoices
            ],
            "materialVariance": [
                {
                    "material": m["materialName"],
                    "planned": m["plannedQty"],
                    "actual": m["actualQty"],
                    "variancePct": m["variancePct"],
                }
                for r in runs
                for m in r.get("materials", [])
            ],
        },
    }


def get_sales_register(start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict[str, Any]:
    db = get_db()
    invoices = [
        i.to_dict()
        for i in db.collection("invoices").stream()
        if _in_date_range(i.to_dict().get("createdAt", ""), start_date, end_date)
    ]
    return {
        "rows": invoices,
        "summary": {
            "count": len(invoices),
            "taxableRupees": round(sum(i["taxableRupees"] for i in invoices if i["status"] == "posted"), 2),
            "totalRupees": round(sum(i["totalRupees"] for i in invoices if i["status"] == "posted"), 2),
        },
    }


def get_gst_summary(start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict[str, Any]:
    db = get_db()
    invoices = [
        i.to_dict()
        for i in db.collection("invoices").stream()
        if i.to_dict().get("status") == "posted"
        and _in_date_range(i.to_dict().get("createdAt", ""), start_date, end_date)
    ]
    intra = [i for i in invoices if i["supplyType"] == "INTRA_STATE"]
    inter = [i for i in invoices if i["supplyType"] == "INTER_STATE"]
    return {
        "gstr3b": {
            "outwardTaxableRupees": round(sum(i["taxableRupees"] for i in invoices), 2),
            "cgstRupees": round(sum(i["cgstRupees"] for i in invoices), 2),
            "sgstRupees": round(sum(i["sgstRupees"] for i in invoices), 2),
            "igstRupees": round(sum(i["igstRupees"] for i in invoices), 2),
            "intraStateCount": len(intra),
            "interStateCount": len(inter),
        },
        "gstr1Invoices": invoices,
    }


def get_purchase_register(start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict[str, Any]:
    db = get_db()
    purchases = [
        p.to_dict()
        for p in db.collection("purchases").stream()
        if _in_date_range(p.to_dict().get("timestamp", ""), start_date, end_date)
    ]
    return {
        "rows": purchases,
        "totalRupees": round(sum(p["totalRupees"] for p in purchases), 2),
    }


def get_production_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict[str, Any]:
    db = get_db()
    runs = [
        r.to_dict()
        for r in db.collection("productionRuns").stream()
        if _in_date_range(r.to_dict().get("timestamp", ""), start_date, end_date)
    ]
    return {"rows": runs}


def get_payments_and_ageing(start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict[str, Any]:
    db = get_db()
    payments = [
        p.to_dict()
        for p in db.collection("payments").stream()
        if _in_date_range(p.to_dict().get("timestamp", ""), start_date, end_date)
    ]
    invoices = [
        i.to_dict()
        for i in db.collection("invoices").stream()
        if i.to_dict().get("status") == "posted" and int(i.to_dict().get("outstandingPaise", 0)) > 0
    ]
    now = datetime.now(timezone.utc)
    ageing = []
    for inv in invoices:
        created = datetime.fromisoformat(inv["createdAt"].replace("Z", "+00:00"))
        days = max(0, (now - created).days)
        bucket = "0-30 days" if days <= 30 else "31-60 days" if days <= 60 else "61-90 days" if days <= 90 else "90+ days"
        ageing.append(
            {
                "invoiceNumber": inv["invoiceNumber"],
                "customerName": inv["customerName"],
                "totalRupees": inv["totalRupees"],
                "paidRupees": inv["paidRupees"],
                "outstandingRupees": inv["outstandingRupees"],
                "ageDays": days,
                "bucket": bucket,
            }
        )
    return {
        "payments": payments,
        "outstandingAgeing": ageing,
        "totalCollectedRupees": round(sum(p["amountRupees"] for p in payments), 2),
        "totalOutstandingRupees": round(sum(a["outstandingRupees"] for a in ageing), 2),
    }

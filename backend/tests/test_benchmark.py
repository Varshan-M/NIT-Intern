"""End-to-End Mandatory Section 5 Benchmark Test Suite."""

import os

os.environ["USE_MOCK_DB"] = "true"
os.environ["AUTH_MODE"] = "mock"

from fastapi.testclient import TestClient

from app.core.db import get_mock_db
from app.main import app

client = TestClient(app)

ADMIN_HEADERS = {"X-Mock-User-Id": "admin-1", "X-Mock-Role": "admin"}
PROD_HEADERS = {"X-Mock-User-Id": "production-1", "X-Mock-Role": "production"}
SALES_A_HEADERS = {"X-Mock-User-Id": "salesman-a", "X-Mock-Role": "salesman"}
SALES_B_HEADERS = {"X-Mock-User-Id": "salesman-b", "X-Mock-Role": "salesman"}
AUDITOR_HEADERS = {"X-Mock-User-Id": "auditor-1", "X-Mock-Role": "auditor"}


def test_section5_mandatory_benchmark_end_to_end():
    get_mock_db().clear()

    # Step 0: Seed Section 5 master data and opening stock
    res = client.post("/masters/seed-benchmark", headers=ADMIN_HEADERS)
    assert res.status_code == 200

    # Step 1: Record a purchase of 60 kg flour at Rs 45/kg
    res = client.post(
        "/inventory/purchases",
        headers=PROD_HEADERS,
        json={
            "supplierId": "sup-kaveri",
            "materialId": "mat-flour",
            "quantity": 60,
            "unit": "kg",
            "rateRupees": 45.0,
            "invoiceRef": "PUR-001",
        },
    )
    assert res.status_code == 200
    assert res.json()["totalRupees"] == 2700.0

    # Step 2 & 3: Start production run of Murukku 200 g
    res = client.post(
        "/production/runs",
        headers=PROD_HEADERS,
        json={
            "productId": "prod-murukku-200g",
            "batchMultiplier": 1.0,
            "rawConsumptions": [
                {"materialId": "mat-flour", "actualQty": 40.0, "unit": "kg"},
                {"materialId": "mat-oil", "actualQty": 10.5, "unit": "L"},
                {"materialId": "mat-spice", "actualQty": 1.2, "unit": "kg"},
            ],
            "goodPackets": 188,
            "damagedPouches": 6,
            "cartonsUsed": 9,
        },
    )
    assert res.status_code == 200
    run = res.json()
    run_id = run["id"]

    # Check Yield & Material Variances
    assert run["expectedPackets"] == 200
    assert run["goodPackets"] == 188
    assert run["yieldVariancePct"] == -6.0
    assert run["isYieldFlagged"] is True

    oil_var = next(m for m in run["materials"] if m["materialId"] == "mat-oil")
    assert oil_var["variancePct"] == 5.0
    assert oil_var["isFlagged"] is True

    # Check Stock Balances after production
    balances = {b["itemId"]: b["quantity"] for b in client.get("/inventory/balances", headers=AUDITOR_HEADERS).json()}
    assert balances["mat-flour"] == 120.0  # 100 + 60 - 40
    assert balances["mat-oil"] == 19.5     # 30 - 10.5
    assert balances["mat-pouch"] == 306.0  # 500 - (188 + 6)
    assert balances["mat-carton"] == 21.0  # 30 - 9
    assert balances["prod-murukku-200g"] == 238.0  # 50 + 188

    # Step 4: Salesman A places order for Retailer A (TN): 150 packets
    res = client.post(
        "/sales/orders",
        headers=SALES_A_HEADERS,
        json={
            "customerId": "cust-retailer-a",
            "items": [{"productId": "prod-murukku-200g", "quantity": 150}],
        },
    )
    assert res.status_code == 200
    order_a = res.json()
    assert order_a["hasStockShortage"] is False

    # Step 5: Admin approves, raises GST invoice (CGST + SGST), and dispatches
    res = client.post(f"/sales/orders/{order_a['id']}/approve", headers=ADMIN_HEADERS, json={})
    assert res.status_code == 200
    inv_a = res.json()
    assert inv_a["supplyType"] == "INTRA_STATE"
    assert inv_a["taxableRupees"] == 7500.0
    assert inv_a["cgstRupees"] == 187.50
    assert inv_a["sgstRupees"] == 187.50
    assert inv_a["igstRupees"] == 0.0
    assert inv_a["totalRupees"] == 7875.0

    res = client.post(f"/sales/invoices/{inv_a['id']}/dispatch", headers=ADMIN_HEADERS)
    assert res.status_code == 200

    balances = {b["itemId"]: b["quantity"] for b in client.get("/inventory/balances", headers=AUDITOR_HEADERS).json()}
    assert balances["prod-murukku-200g"] == 88.0  # 238 - 150

    # Step 6: Salesman B places order for Distributor B (KA): 120 packets
    res = client.post(
        "/sales/orders",
        headers=SALES_B_HEADERS,
        json={
            "customerId": "cust-distributor-b",
            "items": [{"productId": "prod-murukku-200g", "quantity": 120}],
        },
    )
    assert res.status_code == 200
    order_b = res.json()
    assert order_b["hasStockShortage"] is True
    assert order_b["items"][0]["shortageQty"] == 32
    assert order_b["supplyType"] == "INTER_STATE"
    assert order_b["igstRupees"] == 300.0  # 5% of 6000

    # Admin approval must block due to 32-packet shortage
    res = client.post(f"/sales/orders/{order_b['id']}/approve", headers=ADMIN_HEADERS, json={})
    assert res.status_code == 400
    assert "shortage of 32 packets" in res.json()["detail"]

    # Step 7: Record payment of Rs 4,000 from Retailer A
    res = client.post(
        "/sales/payments",
        headers=ADMIN_HEADERS,
        json={"invoiceId": inv_a["id"], "amountRupees": 4000.0, "method": "upi", "referenceNo": "UPI-9988"},
    )
    assert res.status_code == 200
    inv_list = client.get("/sales/invoices", headers=AUDITOR_HEADERS).json()
    inv_a_updated = next(i for i in inv_list if i["id"] == inv_a["id"])
    assert inv_a_updated["outstandingRupees"] == 3875.0

    # Step 8: Add labour Rs 1,200 and gas/power Rs 600, check cost per packet
    res = client.post(
        f"/production/runs/{run_id}/overheads",
        headers=PROD_HEADERS,
        json={"labourCostRupees": 1200.0, "gasPowerCostRupees": 600.0},
    )
    assert res.status_code == 200
    run_costed = res.json()
    assert run_costed["materialCostRupees"] == 4055.0
    assert run_costed["totalCostRupees"] == 5855.0
    assert run_costed["costPerPacketRupees"] == 31.14

    # Step 9: Verify all reports, PDF invoice, exports, and ledger reconciliation
    assert client.get("/reports/dashboard", headers=AUDITOR_HEADERS).status_code == 200
    assert client.get(f"/sales/invoices/{inv_a['id']}/pdf", headers=AUDITOR_HEADERS).headers["content-type"] == "application/pdf"
    for rtype in ("sales", "gst", "purchases", "stock", "production", "ageing"):
        for fmt in ("xlsx", "csv", "pdf"):
            exp = client.get(f"/reports/export/{rtype}?format={fmt}", headers=AUDITOR_HEADERS)
            assert exp.status_code == 200
            assert len(exp.content) > 100

    for item_id in ("mat-flour", "mat-oil", "mat-spice", "mat-pouch", "mat-carton", "prod-murukku-200g"):
        rec = client.get(f"/inventory/reconcile/{item_id}", headers=AUDITOR_HEADERS).json()
        assert rec["isReconciled"] is True

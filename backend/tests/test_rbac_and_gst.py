"""Tests for RBAC role enforcement, Credit Note cancellation, and offline order idempotency."""

import os

os.environ["USE_MOCK_DB"] = "true"
os.environ["AUTH_MODE"] = "mock"

from fastapi.testclient import TestClient

from app.core.db import get_mock_db
from app.main import app

client = TestClient(app)
ADMIN_HEADERS = {"X-Mock-User-Id": "admin-1", "X-Mock-Role": "admin"}
SALES_HEADERS = {"X-Mock-User-Id": "salesman-a", "X-Mock-Role": "salesman"}
AUDITOR_HEADERS = {"X-Mock-User-Id": "auditor-1", "X-Mock-Role": "auditor"}


def test_rbac_enforcement():
    get_mock_db().clear()
    client.post("/masters/seed-benchmark", headers=ADMIN_HEADERS)

    # Auditor is read-only: cannot create orders or purchases
    res = client.post(
        "/sales/orders",
        headers=AUDITOR_HEADERS,
        json={"customerId": "cust-retailer-a", "items": [{"productId": "prod-murukku-200g", "quantity": 10}]},
    )
    assert res.status_code == 403

    # Salesman cannot approve orders
    order = client.post(
        "/sales/orders",
        headers=SALES_HEADERS,
        json={"customerId": "cust-retailer-a", "items": [{"productId": "prod-murukku-200g", "quantity": 10}], "clientOfflineId": "offline-123"},
    ).json()

    # Offline idempotency: submitting same clientOfflineId returns same order
    order_dup = client.post(
        "/sales/orders",
        headers=SALES_HEADERS,
        json={"customerId": "cust-retailer-a", "items": [{"productId": "prod-murukku-200g", "quantity": 10}], "clientOfflineId": "offline-123"},
    ).json()
    assert order_dup["id"] == order["id"]

    res_approve = client.post(f"/sales/orders/{order['id']}/approve", headers=SALES_HEADERS, json={})
    assert res_approve.status_code == 403


def test_credit_note_reverses_dispatched_stock():
    get_mock_db().clear()
    client.post("/masters/seed-benchmark", headers=ADMIN_HEADERS)

    order = client.post(
        "/sales/orders",
        headers=SALES_HEADERS,
        json={"customerId": "cust-retailer-a", "items": [{"productId": "prod-murukku-200g", "quantity": 20}]},
    ).json()
    inv = client.post(f"/sales/orders/{order['id']}/approve", headers=ADMIN_HEADERS, json={}).json()
    client.post(f"/sales/invoices/{inv['id']}/dispatch", headers=ADMIN_HEADERS)

    # Stock went from 50 -> 30
    bal = client.get("/inventory/reconcile/prod-murukku-200g", headers=AUDITOR_HEADERS).json()
    assert bal["balanceQty"] == 30.0

    # Cancel with Credit Note -> stock returns to 50
    cn = client.post(
        f"/sales/invoices/{inv['id']}/cancel",
        headers=ADMIN_HEADERS,
        json={"reason": "Damaged in transit"},
    ).json()
    assert cn["status"] == "cancelled"
    assert cn["creditNoteNumber"].startswith("CN/")

    bal_after = client.get("/inventory/reconcile/prod-murukku-200g", headers=AUDITOR_HEADERS).json()
    assert bal_after["balanceQty"] == 50.0
    assert bal_after["isReconciled"] is True

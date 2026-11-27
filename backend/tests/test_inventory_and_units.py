"""Unit tests for unit conversions, negative stock prevention, and exact paisa arithmetic."""

import os

os.environ["USE_MOCK_DB"] = "true"
os.environ["AUTH_MODE"] = "mock"

from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from app.core.db import get_mock_db
from app.core.money import mul_qty_rate_paise, paise_to_rupees, pct_of_paise, rupees_to_paise
from app.core.units import convert_quantity
from app.main import app

client = TestClient(app)
ADMIN_HEADERS = {"X-Mock-User-Id": "admin-1", "X-Mock-Role": "admin"}


def test_unit_conversions():
    assert convert_quantity(500, "g", "kg") == Decimal("0.5000")
    assert convert_quantity(1.5, "kg", "g") == Decimal("1500.0000")
    assert convert_quantity(250, "mL", "L") == Decimal("0.2500")
    assert convert_quantity(3, "carton", "packet", packets_per_carton=20) == Decimal("60.0000")
    with pytest.raises(ValueError):
        convert_quantity(10, "kg", "L")


def test_exact_paisa_arithmetic():
    assert rupees_to_paise("187.50") == 18750
    assert paise_to_rupees(3114) == Decimal("31.14")
    assert mul_qty_rate_paise("150", 5000) == 750000
    assert pct_of_paise(750000, "2.5") == 18750


def test_negative_stock_prevented():
    get_mock_db().clear()
    client.post("/masters/seed-benchmark", headers=ADMIN_HEADERS)

    res = client.post(
        "/inventory/adjustments",
        headers=ADMIN_HEADERS,
        json={"itemId": "mat-flour", "itemType": "raw", "deltaQty": -999, "unit": "kg", "reason": "Test over-deduction"},
    )
    assert res.status_code == 400
    assert "Insufficient stock" in res.json()["detail"]

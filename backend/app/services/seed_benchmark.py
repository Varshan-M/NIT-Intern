"""Idempotent seeder for Section 5 Mandatory Benchmark Master Data & Opening Stock."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.audit import record_audit_log
from app.core.db import get_db
from app.core.money import rupees_to_paise
from app.core.security import CurrentUser


def seed_benchmark_data(user: CurrentUser) -> dict[str, str]:
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    batch = db.batch()

    # 1. Demo users for all roles
    users = [
        {"id": "salesman-a", "name": "Salesman A (Karthik)", "email": "salesman.a@snacks.local", "role": "salesman"},
        {"id": "salesman-b", "name": "Salesman B (Priya)", "email": "salesman.b@snacks.local", "role": "salesman"},
        {"id": "admin-1", "name": "Factory Admin (Meena)", "email": "admin@snacks.local", "role": "admin"},
        {"id": "production-1", "name": "Production Supervisor (Rajan)", "email": "production@snacks.local", "role": "production"},
        {"id": "auditor-1", "name": "Auditor (Subramanian)", "email": "auditor@snacks.local", "role": "auditor"},
        {"id": "owner-1", "name": "Owner (Murugan)", "email": "owner@snacks.local", "role": "owner"},
    ]
    for u in users:
        batch.set(db.collection("users").document(u["id"]), u)

    # 2. Product: Murukku 200 g
    prod_id = "prod-murukku-200g"
    batch.set(
        db.collection("products").document(prod_id),
        {
            "id": prod_id,
            "sku": "MRK-200G",
            "name": "Murukku 200 g",
            "packSizeGrams": 200,
            "unit": "packet",
            "sellingPriceRupees": 50.0,
            "sellingPricePaise": rupees_to_paise(50.0),
            "gstRatePct": 5.0,
            "hsnCode": "21069099",
            "packetsPerCarton": 20,
            "isActive": True,
        },
    )

    # Check existing ledger items in a single query
    existing_item_ids = {
        d.to_dict().get("itemId")
        for d in db.collection("stockLedger").where("sourceDocId", "==", "SEED-OPENING").stream()
    }

    # 3. Raw & Packaging Materials
    materials = [
        {"id": "mat-flour", "name": "Flour", "category": "raw", "unit": "kg", "rate": 42.0, "opening": 100.0, "reorder": 50.0},
        {"id": "mat-oil", "name": "Cooking oil", "category": "raw", "unit": "L", "rate": 140.0, "opening": 30.0, "reorder": 15.0},
        {"id": "mat-spice", "name": "Salt and spice mix", "category": "raw", "unit": "kg", "rate": 200.0, "opening": 5.0, "reorder": 2.0},
        {"id": "mat-pouch", "name": "200 g pouch", "category": "packaging", "unit": "piece", "rate": 2.50, "opening": 500.0, "reorder": 200.0},
        {"id": "mat-carton", "name": "Carton", "category": "packaging", "unit": "piece", "rate": 15.0, "opening": 30.0, "reorder": 10.0},
    ]

    for m in materials:
        batch.set(
            db.collection("rawMaterials").document(m["id"]),
            {
                "id": m["id"],
                "name": m["name"],
                "category": m["category"],
                "unit": m["unit"],
                "currentWacRupees": m["rate"],
                "currentWacPaise": rupees_to_paise(m["rate"]),
                "reorderLevel": m["reorder"],
                "isActive": True,
            },
        )
        if m["id"] not in existing_item_ids:
            ledger_ref = db.collection("stockLedger").document()
            batch.set(
                ledger_ref,
                {
                    "id": ledger_ref.id,
                    "itemId": m["id"],
                    "itemName": m["name"],
                    "itemType": m["category"],
                    "movementType": "OPENING_STOCK",
                    "quantity": m["opening"],
                    "unit": m["unit"],
                    "balanceAfter": m["opening"],
                    "sourceDocType": "opening",
                    "sourceDocId": "SEED-OPENING",
                    "userId": user.uid,
                    "userName": user.name,
                    "reason": "Section 5 benchmark opening stock",
                    "timestamp": now,
                },
            )
            batch.set(
                db.collection("stockBalances").document(m["id"]),
                {
                    "itemId": m["id"],
                    "itemName": m["name"],
                    "itemType": m["category"],
                    "unit": m["unit"],
                    "quantity": m["opening"],
                    "reorderLevel": m["reorder"],
                    "updatedAt": now,
                },
            )

    if prod_id not in existing_item_ids:
        fg_ledger_ref = db.collection("stockLedger").document()
        batch.set(
            fg_ledger_ref,
            {
                "id": fg_ledger_ref.id,
                "itemId": prod_id,
                "itemName": "Murukku 200 g",
                "itemType": "finished",
                "movementType": "OPENING_STOCK",
                "quantity": 50.0,
                "unit": "packet",
                "balanceAfter": 50.0,
                "sourceDocType": "opening",
                "sourceDocId": "SEED-OPENING",
                "userId": user.uid,
                "userName": user.name,
                "reason": "Section 5 benchmark opening finished goods",
                "timestamp": now,
            },
        )
        batch.set(
            db.collection("stockBalances").document(prod_id),
            {
                "itemId": prod_id,
                "itemName": "Murukku 200 g",
                "itemType": "finished",
                "unit": "packet",
                "quantity": 50.0,
                "reorderLevel": 0.0,
                "updatedAt": now,
            },
        )

    # 4. BOM for Murukku 200 g (1 batch = 200 packets expected)
    batch.set(
        db.collection("boms").document("bom-murukku-200g"),
        {
            "id": "bom-murukku-200g",
            "productId": prod_id,
            "productName": "Murukku 200 g",
            "expectedYieldPackets": 200,
            "items": [
                {"materialId": "mat-flour", "materialName": "Flour", "materialCategory": "raw", "qtyPerBatch": 40.0, "unit": "kg"},
                {"materialId": "mat-oil", "materialName": "Cooking oil", "materialCategory": "raw", "qtyPerBatch": 10.0, "unit": "L"},
                {"materialId": "mat-spice", "materialName": "Salt and spice mix", "materialCategory": "raw", "qtyPerBatch": 1.2, "unit": "kg"},
                {"materialId": "mat-pouch", "materialName": "200 g pouch", "materialCategory": "packaging", "qtyPerBatch": 200.0, "unit": "piece"},
                {"materialId": "mat-carton", "materialName": "Carton", "materialCategory": "packaging", "qtyPerBatch": 10.0, "unit": "piece"},
            ],
        },
    )

    # 5. Customers & Suppliers
    batch.set(
        db.collection("customers").document("cust-retailer-a"),
        {
            "id": "cust-retailer-a",
            "name": "Retailer A",
            "customerType": "retailer",
            "state": "Tamil Nadu",
            "stateCode": "33",
            "gstin": "33AAACR5055K1Z2",
            "phone": "9876543210",
            "address": "14, Big Bazaar Street, Tiruchirappalli, TN",
            "creditLimitRupees": 50000.0,
            "creditLimitPaise": rupees_to_paise(50000.0),
            "isActive": True,
        },
    )
    batch.set(
        db.collection("customers").document("cust-distributor-b"),
        {
            "id": "cust-distributor-b",
            "name": "Distributor B",
            "customerType": "distributor",
            "state": "Karnataka",
            "stateCode": "29",
            "gstin": "29AAACD1234F1Z8",
            "phone": "9845012345",
            "address": "88, Market Road, Bengaluru, KA",
            "creditLimitRupees": 200000.0,
            "creditLimitPaise": rupees_to_paise(200000.0),
            "isActive": True,
        },
    )
    batch.set(
        db.collection("suppliers").document("sup-kaveri"),
        {
            "id": "sup-kaveri",
            "name": "Kaveri Agro Mills",
            "state": "Tamil Nadu",
            "stateCode": "33",
            "gstin": "33AAACK9999F1Z1",
            "phone": "9443011223",
            "isActive": True,
        },
    )

    batch.commit()

    record_audit_log(
        user=user,
        action="BENCHMARK_SEEDED",
        entity_type="system",
        entity_id="SEED-OPENING",
        summary="Seeded Section 5 benchmark master data and opening stock",
    )

    return {"status": "seeded", "productId": prod_id}

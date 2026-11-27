# Evaluation Criteria Mapping

| Evaluation Criterion | Weight | Implementing Modules & Features | Verification / Test / Demo Scenario |
| :--- | :---: | :--- | :--- |
| **1. Benchmark Correctness** | **30%** | `backend/app/services/inventory.py`, `production.py`, `costing.py`, `sales.py`, `seed_benchmark.py` | Automated `pytest tests/test_benchmark.py` verifying all 12 Section-5 expected outputs + end-to-end UI walkthrough |
| **2. Production & Inventory Design** | **20%** | BOM master (`boms`), unit converter (`utils/units.py`), immutable `stockLedger` + reconciled `stockBalances`, ±3% variance engine (`production.py`) | `tests/test_inventory_ledger.py` & `tests/test_production_variance.py`: negative stock block, WAC math, ledger reconciliation |
| **3. Sales-to-Invoice Flow** | **15%** | Mobile order API (`routers/orders.py`), Admin stock-coverage check, GST calculator (`utils/gst.py`), FY invoice numbering, PDF generator (`utils/pdf.py`), Dispatch & Payments | `tests/test_sales_gst.py`: TN CGST+SGST, KA IGST, insufficient stock alert (32 pkts), partial payment outstanding (₹3,875) |
| **4. Data Model & Code Quality** | **15%** | Modular FastAPI routers/services/schemas, Firestore collections, integer-paisa/Decimal money, RBAC middleware (`core/security.py`), `auditLogs` | `tests/test_rbac_audit.py` + clean TypeScript/Python linting & type checks |
| **5. Usability** | **10%** | Flutter Salesman App (fast <60s order flow, offline queue), Next.js Role-based Dashboards (Admin, Production, Auditor, Owner) with GSAP & shadcn/ui | Live demo of Salesman mobile order -> Admin 1-click approve/invoice/dispatch -> Auditor drill-down |
| **6. Reports & Documentation** | **10%** | `routers/reports.py`, `utils/exports.py` (Excel/CSV + PDF for all 6 report types), `README.md`, `docs/` | Export and inspect GSTR-1/3B summary, Sales/Purchase registers, Stock ledger, Production variance, Ageing report |
| **7. Stretch Goals (Bonus)** | **+10%** | Flutter offline order sync, Production planning from pending orders, Low-stock reorder alerts, Batch/expiry tracking | Demo offline order creation & sync; show shortage-driven batch suggestion on Distributor B order |

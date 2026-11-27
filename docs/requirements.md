# System Requirements Specification

## 1. Functional Requirements (By Scope Tier)

### Tier 1: Must-Have (Core Evaluation)
1. **Authentication & RBAC**
   - Login via Firebase Auth with role claims (`salesman`, `admin`, `production`, `accountant`, `auditor`, `owner`).
   - Role-based route guards in Next.js, Flutter, and FastAPI middleware.
2. **Master Data Management**
   - Products (SKU, pack size in g, HSN code, GST %, selling price).
   - Raw & Packaging Materials (name, category, unit, reorder level, WAC rate).
   - Customers (name, type: Retailer/Distributor, state, GSTIN, credit terms).
   - Suppliers (name, state, GSTIN).
   - Bill of Materials (BOM) per product with unit conversion support (`kg`, `g`, `L`, `mL`, `piece`, `packet`, `carton`).
3. **Field Order Taking (Mobile — Flutter)**
   - Customer selection, product catalog with price list, order cart, submit directly to factory.
   - Order status tracking (`submitted`, `approved`, `invoiced`, `dispatched`, `rejected`) and customer-wise sales summary.
4. **Order Verification, GST Billing & Dispatch (Web — Next.js)**
   - Incoming order queue for Admin; edit quantities/prices; live stock coverage check before approval.
   - Generate GST-compliant Tax Invoice: GSTIN, HSN, taxable value, CGST+SGST (intra-state) or IGST (inter-state), FY invoice numbering (`INV/2026-27/XXXX`).
   - PDF invoice download + WhatsApp/Email share link.
   - Dispatch action deducts finished-goods stock via `stockLedger`.
5. **BOM & Production Engine (Highest Weight)**
   - Start production run for a product & batch size.
   - Record actual raw material & packaging issued, actual good packets produced, damaged/wastage output, and cartons used.
   - Automatic atomic ledger updates: raw/packaging stock decreases, finished goods increases.
   - Planned vs actual consumption & yield comparison; auto-flag variances exceeding ±3%.
6. **Inventory & Stock Ledger**
   - Always-current balances for Raw Materials, Packaging Materials, and Finished Goods.
   - Immutable `stockLedger` recording every movement with source document reference and user.
   - Negative stock prevention (strictly enforced).

### Tier 2: Should-Have
7. **Purchases & Supplier Management:** Record raw/packaging purchases, update WAC, credit `stockLedger`.
8. **Payments, Receivables & Ageing:** Record payments against invoices, track customer outstanding balances and ageing buckets (0–30, 31–60, 61–90, 90+ days).
9. **Production Costing:** Material + packaging cost (WAC) + overhead (labour, gas/power) → cost per good packet & gross margin.
10. **Auditor Dashboard & Reports:** Read-only drill-down dashboard + Excel/CSV & PDF exports for Sales Register, GSTR-1/3B Summary, Purchase Register, Stock Summary & Ledger, Production Variance Report, Payments & Ageing.
11. **Variance Alerts:** Real-time alerts when production yield or material consumption variance exceeds tolerance.

### Tier 3: Stretch Goals (Bonus)
12. **Offline Order Capture & Sync (Flutter):** Queue orders locally when offline and auto-sync when connectivity returns.
13. **Low-Stock & Reorder Alerts:** Highlight raw/packaging items below reorder threshold.
14. **Production Planning from Pending Orders:** Suggest batch count needed to fulfill pending order shortages (e.g., Distributor B 32-packet shortage).
15. **Batch & Expiry Tracking:** Track production batch numbers and shelf-life expiry dates.

---

## 2. Non-Functional Requirements
- **Precision:** Zero floating-point arithmetic for money; integer paise (`int`) or `Decimal` in Python.
- **Auditability:** All edits/cancellations logged in `auditLogs`; posted invoices cancelled via Credit Note only.
- **Deployability:** Single-command local startup via `docker compose up --build` (Next.js + FastAPI), plus Cloud Run-ready Dockerfiles.
- **Usability:** Salesman can place an order in under 60 seconds; clean, high-contrast industrial SaaS UI with restrained GSAP transitions.

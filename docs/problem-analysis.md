# Problem Analysis: Order-to-Audit Manufacturing ERP

## 1. Executive Summary
The client is a small-scale manufacturer of packaged South Indian snacks (Murukku, Mixture, Chips, Sweets) operating with:
- **5–15 field salesmen** visiting retailers and distributors
- **1 factory** with an admin/billing desk and a production floor
- **External accountant and auditor**
- **Business owner**

Currently, operations are fragmented across phone/WhatsApp orders, separate invoicing tools, manual notebooks/spreadsheets for stock, paper-based production logs, and manual month-end reconciliation. This causes order re-entry errors, stock discrepancies, invisible raw-material wastage, unknown unit cost per packet, and stressful month-end audits.

---

## 2. Core Problem & Two-Loop Architecture
Every transaction must be entered **once at its source** and flow automatically into **inventory, production, costing, and accounting** by linking two operational loops:

1. **Sales Loop:**
   `Salesman Order (Mobile) → Admin Verification & Stock Check → GST Tax Invoice → Dispatch (Finished Goods −) → Payment Collection → Receivables & Ageing`
2. **Production Loop:**
   `Raw Material Purchase (Raw Stock +) → Issue per BOM → Production Run (Raw Stock −, Finished Goods +) → Variance Analysis (Planned vs Actual) → Cost per Packet`

Both loops converge at **Finished Goods Inventory** and feed the **Monthly Auditor Reports**.

---

## 3. Users & Roles
| Role | Primary Device | Core Responsibilities | Access Scope |
| :--- | :--- | :--- | :--- |
| **Salesman** | Mobile (Flutter, weak network) | Select customer, create orders, offline draft/sync, view own order status & customer sales | Own orders, assigned/all customers, product catalog |
| **Factory Admin** | Desktop (Next.js) | Review/edit/approve/reject orders, check stock coverage, generate GST invoices, record dispatch & payments, manage masters | Full operational access |
| **Production Supervisor** | Desktop/Tablet (Next.js) | Record raw-material receipts/issues, log production runs, enter actual output, wastage, and overheads | Production, BOM, raw/packaging stock |
| **Accountant / Auditor** | Desktop (Next.js, Read-only) | Inspect stock ledger, audit logs, variance alerts; pull and export monthly GST, sales, purchase, stock, and ageing reports | Read-only across all ledgers & reports |
| **Owner** | Any (Next.js) | Executive overview: today's orders, stock levels, variance alerts, cost per packet, outstanding dues | Read-only executive dashboard |

---

## 4. Key Business Rules & Calculations
1. **Integer-Paisa & Exact Decimal Arithmetic:** All monetary values are stored/computed in integer paise (`int`) or `Decimal` (never binary `float`) to prevent rounding drift. Quantities use `Decimal` with unit conversion (`kg ↔ g`, `L ↔ mL`, `carton ↔ packets`).
2. **Immutable Stock Ledger:** Stock balances are never directly overwritten. Every stock change writes an immutable `stockLedger` entry with `itemId`, `itemType`, `movementType`, `quantity`, `unit`, `timestamp`, `sourceDocType`, `sourceDocId`, `userId`, and `reason`. Negative stock is blocked by default.
3. **BOM & Variance Tolerance:** Each production run compares planned consumption (from BOM × batch factor) vs actual consumption, and planned yield vs actual good output. Any variance exceeding **±3%** is automatically flagged.
4. **Costing Method (Weighted Average Cost + Direct Overhead Allocation):**
   - **Raw & Packaging Valuation:** Weighted Average Cost (WAC) updated on every purchase receipt:
     $$\text{WAC}_{\text{new}} = \frac{(\text{Existing Qty} \times \text{Existing WAC}) + (\text{Receipt Qty} \times \text{Receipt Rate})}{\text{Existing Qty} + \text{Receipt Qty}}$$
   - **Overhead Allocation:** Direct run overheads (labour, gas/power) are summed with material & packaging costs and divided by **actual good packets produced** in that run to yield exact cost per packet and gross margin.
5. **GST Logic (Place of Supply):**
   - Factory state: **Tamil Nadu (33)**.
   - Intra-state customer (Tamil Nadu): Split GST equally into **CGST (2.5%) + SGST (2.5%)**.
   - Inter-state customer (e.g., Karnataka): Apply **IGST (5%)**.
   - Financial-year sequential invoice numbering (e.g., `INV/2026-27/0001`).
   - Posted invoices cannot be deleted; cancellations require a **Credit Note** reversal.

---

## 5. Benchmark Scenario Verification (Section 5 of PDF)
- **Master Data:** Murukku 200 g (1 batch = 200 packets, SP ₹50 + 5% GST). BOM: Flour 40 kg, Oil 10 L, Spice mix 1.2 kg, Pouches 200 pcs, Cartons 10 pcs (20 pkts/carton).
- **Opening Stock:** Flour 100 kg (@ ₹42), Oil 30 L (@ ₹140), Spice mix 5 kg (@ ₹200), Pouches 500 (@ ₹2.50), Cartons 30 (@ ₹15), Finished Murukku 200 g: 50 packets.
- **Expected Benchmark Outputs:**
  - Purchase 60 kg flour @ ₹45/kg → Flour WAC = ₹43.125/kg.
  - Production run (40 kg flour, 10.5 L oil, 1.2 kg spice, 188 good pkts, 6 damaged pouches, 9 cartons):
    - Flour closing: **120 kg** (`100 + 60 - 40`)
    - Oil closing: **19.5 L** (`30 - 10.5`), variance **+5%** (Flagged)
    - Pouches closing: **306** (`500 - 188 - 6`)
    - Cartons closing: **21** (`30 - 9`)
    - Finished goods after run: **238 packets** (`50 + 188`)
    - Yield variance: **−6%** (`(188 - 200) / 200`, Flagged)
  - Retailer A (TN) order: 150 packets → Approved, Invoice = **₹7,500** taxable + **₹187.50** CGST + **₹187.50** SGST = **₹7,875**, Dispatched → Finished goods closing: **88 packets**.
  - Payment ₹4,000 from Retailer A → Outstanding: **₹3,875**.
  - Distributor B (KA) order: 120 packets → Shortage of **32 packets** flagged (`120 - 88`); IGST (5%) applies if invoiced.
  - Run Costing (with ₹1,200 labour + ₹600 gas/power): Materials ₹4,055.00 + Overheads ₹1,800.00 = **₹5,855.00** → **₹31.14 / packet** (margin ₹18.86/packet, 37.71%).

---

## 6. Documented Assumptions
1. **Costing Valuation:** Weighted Average Cost (WAC) is used for raw/packaging materials because snacks manufacturing mixes bulk flour/oil batches in storage bins; WAC is standard for continuous/process food manufacturing and is transparently shown on every run.
2. **Pouch Consumption on Damaged Output:** Damaged pouches (6) are physically consumed from pouch inventory (`188 + 6 = 194`), while finished goods only increase by good packets (`188`).
3. **Carton Usage:** Cartons are deducted based on actual cartons used (`9`), independent of the 10-carton BOM estimate.
4. **Firebase Auth + Backend Verification:** Firebase Authentication handles identity; FastAPI verifies Firebase ID tokens and enforces RBAC on every API endpoint.

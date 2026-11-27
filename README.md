<div align="center">

<img src="frontend/public/arusuvai-logo.png" alt="Arusuvai Logo" width="88" />

# Arusuvai — Order-to-Audit Manufacturing ERP

**End-to-End ERP Prototype for a South Indian Snacks Manufacturer**  
*Built for the Centre for Digital Infrastructure, NIT Tiruchirappalli Internship Problem Statement*

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20Python-009688?style=flat-square)](backend/app/main.py)
[![Next.js](https://img.shields.io/badge/Web-Next.js%2015%20%2B%20TypeScript-000000?style=flat-square)](frontend/package.json)
[![Flutter](https://img.shields.io/badge/Mobile-Flutter%20%2B%20Dart-02569B?style=flat-square)](mobile/lib/main.dart)
[![Firebase](https://img.shields.io/badge/Database-Cloud%20Firestore%20%2B%20Auth-FFCA28?style=flat-square)](firestore.rules)
[![Tests](https://img.shields.io/badge/Benchmark%20Tests-6%2F6%20Passing-16A34A?style=flat-square)](backend/tests/test_benchmark.py)

</div>

---

## 1. The Problem & Two-Loop Solution

Small-scale South Indian snack manufacturers (producing **Murukku, Mixture, Banana Chips, and Sweets**) typically rely on disconnected WhatsApp messages for orders, separate billing tools, paper production logs, and manual spreadsheets. This causes re-entry errors, stock discrepancies, unnoticed raw-material wastage, unknown cost per packet, and stressful month-end audits.

**Arusuvai** solves this by capturing every transaction **once at its source** and linking two operational loops at **Finished Goods Inventory**:

```mermaid
flowchart LR
  subgraph SalesLoop ["Sales Loop (Order-to-Cash)"]
    M["Flutter Mobile App<br/>(Field Salesman / Customer)"] -->|Submit Order / Offline Sync| O["Orders Queue<br/>(Stock Coverage Check)"]
    O -->|Admin Approve| I["GST Tax Invoice<br/>(CGST+SGST / IGST + PDF)"]
    I -->|Dispatch| FG["Finished Goods Stock<br/>(stockLedger -)"]
    I -->|Record Payment| R["Receivables & Ageing"]
  end

  subgraph ProdLoop ["Production Loop (Procure-to-Produce)"]
    P["Raw / Packaging Purchase<br/>(Updates WAC)"] -->|stockLedger +| RM["Raw & Packaging Stock"]
    RM -->|Issued per BOM| PR["Production Run<br/>(Planned vs Actual + ±3% Alerts)"]
    PR -->|Good Output| FG
    PR -->|Material + Overheads| C["Cost per Packet & Margin"]
  end

  FG --> AUD["Monthly Auditor Reports<br/>(GSTR-1/3B, Ledgers, Excel/CSV/PDF)"]
  R --> AUD
  C --> AUD
```

---

## 2. Technology Stack & Justification

- **Backend (`Python` + `FastAPI` + `Pydantic`):** Enforces all business logic, RBAC, exact integer-paisa / `Decimal` arithmetic, PDF/Excel exports, and immutable Firestore ledger writes in one trusted server layer.
- **Web Frontend (`Next.js 15 App Router` + `TypeScript` + `Tailwind CSS` + `GSAP` + `Recharts`):** Delivers role-specific desktop views for Factory Admin, Production Supervisor, Auditor, Accountant, and Owner with live charts and GSAP transitions.
- **Mobile App (`Flutter` + `Dart`):** Provides a fast field order-taking interface for salesmen and B2B customers with Firebase Authentication, searchable pickers, live stock visibility, and local offline order queueing/sync.
- **Database & Auth (`Firebase Authentication` + `Cloud Firestore`):** Managed identity and real-time NoSQL storage protected by strict [firestore.rules](firestore.rules) where all transactional writes must pass through FastAPI.

---

## 3. Feature Coverage (Against Section 6 Scope Tiers)

### Must-Have (Core)
- [x] Role-based login & RBAC (`admin`, `production`, `salesman`, `auditor`, `accountant`, `owner`)
- [x] Product, Customer, Raw/Packaging Material, Supplier, and auto-generated/editable BOM masters (`/masters`)
- [x] Mobile order entry with live stock visibility and Admin approval (`/sales` & Flutter app)
- [x] GST-compliant Tax Invoice PDF (GSTIN, HSN, Taxable, CGST+SGST intra-state / IGST inter-state, FY numbering `INV/2026-27/XXXX`)
- [x] BOM-driven Production Run automatically deducting raw/packaging stock and crediting finished goods (`/production`)
- [x] Planned vs. Actual consumption & yield variance comparison with ±3% flagging
- [x] Immutable Stock Ledger (`stockLedger`), reconciled Stock Balances (`stockBalances`), and negative-stock prevention (`/inventory`)
- [x] Excel (`.xlsx`), CSV, and PDF exports for all 6 Section 4.6 monthly reports (`/reports`)

### Should-Have
- [x] Purchases & Supplier records with automatic Weighted Average Cost (WAC) updates
- [x] Payments received against invoices, customer outstanding balances, and 0–30 / 31–60 / 61–90 / 90+ day ageing
- [x] Cost per packet & gross margin calculation with Labour and Gas/Power overheads
- [x] GSTR-1 / GSTR-3B outward supplies summary
- [x] Real-time variance & stock shortage alerts on Overview (`/`) and Auditor views (`/reports`)
- [x] Credit Note invoice cancellation (`CN/2026-27/XXXX`) that reverses dispatched stock without deleting posted records

### Stretch Goals Implemented
- [x] **Offline Order Capture & Sync** (`mobile/lib/main.dart` + idempotent `clientOfflineId`)
- [x] **Low-Stock & Reorder Alerts** for raw and packaging materials
- [x] **Smart Production Planning from Pending Orders** (`GET /production/plan-suggestions` recommends exact batches to fulfill shortages)
- [x] **Batch Number & Expiry Date Tracking** on purchases and production runs

---

## 4. Section 5 Mandatory Benchmark Results

Verified end-to-end by [`backend/tests/test_benchmark.py`](backend/tests/test_benchmark.py):

| Benchmark Check | Expected (PDF Section 5) | System Output (Verified) |
| :--- | :--- | :--- |
| **Flour closing balance** | `120 kg` (`100 + 60 − 40`) | `120.0 kg` (WAC: `₹43.125/kg`) |
| **Cooking oil closing balance** | `19.5 L` (`30 − 10.5`) | `19.5 L` |
| **200 g pouches closing balance** | `306` (`500 − (188 + 6)`) | `306.0` |
| **Cartons closing balance** | `21` (`30 − 9`) | `21.0` |
| **Finished goods after production** | `238 packets` (`50 + 188`) | `238.0 packets` |
| **Finished goods after Retailer A dispatch** | `88 packets` (`238 − 150`) | `88.0 packets` |
| **Yield variance** | `-6%`, flagged | `-6.0%`, `isYieldFlagged = True` |
| **Oil consumption variance** | `+5%`, flagged | `+5.0%`, `isFlagged = True` |
| **Retailer A GST invoice** | `₹7,500 + ₹187.50 CGST + ₹187.50 SGST = ₹7,875` | Exact match (`INV/2026-27/0001`) |
| **Retailer A outstanding** | `₹3,875` (`7,875 − 4,000`) | `₹3,875.00` |
| **Distributor B order** | Shortage of `32 packets` flagged; IGST applies | `shortageQty = 32`, `INTER_STATE` IGST `₹300`, approval blocked |
| **Cost per packet (WAC + Overhead)** | Stated valuation & overhead rule | **`₹31.14 / packet`** (`₹5,855.00 / 188`), Margin `₹18.86` (`37.71%`) |

### Costing & Valuation Method
- **Material Valuation:** **Weighted Average Cost (WAC)** updated on every purchase receipt (`(100×42 + 60×45) / 160 = ₹43.125/kg`), chosen because bulk snack ingredients (flour, oil) mix in storage containers.
- **Overhead Allocation:** Direct run overheads (Labour `₹1,200` + Gas/Power `₹600`) are added to actual material & packaging cost (`₹4,055.00`) and divided by actual good packets produced (`188`), yielding `₹31.14 / packet`.
- **Precision:** All monetary math uses integer paise (`int`) and `Decimal` (`ROUND_HALF_UP`)—never binary floats.

---

## 5. Setup & Run Instructions

### Option A: Docker Compose (Single Command)
```bash
docker compose up --build
```
- **Website:** `http://localhost:3000`
- **FastAPI Backend:** `http://localhost:8000`
- **Swagger API Docs:** `http://localhost:8000/docs`

To stop and rebuild:
```bash
docker compose down && docker compose up --build
```

### Option B: Local Development (Windows PowerShell)

1. **Backend (`http://localhost:8000`):**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r requirements.txt
   $env:AUTH_MODE="mock"
   $env:USE_MOCK_DB="false"
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   *(Place your Firebase service account JSON at `backend/firebase-service-account.json`, or set `$env:USE_MOCK_DB="true"` for in-memory testing.)*

2. **Website (`http://localhost:3000`):**
   ```powershell
   cd frontend
   npm install
   npm run build
   npm start
   ```

3. **Flutter Mobile App:**
   ```powershell
   cd mobile
   flutter pub get
   # For physical Android phone via USB:
   & "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" reverse tcp:8000 tcp:8000
   flutter run
   ```

4. **Run Automated Tests & Benchmark Verification:**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m pytest -v
   ```

---

## 6. Test Logins (For Evaluation)

On the **Arusuvai** web login page (`http://localhost:3000`), enter any name/email and choose the role from **Select Role**:

| Role | Access Scope |
| :--- | :--- |
| **Factory Admin** | Full operational access: Masters, Seed Benchmark, Order Approval, GST Billing, Dispatch, Payments |
| **Production Supervisor** | Purchases, Stock Adjustments, BOM Production Runs, Overheads & Costing |
| **Field Salesman** | Place Orders, View Own Order Status (also available in Flutter Mobile App) |
| **Auditor (Read-Only)** | Read-only access to Stock Ledger, Audit Trail, GST Reports, and Excel/CSV/PDF Exports |
| **Accountant** | Invoices, Payments, Receivables Ageing, Financial & GST Reports |
| **Owner** | Executive Overview KPIs, Variance/Shortage Alerts, Smart Production Planning |

---

## 7. Documented Assumptions & Known Gaps

- **Assumptions:**
  1. Damaged pouches (`6` in benchmark) are physically consumed from pouch inventory (`188 + 6 = 194`), while only good packets (`188`) enter finished-goods stock.
  2. Cartons are deducted based on actual cartons used (`9`) rather than the theoretical BOM estimate (`10`).
  3. All Firestore writes are routed through FastAPI Admin SDK (`firestore.rules` blocks direct client writes) to guarantee ledger atomicity.
- **Known Gaps:**
  - Tally XML export and live government e-Way Bill API integration are left as future extensions (standard Excel/CSV/PDF GSTR-1/3B exports are included).
  - Multi-warehouse stock transfers are out of scope for this single-factory prototype.

---

## 8. Additional Documentation
- [Problem Analysis](docs/problem-analysis.md)
- [Requirements Specification](docs/requirements.md)
- [Evaluation Criteria Mapping](docs/evaluation-mapping.md)
- [System Architecture & Design Note](docs/architecture.md)
- [Implementation Roadmap](docs/implementation-roadmap.md)

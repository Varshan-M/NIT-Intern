# Implementation Roadmap

## Phase 1: Analysis & Planning (Complete)
- Analyze PDF problem statement, extract all requirements, benchmark numbers, and evaluation weights.
- Produce `docs/problem-analysis.md`, `docs/requirements.md`, `docs/evaluation-mapping.md`, `docs/implementation-roadmap.md`.

## Phase 2: Foundation & Repository Setup
- Initialize monorepo structure: `backend/`, `frontend/`, `mobile/`, `docs/`, `docker-compose.yml`.
- Configure FastAPI with Firebase Admin SDK (`firebase-admin`), Pydantic v2, Decimal/paisa utilities, and RBAC auth dependency.
- Configure Next.js (App Router, TypeScript, Tailwind CSS, shadcn/ui, Lucide, GSAP, Recharts, Firebase Client SDK).
- Configure Firestore security rules (`firestore.rules`) and `.env.example`.

## Phase 3: Master Data & Inventory Engine
- Implement CRUD & seed data for Products, Raw/Packaging Materials, Customers, Suppliers, and BOMs.
- Implement unit conversion (`kg/g`, `L/mL`, `piece/packet/carton`).
- Implement immutable `stockLedger`, reconciled `stockBalances`, Purchase receipts with WAC updates, and negative-stock guard.

## Phase 4: Production & Costing Engine
- Implement Production Run lifecycle: issue raw/packaging materials, record actual output/damage/cartons, auto-update ledgers.
- Implement planned-vs-actual consumption & yield variance calculation with ±3% tolerance flagging.
- Implement overhead entry (labour, gas/power) and cost-per-packet + margin calculation.

## Phase 5: Sales, GST Billing, Dispatch & Payments
- Implement Sales Order creation, Admin approval/edit/rejection, live stock coverage & shortage flagging.
- Implement GST Tax Invoice generation (CGST+SGST vs IGST, FY numbering, Credit Note cancellation) and PDF export.
- Implement Dispatch (finished goods deduction), Payment recording, and Customer outstanding/ageing.

## Phase 6: Auditor Dashboard & Reports
- Implement Auditor & Owner dashboards with Recharts visualizations and transaction drill-downs.
- Implement all 6 Section-4.6 reports with date-range filters and PDF + Excel/CSV exports.

## Phase 7: Flutter Salesman Mobile App
- Build Flutter app (`mobile/`) with Login, Dashboard, Customer List/Details, Product Catalog, Cart/Order Submission, Order Status & History, Offline Draft Queue & Sync.

## Phase 8: UI Polish, GSAP & Docker
- Refine industrial SaaS UI, add restrained GSAP animations (respecting `prefers-reduced-motion`).
- Finalize `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, and `.dockerignore`.

## Phase 9: Testing, Benchmark Validation & Documentation
- Write comprehensive `pytest` suite covering inventory, production, GST, RBAC, and all Section 5 benchmark assertions.
- Write `README.md`, `docs/architecture.md`, `docs/database-design.md`, and `docs/demo-walkthrough.md`.

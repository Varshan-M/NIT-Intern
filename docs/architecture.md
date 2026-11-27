# System Architecture & Design Note

## 1. Two-Loop Architecture
```
[Flutter Mobile App] ──(Offline Queue / REST)──> [FastAPI Trusted Business Layer] <──(REST)── [Next.js Web Dashboard]
                                                               │
                                            ┌──────────────────┼──────────────────┐
                                            ▼                  ▼                  ▼
                                    [Firebase Auth]    [Cloud Firestore]   [PDF / Excel Engine]
                                    (ID Token + RBAC)  (Immutable Ledger)  (ReportLab / OpenPyXL)
```

- **Sales Loop:** Salesman order → Stock coverage check → Admin approval → GST Tax Invoice (CGST+SGST or IGST) → Dispatch (`stockLedger` deduction) → Payment & Receivables Ageing.
- **Production Loop:** Raw material purchase (WAC update + `stockLedger` credit) → BOM-driven Production Run (`stockLedger` raw/packaging deduction + finished goods credit) → ±3% Variance Flagging → Unit Costing & Margin.

## 2. Stock Ledger & Costing Method
- **Immutable Ledger (`stockLedger`):** Every stock change records `itemId`, `itemType`, `movementType`, `quantity`, `unit`, `balanceAfter`, `sourceDocType`, `sourceDocId`, `userId`, and `reason`. Negative stock is blocked.
- **Valuation (Weighted Average Cost — WAC):** On every purchase receipt, WAC is recalculated using exact `Decimal` arithmetic:
  `WAC_new = ((Existing_Qty * Existing_WAC) + (Receipt_Qty * Receipt_Rate)) / (Existing_Qty + Receipt_Qty)`.
- **Overhead Allocation:** Run overheads (labour + gas/power) are added to actual material & packaging cost and divided by good packets produced.
- **Money Arithmetic:** All monetary values use integer paise (`int`) and `Decimal` (`ROUND_HALF_UP`) to eliminate floating-point drift.

## 3. Firestore Collections
- `users`, `products`, `rawMaterials`, `boms`, `customers`, `suppliers` (Masters)
- `stockLedger` (immutable movement log), `stockBalances` (reconciled fast-read balances)
- `purchases`, `productionRuns`, `orders`, `invoices`, `dispatches`, `payments`, `auditLogs`

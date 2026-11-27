"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, RefreshCw } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function InventoryPage() {
  const { user } = useAuth();
  const [balances, setBalances] = useState<any[]>([]);
  const [ledger, setLedger] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [materials, setMaterials] = useState<any[]>([]);
  const [supplierId, setSupplierId] = useState("");
  const [materialId, setMaterialId] = useState("");
  const [qty, setQty] = useState("");
  const [rate, setRate] = useState("");
  const [reconcileMsg, setReconcileMsg] = useState("");
  const [err, setErr] = useState("");

  const loadData = async () => {
    try {
      const [b, l, s, m] = await Promise.all([
        apiFetch("/inventory/balances", { user }),
        apiFetch("/inventory/ledger", { user }),
        apiFetch("/masters/suppliers", { user }),
        apiFetch("/masters/materials", { user }),
      ]);
      setBalances(b);
      setLedger(l);
      setSuppliers(s);
      setMaterials(m);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  const handlePurchase = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setReconcileMsg("");
    const mat = materials.find((m) => m.id === materialId);
    try {
      await apiFetch("/inventory/purchases", {
        method: "POST",
        user,
        body: JSON.stringify({
          supplierId,
          materialId,
          quantity: Number(qty),
          unit: mat?.unit || "kg",
          rateRupees: Number(rate),
          invoiceRef: `PUR-${Date.now().toString().slice(-4)}`,
        }),
      });
      setReconcileMsg("Purchase recorded, WAC updated, and stock ledger credited.");
      await loadData();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleReconcile = async (itemId: string, itemName: string) => {
    try {
      const res = await apiFetch(`/inventory/reconcile/${itemId}`, { user });
      setReconcileMsg(
        `${itemName}: Ledger sum (${res.ledgerSum}) === Balance (${res.balanceQty}) [${res.movementCount} movements] — ${res.isReconciled ? "RECONCILED" : "MISMATCH"}`
      );
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Inventory, Purchases & Stock Ledger</h1>
        <p className="text-sm text-slate-500">Every stock movement is immutable and traceable to its source document.</p>
      </div>

      {reconcileMsg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {reconcileMsg}
        </div>
      )}
      {err && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">{err}</div>}

      {/* Record Purchase */}
      {(user?.role === "admin" || user?.role === "production") && (
        <form onSubmit={handlePurchase} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
            <Plus className="w-4 h-4 text-amber-600" />
            Record Raw / Packaging Purchase (Updates WAC)
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Supplier</label>
              <select value={supplierId} onChange={(e) => setSupplierId(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" required>
                <option value="">-- Select Supplier --</option>
                {suppliers.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Material</label>
              <select value={materialId} onChange={(e) => setMaterialId(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" required>
                <option value="">-- Select Material --</option>
                {materials.map((m) => (
                  <option key={m.id} value={m.id}>{m.name} ({m.unit})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Quantity</label>
              <input type="number" step="0.01" value={qty} onChange={(e) => setQty(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Rate (₹)</label>
              <input type="number" step="0.01" value={rate} onChange={(e) => setRate(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <button type="submit" className="rounded-lg bg-amber-600 px-4 py-2 text-sm font-medium text-white hover:bg-amber-700">
              Record Purchase
            </button>
          </div>
        </form>
      )}

      {/* Stock Balances */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">Current Stock Balances</h2>
          <button onClick={loadData} className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800">
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-4 py-3">Item</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3 text-right">Balance</th>
                <th className="px-4 py-3 text-right">WAC / Price (₹)</th>
                <th className="px-4 py-3 text-right">Total Value (₹)</th>
                <th className="px-4 py-3 text-right">Audit Check</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {balances.map((b) => (
                <tr key={b.itemId}>
                  <td className="px-4 py-3 font-medium">
                    {b.itemName}
                    {b.lowStock && <span className="ml-2 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[11px]">Low Stock</span>}
                  </td>
                  <td className="px-4 py-3 uppercase text-xs text-slate-500">{b.itemType}</td>
                  <td className="px-4 py-3 text-right font-semibold">{b.quantity} {b.unit}</td>
                  <td className="px-4 py-3 text-right">₹{Number(b.wacRupees).toFixed(2)}</td>
                  <td className="px-4 py-3 text-right">₹{Number(b.totalValueRupees).toLocaleString("en-IN")}</td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => handleReconcile(b.itemId, b.itemName)}
                      className="px-2.5 py-1 rounded border border-slate-200 text-xs hover:bg-slate-50"
                    >
                      Reconcile
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Immutable Stock Ledger */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">Immutable Stock Movement Ledger</h2>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase sticky top-0">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Item</th>
                <th className="px-4 py-2.5">Movement</th>
                <th className="px-4 py-2.5 text-right">Qty</th>
                <th className="px-4 py-2.5 text-right">Balance After</th>
                <th className="px-4 py-2.5">Source / Reason</th>
                <th className="px-4 py-2.5">User</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ledger.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2.5 text-slate-500">{l.timestamp.slice(0, 19).replace("T", " ")}</td>
                  <td className="px-4 py-2.5 font-medium">{l.itemName}</td>
                  <td className="px-4 py-2.5">{l.movementType}</td>
                  <td className={`px-4 py-2.5 text-right font-semibold ${l.quantity >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                    {l.quantity >= 0 ? `+${l.quantity}` : l.quantity} {l.unit}
                  </td>
                  <td className="px-4 py-2.5 text-right font-medium">{l.balanceAfter} {l.unit}</td>
                  <td className="px-4 py-2.5 text-slate-600">{l.reason}</td>
                  <td className="px-4 py-2.5 text-slate-500">{l.userName}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

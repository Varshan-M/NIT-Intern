"use client";

import React, { useEffect, useState } from "react";
import { AlertTriangle, Factory, IndianRupee, Play } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function ProductionPage() {
  const { user } = useAuth();
  const [runs, setRuns] = useState<any[]>([]);
  const [boms, setBoms] = useState<any[]>([]);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [actualQtys, setActualQtys] = useState<Record<string, string>>({});
  const [goodPackets, setGoodPackets] = useState("");
  const [damagedPouches, setDamagedPouches] = useState("0");
  const [cartonsUsed, setCartonsUsed] = useState("0");
  const [labourCost, setLabourCost] = useState("0");
  const [gasCost, setGasCost] = useState("0");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadData = async () => {
    try {
      const [r, b] = await Promise.all([
        apiFetch("/production/runs", { user }),
        apiFetch("/masters/boms", { user }),
      ]);
      setRuns(r);
      setBoms(b);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  const activeBom = boms.find((b) => b.productId === selectedProductId);

  const handleStartRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    if (!activeBom) return;

    try {
      const rawConsumptions = activeBom.items
        .filter((i: any) => i.materialCategory === "raw")
        .map((i: any) => ({
          materialId: i.materialId,
          actualQty: Number(actualQtys[i.materialId] ?? i.qtyPerBatch),
          unit: i.unit,
        }));

      const res = await apiFetch("/production/runs", {
        method: "POST",
        user,
        body: JSON.stringify({
          productId: selectedProductId,
          batchMultiplier: 1.0,
          rawConsumptions,
          goodPackets: Number(goodPackets),
          damagedPouches: Number(damagedPouches),
          cartonsUsed: Number(cartonsUsed),
          labourCostRupees: Number(labourCost),
          gasPowerCostRupees: Number(gasCost),
        }),
      });
      setMsg(`Recorded ${res.batchNumber}: ${res.goodPackets} good pkts | Cost/pkt: ₹${res.costPerPacketRupees.toFixed(2)}`);
      await loadData();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">BOM Production & Costing Engine</h1>
        <p className="text-sm text-slate-500">Planned vs Actual raw material consumption, ±3% variance flagging, wastage & unit costing</p>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">{err}</div>}

      {/* Log Production Run */}
      {(user?.role === "admin" || user?.role === "production") && boms.length > 0 && (
        <form onSubmit={handleStartRun} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
              <Factory className="w-4 h-4 text-amber-600" />
              Log Production Run
            </h2>
            <select
              value={selectedProductId}
              onChange={(e) => {
                const pid = e.target.value;
                setSelectedProductId(pid);
                const found = boms.find((b) => b.productId === pid);
                if (found) {
                  const init: Record<string, string> = {};
                  found.items.forEach((item: any) => {
                    if (item.materialCategory === "raw") init[item.materialId] = String(item.qtyPerBatch);
                  });
                  setActualQtys(init);
                }
              }}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            >
              <option value="">-- Select Product BOM --</option>
              {boms.map((b) => (
                <option key={b.id} value={b.productId}>
                  {b.productName} (Expected: {b.expectedYieldPackets} pkts)
                </option>
              ))}
            </select>
          </div>

          {activeBom && (
            <>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {activeBom.items
              .filter((i: any) => i.materialCategory === "raw")
              .map((item: any) => (
                <div key={item.materialId} className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <label className="block text-xs font-semibold text-slate-700">
                    {item.materialName} (Planned: {item.qtyPerBatch} {item.unit})
                  </label>
                  <input
                    type="number"
                    step="0.01"
                    value={actualQtys[item.materialId] ?? item.qtyPerBatch}
                    onChange={(e) => setActualQtys({ ...actualQtys, [item.materialId]: e.target.value })}
                    className="mt-1.5 w-full rounded-md border border-slate-200 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
              ))}
          </div>

          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Good Packets</label>
              <input type="number" value={goodPackets} onChange={(e) => setGoodPackets(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Damaged Pouches</label>
              <input type="number" value={damagedPouches} onChange={(e) => setDamagedPouches(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Cartons Used</label>
              <input type="number" value={cartonsUsed} onChange={(e) => setCartonsUsed(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Labour Cost (₹)</label>
              <input type="number" value={labourCost} onChange={(e) => setLabourCost(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Gas/Power Cost (₹)</label>
              <input type="number" value={gasCost} onChange={(e) => setGasCost(e.target.value)} className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>

          <button type="submit" className="inline-flex items-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-medium text-white hover:bg-amber-700">
            <Play className="w-4 h-4" />
            Save Production Run & Update Stock
          </button>
            </>
          )}
        </form>
      )}

      {/* Production Runs History */}
      <div className="space-y-4">
        {runs.map((r) => (
          <div key={r.id} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-semibold text-slate-900">{r.batchNumber} — {r.productName}</h3>
                <p className="text-xs text-slate-500">
                  Expected: <strong>{r.expectedPackets}</strong> pkts | Good Output: <strong>{r.goodPackets}</strong> pkts | Damaged: <strong>{r.damagedPouches}</strong> | Cartons: <strong>{r.cartonsUsed}</strong>
                </p>
              </div>
              <div className="flex items-center gap-2">
                <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${r.isYieldFlagged ? "bg-rose-100 text-rose-700" : "bg-emerald-100 text-emerald-700"}`}>
                  Yield Var: {r.yieldVariancePct > 0 ? `+${r.yieldVariancePct}%` : `${r.yieldVariancePct}%`}
                </span>
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-900 text-white">
                  <IndianRupee className="w-3 h-3" /> {r.costPerPacketRupees.toFixed(2)} / pkt
                </span>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left border border-slate-100 rounded-lg">
                <thead className="bg-slate-50 text-slate-600">
                  <tr>
                    <th className="px-3 py-2">Material</th>
                    <th className="px-3 py-2 text-right">Planned</th>
                    <th className="px-3 py-2 text-right">Actual</th>
                    <th className="px-3 py-2 text-right">Variance %</th>
                    <th className="px-3 py-2 text-right">Cost (₹)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {r.materials.map((m: any) => (
                    <tr key={m.materialId}>
                      <td className="px-3 py-2 font-medium">{m.materialName} ({m.unit})</td>
                      <td className="px-3 py-2 text-right">{m.plannedQty}</td>
                      <td className="px-3 py-2 text-right">{m.actualQty}</td>
                      <td className="px-3 py-2 text-right">
                        <span className={m.isFlagged ? "text-rose-600 font-bold inline-flex items-center gap-1" : "text-slate-600"}>
                          {m.isFlagged && <AlertTriangle className="w-3 h-3" />}
                          {m.variancePct > 0 ? `+${m.variancePct}%` : `${m.variancePct}%`}
                        </span>
                      </td>
                      <td className="px-3 py-2 text-right">₹{m.totalCostRupees.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap gap-4 text-xs text-slate-600 pt-1">
              <span>Materials: <strong>₹{r.materialCostRupees.toFixed(2)}</strong></span>
              <span>Labour: <strong>₹{r.labourCostRupees.toFixed(2)}</strong></span>
              <span>Gas/Power: <strong>₹{r.gasPowerCostRupees.toFixed(2)}</strong></span>
              <span>Total Run Cost: <strong>₹{r.totalCostRupees.toFixed(2)}</strong></span>
              <span>Margin: <strong className="text-emerald-700">₹{r.marginPerPacketRupees.toFixed(2)} ({r.marginPct}%)</strong></span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

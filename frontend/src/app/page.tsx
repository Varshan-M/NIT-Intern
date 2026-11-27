"use client";

import React, { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import {
  AlertTriangle,
  Boxes,
  CheckCircle2,
  Factory,
  IndianRupee,
  PackageCheck,
  RefreshCw,
  TrendingUp,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function OverviewPage() {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const cardsRef = useRef<HTMLDivElement>(null);

  const loadData = async () => {
    setLoading(true);
    setError("");
    try {
      const [dash, sugg] = await Promise.all([
        apiFetch("/reports/dashboard", { user }),
        apiFetch("/production/plan-suggestions", { user }),
      ]);
      setData(dash);
      setSuggestions(sugg);
    } catch (err: any) {
      setError(err.message || "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [user]);

  useEffect(() => {
    if (!data || !cardsRef.current) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    gsap.fromTo(
      cardsRef.current.children,
      { opacity: 0, y: 12 },
      { opacity: 1, y: 0, duration: 0.4, stagger: 0.06, ease: "power2.out" }
    );
  }, [data]);

  if (loading && !data) {
    return <div className="py-16 text-center text-slate-500 text-sm">Loading ERP telemetry...</div>;
  }

  const kpis = data?.kpis || {};
  const alerts = data?.alerts || { variances: [], lowStock: [], shortages: [] };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Operations & Audit Overview</h1>
          <p className="text-sm text-slate-500">
            Signed in as <span className="font-medium text-slate-700">{user?.name}</span> ({user?.role})
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={loadData}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">{error}</div>
      )}

      {/* KPI Cards */}
      <div ref={cardsRef} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>RAW & PACKAGING STOCK</span>
            <Boxes className="w-4 h-4 text-amber-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">₹{Number(kpis.rawStockValueRupees || 0).toLocaleString("en-IN")}</p>
          <p className="mt-1 text-xs text-slate-500">{kpis.lowStockAlertsCount || 0} items at/below reorder level</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>FINISHED GOODS</span>
            <PackageCheck className="w-4 h-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">{kpis.finishedGoodsPackets || 0} pkts</p>
          <p className="mt-1 text-xs text-slate-500">{kpis.todayProductionPackets || 0} good pkts produced</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>TOTAL SALES (INCL. GST)</span>
            <IndianRupee className="w-4 h-4 text-indigo-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">₹{Number(kpis.totalSalesRupees || 0).toLocaleString("en-IN")}</p>
          <p className="mt-1 text-xs text-slate-500">{kpis.pendingOrdersCount || 0} pending orders • {kpis.pendingDispatchesCount || 0} to dispatch</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>OUTSTANDING RECEIVABLES</span>
            <IndianRupee className="w-4 h-4 text-amber-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">₹{Number(kpis.outstandingPaymentsRupees || 0).toLocaleString("en-IN")}</p>
          <p className="mt-1 text-xs text-slate-500">Collected: ₹{Number(kpis.collectedPaymentsRupees || 0).toLocaleString("en-IN")}</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>PRODUCTION YIELD</span>
            <Factory className="w-4 h-4 text-teal-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">{kpis.avgYieldPct || 0}%</p>
          <p className="mt-1 text-xs text-slate-500">{kpis.totalDamagedPouches || 0} damaged pouches logged</p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
            <span>VARIANCE & SHORTAGE ALERTS</span>
            <AlertTriangle className="w-4 h-4 text-rose-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {(kpis.varianceAlertsCount || 0) + (kpis.shortageOrdersCount || 0)}
          </p>
          <p className="mt-1 text-xs text-slate-500">{kpis.varianceAlertsCount || 0} BOM variances • {kpis.shortageOrdersCount || 0} order shortages</p>
        </div>
      </div>

      {/* Alerts & Production Planning */}
      {(alerts.variances.length > 0 || alerts.shortages.length > 0 || suggestions.length > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white rounded-xl border border-amber-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2 mb-3">
              <AlertTriangle className="w-4 h-4 text-amber-600" />
              Active Variance & Stock Shortage Alerts
            </h2>
            <div className="space-y-2 text-xs">
              {alerts.variances.map((v: any, idx: number) => (
                <div key={idx} className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 flex justify-between">
                  <span><strong>{v.batchNumber}:</strong> {v.message}</span>
                  <span className="font-semibold">{v.variancePct > 0 ? `+${v.variancePct}%` : `${v.variancePct}%`}</span>
                </div>
              ))}
              {alerts.shortages.map((s: any, idx: number) => (
                <div key={idx} className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-900">
                  <strong>{s.orderNumber} ({s.customerName}):</strong>{" "}
                  {s.items.map((i: any) => `${i.productName} short by ${i.shortageQty} pkts`).join(", ")}
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-xl border border-amber-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2 mb-3">
              <TrendingUp className="w-4 h-4 text-amber-600" />
              Smart Production Planning (Pending Demand)
            </h2>
            {suggestions.length === 0 ? (
              <p className="text-xs text-slate-500 flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Current finished goods cover all pending orders.
              </p>
            ) : (
              <div className="space-y-2 text-xs">
                {suggestions.map((s: any) => (
                  <div key={s.productId} className="p-3 rounded-lg bg-amber-50 border border-amber-200 text-amber-900">
                    <p className="font-semibold">{s.productName}</p>
                    <p className="mt-0.5">
                      Pending demand: <strong>{s.pendingDemand}</strong> pkts | Available: <strong>{s.availableStock}</strong> pkts | Shortage: <strong>{s.shortage}</strong> pkts
                    </p>
                    <p className="mt-1 text-amber-700 font-medium">
                      Recommendation: Run <strong>{s.recommendedBatches} batch(es)</strong> ({s.recommendedBatches * s.batchYield} expected pkts).
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Current Stock Levels</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.charts?.stockLevels || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="quantity" fill="#d97706" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Customer Billing & Collections (₹)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.charts?.salesByCustomer || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="customer" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="paid" name="Paid (₹)" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="outstanding" name="Outstanding (₹)" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText, ShieldAlert } from "lucide-react";
import { apiFetch, getDownloadUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const REPORTS = [
  { key: "sales", title: "Sales Register", desc: "Customer-wise & invoice-wise sales with GST" },
  { key: "gst", title: "GST Summary (GSTR-1 / 3B)", desc: "Outward supplies split by CGST, SGST, IGST" },
  { key: "purchases", title: "Purchase Register", desc: "Supplier receipts and raw material rates" },
  { key: "stock", title: "Stock Summary", desc: "Closing balances for raw, packaging & finished goods" },
  { key: "production", title: "Production & Variance", desc: "Planned vs actual consumption, yield & unit cost" },
  { key: "ageing", title: "Receivables Ageing", desc: "Customer outstanding dues by 0-30 / 31-60 / 61-90+ days" },
];

export default function ReportsPage() {
  const { user } = useAuth();
  const [dash, setDash] = useState<any>(null);
  const [ageing, setAgeing] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);

  useEffect(() => {
    Promise.all([
      apiFetch("/reports/dashboard", { user }),
      apiFetch("/reports/payments-ageing", { user }),
      apiFetch("/audit/logs", { user }).catch(() => []),
    ]).then(([d, a, l]) => {
      setDash(d);
      setAgeing(a);
      setLogs(l);
    });
  }, [user]);

  const gst = dash?.gstSummary || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Auditor Dashboard & Monthly Reports</h1>
        <p className="text-sm text-slate-500">Section 4.6 compliant exports (Excel, CSV, PDF), GSTR-3B summary, receivables ageing & audit trail</p>
      </div>

      {/* GST Summary Strip */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <p className="text-xs text-slate-500">Taxable Outward</p>
          <p className="text-lg font-bold text-slate-900">₹{Number(gst.taxableRupees || 0).toLocaleString("en-IN")}</p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <p className="text-xs text-slate-500">CGST</p>
          <p className="text-lg font-bold text-slate-900">₹{Number(gst.cgstRupees || 0).toFixed(2)}</p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <p className="text-xs text-slate-500">SGST</p>
          <p className="text-lg font-bold text-slate-900">₹{Number(gst.sgstRupees || 0).toFixed(2)}</p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <p className="text-xs text-slate-500">IGST</p>
          <p className="text-lg font-bold text-slate-900">₹{Number(gst.igstRupees || 0).toFixed(2)}</p>
        </div>
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <p className="text-xs text-slate-500">Total GST Liability</p>
          <p className="text-lg font-bold text-amber-600">₹{Number(gst.totalGstRupees || 0).toFixed(2)}</p>
        </div>
      </div>

      {/* Downloadable Reports Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {REPORTS.map((r) => (
          <div key={r.key} className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between gap-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">{r.title}</h3>
              <p className="text-xs text-slate-500 mt-1">{r.desc}</p>
            </div>
            <div className="flex items-center gap-2">
              <a
                href={getDownloadUrl(`/reports/export/${r.key}?format=xlsx`)}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-medium hover:bg-emerald-100"
              >
                <FileSpreadsheet className="w-3.5 h-3.5" /> Excel
              </a>
              <a
                href={getDownloadUrl(`/reports/export/${r.key}?format=csv`)}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-slate-50 text-slate-700 border border-slate-200 text-xs font-medium hover:bg-slate-100"
              >
                <Download className="w-3.5 h-3.5" /> CSV
              </a>
              <a
                href={getDownloadUrl(`/reports/export/${r.key}?format=pdf`)}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md bg-rose-50 text-rose-700 border border-rose-200 text-xs font-medium hover:bg-rose-100"
              >
                <FileText className="w-3.5 h-3.5" /> PDF
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* Outstanding Receivables Ageing */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">Outstanding Receivables & Ageing</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-4 py-3">Invoice #</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3 text-right">Total (₹)</th>
                <th className="px-4 py-3 text-right">Paid (₹)</th>
                <th className="px-4 py-3 text-right">Outstanding (₹)</th>
                <th className="px-4 py-3">Ageing Bucket</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(ageing?.outstandingAgeing || []).map((a: any) => (
                <tr key={a.invoiceNumber}>
                  <td className="px-4 py-3 font-medium">{a.invoiceNumber}</td>
                  <td className="px-4 py-3">{a.customerName}</td>
                  <td className="px-4 py-3 text-right">₹{a.totalRupees.toFixed(2)}</td>
                  <td className="px-4 py-3 text-right">₹{a.paidRupees.toFixed(2)}</td>
                  <td className="px-4 py-3 text-right font-semibold text-amber-700">₹{a.outstandingRupees.toFixed(2)}</td>
                  <td className="px-4 py-3 text-xs">{a.bucket} ({a.ageDays}d)</td>
                </tr>
              ))}
              {(!ageing?.outstandingAgeing || ageing.outstandingAgeing.length === 0) && (
                <tr><td colSpan={6} className="px-4 py-6 text-center text-slate-400">No outstanding receivables.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Immutable Audit Trail */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-slate-700" />
          <h2 className="text-sm font-semibold text-slate-900">System Audit Trail</h2>
        </div>
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 uppercase sticky top-0">
              <tr>
                <th className="px-4 py-2.5">Time</th>
                <th className="px-4 py-2.5">User (Role)</th>
                <th className="px-4 py-2.5">Action</th>
                <th className="px-4 py-2.5">Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2 text-slate-500">{l.timestamp.slice(0, 19).replace("T", " ")}</td>
                  <td className="px-4 py-2 font-medium">{l.userName} ({l.userRole})</td>
                  <td className="px-4 py-2 font-mono text-[11px]">{l.action}</td>
                  <td className="px-4 py-2 text-slate-700">{l.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { Check, FileDown, IndianRupee, MessageCircle, RefreshCw, Truck, X } from "lucide-react";
import { apiFetch, getDownloadUrl } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function SalesPage() {
  const { user } = useAuth();
  const [orders, setOrders] = useState<any[]>([]);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [payInvoiceId, setPayInvoiceId] = useState("");
  const [payAmount, setPayAmount] = useState("");
  const [payMethod, setPayMethod] = useState<"upi" | "cash" | "neft" | "cheque">("upi");
  const [payRef, setPayRef] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadAll = async () => {
    try {
      const [o, inv] = await Promise.all([
        apiFetch("/sales/orders", { user }),
        apiFetch("/sales/invoices", { user }),
      ]);
      setOrders(o);
      setInvoices(inv);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  useEffect(() => {
    loadAll();
    const onFocus = () => loadAll();
    window.addEventListener("focus", onFocus);
    const timer = setInterval(loadAll, 10000);
    return () => {
      window.removeEventListener("focus", onFocus);
      clearInterval(timer);
    };
  }, [user]);

  const handleApprove = async (orderId: string) => {
    setMsg("");
    setErr("");
    try {
      const inv = await apiFetch(`/sales/orders/${orderId}/approve`, {
        method: "POST",
        user,
        body: JSON.stringify({}),
      });
      setMsg(`Approved & generated GST Invoice ${inv.invoiceNumber} (₹${inv.totalRupees})`);
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleDispatch = async (invoiceId: string) => {
    setMsg("");
    setErr("");
    try {
      await apiFetch(`/sales/invoices/${invoiceId}/dispatch`, { method: "POST", user });
      setMsg("Invoice dispatched and finished-goods stock deducted.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/sales/payments", {
        method: "POST",
        user,
        body: JSON.stringify({
          invoiceId: payInvoiceId,
          amountRupees: Number(payAmount),
          method: payMethod,
          referenceNo: payRef,
        }),
      });
      setPayInvoiceId("");
      setPayAmount("");
      setPayRef("");
      setMsg("Customer payment recorded against invoice.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Sales Orders, GST Billing & Dispatch</h1>
          <p className="text-sm text-slate-500">
            Order-to-Cash loop: Mobile Order → Stock Check → GST Invoice → Dispatch
            {user?.role === "salesman" && " (Salesman view: shows only your own orders — sign in as Factory Admin to view all incoming orders)"}
          </p>
        </div>
        <button
          onClick={loadAll}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">{err}</div>}

      {/* Orders Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">Sales Orders Queue</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-4 py-3">Order #</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Items & Stock Check</th>
                <th className="px-4 py-3">GST Type</th>
                <th className="px-4 py-3 text-right">Est. Total</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {orders.map((o) => (
                <tr key={o.id} className="hover:bg-slate-50/60">
                  <td className="px-4 py-3 font-medium">{o.orderNumber}</td>
                  <td className="px-4 py-3">
                    <div>{o.customerName}</div>
                    <div className="text-xs text-slate-400">{o.customerState}</div>
                  </td>
                  <td className="px-4 py-3">
                    {o.items.map((i: any, idx: number) => (
                      <div key={idx} className="text-xs">
                        {i.productName} × <strong>{i.quantity}</strong>{" "}
                        {i.shortageQty > 0 && (
                          <span className="ml-1 px-1.5 py-0.5 rounded bg-rose-100 text-rose-700 font-semibold">
                            Shortage: {i.shortageQty} pkts
                          </span>
                        )}
                      </div>
                    ))}
                  </td>
                  <td className="px-4 py-3 text-xs">{o.supplyType}</td>
                  <td className="px-4 py-3 text-right font-medium">₹{o.estimatedTotalRupees.toFixed(2)}</td>
                  <td className="px-4 py-3">
                    <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700 uppercase">
                      {o.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    {o.status === "submitted" && user?.role === "admin" && (
                      <button
                        onClick={() => handleApprove(o.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-600 text-white text-xs font-medium hover:bg-emerald-700"
                      >
                        <Check className="w-3.5 h-3.5" /> Approve & Invoice
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {orders.length === 0 && (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-slate-400">No orders yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Invoices Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">GST Tax Invoices & Dispatch</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 text-slate-600 text-xs uppercase">
              <tr>
                <th className="px-4 py-3">Invoice #</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3 text-right">Taxable</th>
                <th className="px-4 py-3 text-right">CGST+SGST / IGST</th>
                <th className="px-4 py-3 text-right">Total</th>
                <th className="px-4 py-3 text-right">Outstanding</th>
                <th className="px-4 py-3">Dispatch</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {invoices.map((inv) => {
                const waText = encodeURIComponent(
                  `Tax Invoice ${inv.invoiceNumber} for ${inv.customerName}: Total Rs.${inv.totalRupees}, Outstanding Rs.${inv.outstandingRupees}`
                );
                return (
                  <tr key={inv.id} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3 font-medium">{inv.invoiceNumber}</td>
                    <td className="px-4 py-3">{inv.customerName}</td>
                    <td className="px-4 py-3 text-right">₹{inv.taxableRupees.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right text-xs">
                      {inv.supplyType === "INTRA_STATE"
                        ? `₹${inv.cgstRupees.toFixed(2)} + ₹${inv.sgstRupees.toFixed(2)}`
                        : `IGST ₹${inv.igstRupees.toFixed(2)}`}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold">₹{inv.totalRupees.toFixed(2)}</td>
                    <td className="px-4 py-3 text-right font-semibold text-amber-700">₹{inv.outstandingRupees.toFixed(2)}</td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${inv.dispatchStatus === "dispatched" ? "bg-emerald-100 text-emerald-700" : "bg-amber-100 text-amber-700"}`}>
                        {inv.dispatchStatus}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right space-x-1.5 whitespace-nowrap">
                      <a
                        href={getDownloadUrl(`/sales/invoices/${inv.id}/pdf`)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-slate-200 text-xs hover:bg-slate-50"
                      >
                        <FileDown className="w-3.5 h-3.5" /> PDF
                      </a>
                      <a
                        href={`https://wa.me/?text=${waText}`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-emerald-200 text-emerald-700 text-xs hover:bg-emerald-50"
                      >
                        <MessageCircle className="w-3.5 h-3.5" /> Share
                      </a>
                      {inv.dispatchStatus === "pending" && (user?.role === "admin" || user?.role === "production") && (
                        <button
                          onClick={() => handleDispatch(inv.id)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-amber-600 text-white text-xs hover:bg-amber-700"
                        >
                          <Truck className="w-3.5 h-3.5" /> Dispatch
                        </button>
                      )}
                      {inv.outstandingRupees > 0 && (user?.role === "admin" || user?.role === "accountant") && (
                        <button
                          onClick={() => {
                            setPayInvoiceId(inv.id);
                            setPayAmount(String(inv.outstandingRupees));
                          }}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-900 text-white text-xs hover:bg-slate-800"
                        >
                          <IndianRupee className="w-3.5 h-3.5" /> Record Payment
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
              {invoices.length === 0 && (
                <tr><td colSpan={8} className="px-4 py-8 text-center text-slate-400">No invoices yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Record Payment Received Form */}
      {payInvoiceId && (
        <form onSubmit={handleRecordPayment} className="bg-white rounded-xl border border-amber-300 p-5 shadow-md space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Record Payment Received from Customer</h3>
            <button type="button" onClick={() => setPayInvoiceId("")} className="text-slate-400 hover:text-slate-600">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Amount Received (₹)</label>
              <input
                type="number"
                step="0.01"
                value={payAmount}
                onChange={(e) => setPayAmount(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Payment Mode</label>
              <select
                value={payMethod}
                onChange={(e) => setPayMethod(e.target.value as any)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="upi">UPI</option>
                <option value="cash">Cash (via Salesman)</option>
                <option value="neft">NEFT / Bank Transfer</option>
                <option value="cheque">Cheque</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Reference / Receipt #</label>
              <input
                type="text"
                placeholder="UPI ID / Receipt No"
                value={payRef}
                onChange={(e) => setPayRef(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <button type="submit" className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700">
              Confirm Receipt
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { Database, Plus, Search, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function MastersPage() {
  const { user } = useAuth();
  const [products, setProducts] = useState<any[]>([]);
  const [materials, setMaterials] = useState<any[]>([]);
  const [customers, setCustomers] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [boms, setBoms] = useState<any[]>([]);
  const [usersList, setUsersList] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [prodName, setProdName] = useState("");
  const [prodSku, setProdSku] = useState("");
  const [prodGrams, setProdGrams] = useState("200");
  const [prodBatchYield, setProdBatchYield] = useState("");
  const [prodPrice, setProdPrice] = useState("");

  const [matName, setMatName] = useState("");
  const [matCat, setMatCat] = useState<"raw" | "packaging">("raw");
  const [matUnit, setMatUnit] = useState("kg");
  const [matQty, setMatQty] = useState("");
  const [matRate, setMatRate] = useState("");

  const [bomProductId, setBomProductId] = useState("");
  const [bomYield, setBomYield] = useState("200");
  const [bomMaterialId, setBomMaterialId] = useState("");
  const [bomMatQty, setBomMatQty] = useState("");
  const [bomDraftItems, setBomDraftItems] = useState<{ materialId: string; materialName: string; qtyPerBatch: number; unit: string }[]>([]);

  const [custName, setCustName] = useState("");
  const [custState, setCustState] = useState("Tamil Nadu");
  const [custStateCode, setCustStateCode] = useState("33");
  const [custType, setCustType] = useState<"" | "retailer" | "distributor">("");
  const [selectedMasterCust, setSelectedMasterCust] = useState("");

  const [supName, setSupName] = useState("");
  const [custSearch, setCustSearch] = useState("");

  const loadAll = async () => {
    const [p, m, c, s, b, u] = await Promise.all([
      apiFetch("/masters/products", { user }),
      apiFetch("/masters/materials", { user }),
      apiFetch("/masters/customers", { user }),
      apiFetch("/masters/suppliers", { user }),
      apiFetch("/masters/boms", { user }),
      apiFetch("/masters/users", { user }),
    ]);
    setProducts(p);
    setMaterials(m);
    setCustomers(c);
    setSuppliers(s);
    setBoms(b);
    setUsersList(u);
  };

  useEffect(() => {
    loadAll();
  }, [user]);

  const handleClear = async () => {
    setErr("");
    setMsg("");
    await apiFetch("/masters/clear-data", { method: "POST", user });
    setMsg("All data cleared. Arusuvai store is ready for fresh entries.");
    await loadAll();
  };

  const handleSeed = async () => {
    setErr("");
    setMsg("");
    await apiFetch("/masters/seed-benchmark", { method: "POST", user });
    setMsg("Section 5 benchmark master data & opening stock loaded.");
    await loadAll();
  };

  const handleAddProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await apiFetch("/masters/products", {
        method: "POST",
        user,
        body: JSON.stringify({
          name: prodName,
          sku: prodSku,
          packSizeGrams: Number(prodGrams),
          expectedYieldPackets: Number(prodBatchYield || 200),
          sellingPriceRupees: Number(prodPrice),
          gstRatePct: 5,
        }),
      });
      setProdName("");
      setProdSku("");
      setProdBatchYield("");
      setProdPrice("");
      setMsg("Product added.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleAddMaterial = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await apiFetch("/masters/materials", {
        method: "POST",
        user,
        body: JSON.stringify({
          name: matName,
          category: matCat,
          unit: matUnit,
          openingQty: Number(matQty || 0),
          currentWacRupees: Number(matRate || 0),
        }),
      });
      setMatName("");
      setMatQty("");
      setMatRate("");
      setMsg("Material added.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleAddCustomer = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    if (!custType) {
      setErr("Please select Retailer or Distributor.");
      return;
    }
    try {
      await apiFetch("/masters/customers", {
        method: "POST",
        user,
        body: JSON.stringify({
          name: custName,
          customerType: custType,
          state: custState,
          stateCode: custStateCode,
        }),
      });
      setCustName("");
      setCustType("");
      setSelectedMasterCust("");
      setMsg("Customer added.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleAddSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await apiFetch("/masters/suppliers", {
        method: "POST",
        user,
        body: JSON.stringify({ name: supName, state: "Tamil Nadu", stateCode: "33" }),
      });
      setSupName("");
      setMsg("Supplier added.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleAddBomItem = () => {
    const mat = materials.find((m) => m.id === bomMaterialId);
    if (!mat || !bomMatQty || Number(bomMatQty) <= 0) return;
    setBomDraftItems((prev) => [
      ...prev.filter((i) => i.materialId !== mat.id),
      { materialId: mat.id, materialName: mat.name, qtyPerBatch: Number(bomMatQty), unit: mat.unit },
    ]);
    setBomMaterialId("");
    setBomMatQty("");
  };

  const handleSaveBom = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    if (!bomProductId || bomDraftItems.length === 0) {
      setErr("Select a product and add at least one BOM material.");
      return;
    }
    try {
      await apiFetch("/masters/boms", {
        method: "POST",
        user,
        body: JSON.stringify({
          productId: bomProductId,
          expectedYieldPackets: Number(bomYield || 200),
          items: bomDraftItems.map((i) => ({
            materialId: i.materialId,
            qtyPerBatch: i.qtyPerBatch,
            unit: i.unit,
          })),
        }),
      });
      setBomProductId("");
      setBomDraftItems([]);
      setMsg("BOM saved successfully.");
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleDelete = async (endpoint: string, label: string) => {
    setErr("");
    setMsg("");
    try {
      await apiFetch(endpoint, { method: "DELETE", user });
      setMsg(`Deleted ${label}.`);
      await loadAll();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const filteredCustomers = customers.filter((c) =>
    `${c.name} ${c.state} ${c.customerType}`.toLowerCase().includes(custSearch.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Arusuvai Master Data & BOM Registry</h1>
          <p className="text-sm text-slate-500">Manage products, materials, customers, suppliers, and Bills of Materials</p>
        </div>
        {user?.role === "admin" && (
          <div className="flex items-center gap-2">
            <button
              onClick={handleClear}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-rose-200 bg-rose-50 text-rose-700 text-xs font-medium hover:bg-rose-100"
            >
              <Trash2 className="w-3.5 h-3.5" />
              Clear All Data
            </button>
            <button
              onClick={handleSeed}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-900 text-white text-xs font-medium hover:bg-slate-800"
            >
              <Database className="w-3.5 h-3.5" />
              Seed Section 5 Benchmark
            </button>
          </div>
        )}
      </div>

      {msg && <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">{msg}</div>}
      {err && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">{err}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Finished Products</h2>
          {user?.role === "admin" && (
            <form onSubmit={handleAddProduct} className="grid grid-cols-2 sm:grid-cols-5 gap-2">
              <input placeholder="Name (e.g. Murukku)" value={prodName} onChange={(e) => setProdName(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" required />
              <input placeholder="SKU" value={prodSku} onChange={(e) => setProdSku(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" required />
              <input type="number" min={1} placeholder="Batch Pkts" value={prodBatchYield} onChange={(e) => setProdBatchYield(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" />
              <input type="number" placeholder="Price ₹" value={prodPrice} onChange={(e) => setProdPrice(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" required />
              <button type="submit" className="inline-flex items-center justify-center gap-1 rounded bg-amber-600 text-white text-xs font-medium px-2 py-1.5 hover:bg-amber-700">
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          )}
          <div className="space-y-2 text-sm">
            {products.map((p) => (
              <div key={p.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50 flex items-center justify-between gap-2">
                <div>
                  <p className="font-semibold">{p.name} <span className="text-xs text-slate-500">({p.sku})</span></p>
                  <p className="text-xs text-slate-500">HSN: {p.hsnCode} • GST: {p.gstRatePct}%</p>
                </div>
                <div className="flex items-center gap-2.5">
                  <p className="font-bold">₹{p.sellingPriceRupees}</p>
                  {user?.role === "admin" && (
                    <button
                      type="button"
                      onClick={() => handleDelete(`/masters/products/${p.id}`, p.name)}
                      title="Delete product"
                      className="p-1.5 rounded text-rose-600 hover:bg-rose-100"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
            {products.length === 0 && <p className="text-xs text-slate-400">No products yet.</p>}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-900">Customers</h2>
            <div className="relative w-48">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
              <input
                placeholder="Search customers..."
                value={custSearch}
                onChange={(e) => setCustSearch(e.target.value)}
                className="w-full rounded border pl-7 pr-2 py-1 text-xs"
              />
            </div>
          </div>
          <select
            value={selectedMasterCust}
            onChange={(e) => setSelectedMasterCust(e.target.value)}
            className="w-full rounded border border-slate-200 px-2.5 py-1.5 text-xs"
          >
            <option value="">-- Select Registered Customer or Add Other --</option>
            {filteredCustomers.map((c) => (
              <option key={c.id} value={c.id}>{c.name} ({c.state})</option>
            ))}
            <option value="__other__">+ Other (Add New Customer)</option>
          </select>
          {selectedMasterCust === "__other__" && (
            <form onSubmit={handleAddCustomer} className="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1">
              <input placeholder="Customer Name *" value={custName} onChange={(e) => setCustName(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" required />
              <select value={custType} onChange={(e) => setCustType(e.target.value as any)} className="rounded border px-2 py-1.5 text-xs" required>
                <option value="">-- Type --</option>
                <option value="retailer">Retailer</option>
                <option value="distributor">Distributor</option>
              </select>
              <input placeholder="State (e.g. Tamil Nadu)" value={custState} onChange={(e) => { setCustState(e.target.value); setCustStateCode(e.target.value.toLowerCase().includes("karnataka") ? "29" : "33"); }} className="rounded border px-2.5 py-1.5 text-xs" required />
              <button type="submit" className="inline-flex items-center justify-center gap-1 rounded bg-amber-600 text-white text-xs font-medium px-2 py-1.5 hover:bg-amber-700">
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          )}
          <div className="space-y-2 text-sm">
            {(custSearch.trim()
              ? filteredCustomers
              : selectedMasterCust && selectedMasterCust !== "__other__"
              ? filteredCustomers.filter((c) => c.id === selectedMasterCust)
              : []
            ).map((c) => (
              <div key={c.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50 flex items-center justify-between gap-2">
                <div>
                  <p className="font-semibold">{c.name}</p>
                  <p className="text-xs text-slate-500">{c.customerType.toUpperCase()} • {c.state} ({c.stateCode})</p>
                </div>
                <div className="flex items-center gap-2">
                  <p className="text-xs font-mono text-slate-600">{c.gstin}</p>
                  {user?.role === "admin" && (
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedMasterCust("");
                        handleDelete(`/masters/customers/${c.id}`, c.name);
                      }}
                      title="Delete customer"
                      className="p-1.5 rounded text-rose-600 hover:bg-rose-100"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Raw & Packaging Materials</h2>
          <form onSubmit={handleAddMaterial} className="grid grid-cols-2 sm:grid-cols-6 gap-2">
            <input placeholder="Material Name" value={matName} onChange={(e) => setMatName(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" required />
            <select value={matCat} onChange={(e) => setMatCat(e.target.value as any)} className="rounded border px-2 py-1.5 text-xs">
              <option value="raw">Raw</option>
              <option value="packaging">Packaging</option>
            </select>
            <input type="number" step="0.01" placeholder="Qty (e.g. 10)" value={matQty} onChange={(e) => setMatQty(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" />
            <select value={matUnit} onChange={(e) => setMatUnit(e.target.value)} className="rounded border px-2 py-1.5 text-xs">
              <option value="kg">kg</option>
              <option value="L">L</option>
              <option value="piece">piece</option>
              <option value="g">g</option>
              <option value="mL">mL</option>
            </select>
            <input type="number" step="0.01" placeholder="Rate ₹" value={matRate} onChange={(e) => setMatRate(e.target.value)} className="rounded border px-2.5 py-1.5 text-xs" />
            <button type="submit" className="inline-flex items-center justify-center gap-1 rounded bg-amber-600 text-white text-xs font-medium px-2 py-1.5 hover:bg-amber-700">
              <Plus className="w-3.5 h-3.5" /> Add
            </button>
          </form>
          <div className="space-y-2 text-sm">
            {materials.map((m) => (
              <div key={m.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50 flex items-center justify-between gap-2">
                <div>
                  <p className="font-semibold">{m.name}</p>
                  <p className="text-xs text-slate-500">{m.category.toUpperCase()} • Unit: {m.unit}</p>
                </div>
                <div className="flex items-center gap-2.5">
                  <p className="font-semibold">₹{Number(m.currentWacRupees).toFixed(2)}/{m.unit}</p>
                  {(user?.role === "admin" || user?.role === "production") && (
                    <button
                      type="button"
                      onClick={() => handleDelete(`/masters/materials/${m.id}`, m.name)}
                      title="Delete material"
                      className="p-1.5 rounded text-rose-600 hover:bg-rose-100"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
            {materials.length === 0 && <p className="text-xs text-slate-400">No materials yet.</p>}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="space-y-2">
            <h2 className="text-sm font-semibold text-slate-900">Suppliers</h2>
            <form onSubmit={handleAddSupplier} className="flex gap-2">
              <input placeholder="Supplier Name" value={supName} onChange={(e) => setSupName(e.target.value)} className="flex-1 rounded border px-2.5 py-1.5 text-xs" required />
              <button type="submit" className="inline-flex items-center gap-1 rounded bg-amber-600 text-white text-xs font-medium px-3 py-1.5 hover:bg-amber-700">
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
            <div className="flex flex-wrap gap-2">
              {suppliers.map((s) => (
                <span key={s.id} className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-slate-100 text-xs font-medium">
                  {s.name}
                  {(user?.role === "admin" || user?.role === "production") && (
                    <button
                      type="button"
                      onClick={() => handleDelete(`/masters/suppliers/${s.id}`, s.name)}
                      title="Delete supplier"
                      className="text-rose-600 hover:text-rose-800"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  )}
                </span>
              ))}
            </div>
          </div>

          <div className="pt-2 border-t border-slate-100 space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Bill of Materials (BOM)</h2>
            <div className="space-y-3 text-sm">
              {boms.map((b) => (
                <div key={b.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50">
                  <div className="flex items-center justify-between">
                    <p className="font-semibold">{b.productName} (1 Batch = {b.expectedYieldPackets} pkts)</p>
                    {(user?.role === "admin" || user?.role === "production") && (
                      <button
                        type="button"
                        onClick={() => handleDelete(`/masters/boms/${b.id}`, b.productName)}
                        title="Delete BOM"
                        className="p-1 rounded text-rose-600 hover:bg-rose-100"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                  <ul className="mt-2 space-y-1 text-xs text-slate-600">
                    {b.items.map((i: any) => (
                      <li key={i.materialId} className="flex justify-between">
                        <span>{i.materialName} ({i.materialCategory})</span>
                        <span className="font-medium">{i.qtyPerBatch} {i.unit}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
              {boms.length === 0 && <p className="text-xs text-slate-400">No BOMs configured yet.</p>}
            </div>
          </div>
        </div>
      </div>

      {/* Registered App Users & Salesmen */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">Registered App Accounts (Salesmen & Customers)</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-sm">
          {usersList.map((u) => (
            <div key={u.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50 flex items-center justify-between gap-2">
              <div className="min-w-0">
                <p className="font-semibold truncate">{u.name || u.email}</p>
                <p className="text-xs text-slate-500 truncate">{u.email} • {(u.accountType || u.role || "user").toUpperCase()}</p>
              </div>
              {user?.role === "admin" && (
                <button
                  type="button"
                  onClick={() => handleDelete(`/masters/users/${u.id}`, u.name || u.email)}
                  title="Delete user"
                  className="p-1.5 rounded text-rose-600 hover:bg-rose-100 shrink-0"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          ))}
          {usersList.length === 0 && <p className="text-xs text-slate-400">No registered app accounts yet.</p>}
        </div>
      </div>
    </div>
  );
}

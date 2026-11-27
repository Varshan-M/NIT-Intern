"use client";

import React, { useEffect, useRef } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import gsap from "gsap";
import {
  BarChart3,
  Boxes,
  Database,
  Factory,
  LayoutDashboard,
  LogOut,
  ShoppingCart,
} from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import { UserRole } from "@/lib/api";
import { LoginPage } from "@/components/LoginPage";

const NAV_ITEMS: { href: string; label: string; icon: React.ComponentType<{ className?: string }>; roles: UserRole[] }[] = [
  { href: "/", label: "Overview", icon: LayoutDashboard, roles: ["admin", "owner", "auditor", "accountant", "production", "salesman"] },
  { href: "/sales", label: "Orders & GST Billing", icon: ShoppingCart, roles: ["admin", "salesman", "accountant", "auditor", "owner"] },
  { href: "/production", label: "Production & BOM", icon: Factory, roles: ["admin", "production", "auditor", "owner"] },
  { href: "/inventory", label: "Inventory & Ledger", icon: Boxes, roles: ["admin", "production", "auditor", "owner", "accountant"] },
  { href: "/reports", label: "Auditor & Reports", icon: BarChart3, roles: ["admin", "auditor", "accountant", "owner"] },
  { href: "/masters", label: "Master Data & Seed", icon: Database, roles: ["admin", "production", "salesman"] },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, ready, logout } = useAuth();
  const mainRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (typeof window === "undefined" || !user) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!mainRef.current) return;
    gsap.fromTo(
      mainRef.current,
      { opacity: 0, y: 8 },
      { opacity: 1, y: 0, duration: 0.35, ease: "power2.out" }
    );
  }, [pathname, user]);

  if (!ready) {
    return <div className="min-h-screen bg-slate-950" />;
  }

  if (!user) {
    return <LoginPage />;
  }

  const visibleNav = NAV_ITEMS.filter((item) => item.roles.includes(user.role));

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-950 text-slate-100 flex flex-col border-r border-slate-800 shrink-0">
        <div className="p-5 border-b border-slate-800">
          <div className="flex items-center gap-3">
            <img
              src="/arusuvai-logo.png"
              alt="Arusuvai Logo"
              className="h-9 w-9 rounded-lg object-cover border border-slate-700 shrink-0"
            />
            <div>
              <p className="text-sm font-semibold tracking-tight">Arusuvai</p>
              <p className="text-[11px] text-slate-400">Order-to-Audit ERP</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-amber-600 text-white"
                    : "text-slate-300 hover:bg-slate-900 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Signed-in User Footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-900/50 space-y-2.5">
          <div>
            <p className="text-xs font-semibold text-white truncate">{user.name}</p>
            <p className="text-[11px] text-slate-400 truncate">{user.email}</p>
            <span className="mt-1 inline-block px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-semibold uppercase">
              {user.role}
            </span>
          </div>
          <button
            onClick={logout}
            className="w-full inline-flex items-center justify-center gap-1.5 rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 overflow-y-auto">
        <div ref={mainRef} className="max-w-7xl mx-auto p-6 md:p-8">
          {children}
        </div>
      </main>
    </div>
  );
}

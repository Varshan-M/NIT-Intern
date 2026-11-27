"use client";

import React, { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { LogIn, Sparkles } from "lucide-react";
import { UserRole } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const SNACK_CARDS = [
  {
    name: "Crispy Murukku",
    subtitle: "Traditional Rice & Urad Spiral",
    image: "/snacks/murukku.jpg",
    tag: "Signature Batch",
  },
  {
    name: "Madras Mixture",
    subtitle: "Spiced Sev, Cashews & Curry Leaf",
    image: "/snacks/mixture.jpg",
    tag: "Bestseller",
  },
  {
    name: "Nendran Banana Chips",
    subtitle: "Turmeric & Cracked Pepper",
    image: "/snacks/chips.jpg",
    tag: "Freshly Fried",
  },
  {
    name: "Festive Sweets",
    subtitle: "Mysore Pak, Laddu & Athirasam",
    image: "/snacks/sweets.jpg",
    tag: "Pure Ghee",
  },
];

export function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole | "">("");
  const [error, setError] = useState("");

  const containerRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const heroRef = useRef<HTMLDivElement>(null);
  const logoRef = useRef<HTMLImageElement>(null);
  const photoCardsRef = useRef<(HTMLDivElement | null)[]>([]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const ctx = gsap.context(() => {
      gsap.fromTo(
        heroRef.current,
        { opacity: 0, x: -24 },
        { opacity: 1, x: 0, duration: 0.65, ease: "power3.out" }
      );
      gsap.fromTo(
        cardRef.current,
        { opacity: 0, y: 24, scale: 0.97 },
        { opacity: 1, y: 0, scale: 1, duration: 0.65, ease: "power3.out" }
      );
      gsap.fromTo(
        logoRef.current,
        { rotate: -14, scale: 0.85 },
        { rotate: 0, scale: 1, duration: 0.7, ease: "back.out(1.7)" }
      );

      photoCardsRef.current.forEach((el, idx) => {
        if (!el) return;
        gsap.fromTo(
          el,
          { opacity: 0, y: 26, scale: 0.92 },
          { opacity: 1, y: 0, scale: 1, duration: 0.6, delay: 0.1 + idx * 0.1, ease: "power3.out" }
        );
        gsap.to(el, {
          y: idx % 2 === 0 ? -8 : 8,
          duration: 3.0 + idx * 0.45,
          repeat: -1,
          yoyo: true,
          ease: "sine.inOut",
        });
      });
    }, containerRef);

    return () => ctx.revert();
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!username.trim() || !email.trim() || !role) {
      setError("Please enter your username, email, and select a role.");
      return;
    }
    login(username, email, role);
  };

  return (
    <div
      ref={containerRef}
      className="relative min-h-screen w-full overflow-hidden bg-gradient-to-br from-amber-50 via-orange-50/40 to-white flex items-center justify-center p-4 md:p-8"
    >
      {/* Warm saffron & turmeric soft ambient highlights */}
      <div className="pointer-events-none absolute -top-40 -left-40 h-[28rem] w-[28rem] rounded-full bg-amber-300/25 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-40 -right-40 h-[28rem] w-[28rem] rounded-full bg-orange-300/25 blur-3xl" />

      <div className="relative z-10 w-full max-w-6xl grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        {/* Left: Real South Indian Snacks Showcase */}
        <div ref={heroRef} className="lg:col-span-7 space-y-6">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-amber-100 border border-amber-300 text-amber-800 text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              Authentic South Indian Snacks Manufacturing
            </div>
            <h2 className="text-3xl md:text-4xl font-bold tracking-tight text-slate-900">
              Crafted with Tradition.{" "}
              <span className="text-amber-600">Tracked to the Gram.</span>
            </h2>
            <p className="text-sm text-slate-600 max-w-xl">
              From field salesman orders to BOM production runs, immutable stock ledgers, GST billing, and month-end audits.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-4">
            {SNACK_CARDS.map((snack, idx) => (
              <div
                key={snack.name}
                ref={(el) => { photoCardsRef.current[idx] = el; }}
                className="group relative overflow-hidden rounded-2xl border border-amber-200 bg-white shadow-lg aspect-[4/3]"
              >
                <img
                  src={snack.image}
                  alt={snack.name}
                  className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-110"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/15 to-transparent" />
                <span className="absolute top-2.5 right-2.5 px-2.5 py-0.5 rounded-full bg-amber-500 text-white text-[10px] font-bold uppercase tracking-wide shadow">
                  {snack.tag}
                </span>
                <div className="absolute bottom-3 left-3 right-3">
                  <p className="text-sm font-bold text-white leading-tight">{snack.name}</p>
                  <p className="text-[11px] text-amber-100 mt-0.5">{snack.subtitle}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Arusuvai Sign In Card */}
        <div className="lg:col-span-5 flex justify-center">
          <div
            ref={cardRef}
            className="w-full max-w-md rounded-2xl border border-amber-200/80 bg-white/95 backdrop-blur-xl p-8 shadow-xl text-slate-900"
          >
            <div className="flex flex-col items-center text-center mb-6">
              <img
                ref={logoRef}
                src="/arusuvai-logo.png"
                alt="Arusuvai Logo"
                className="h-16 w-16 rounded-2xl object-cover border border-amber-300 shadow-md mb-3"
              />
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">Arusuvai</h1>
              <p className="text-xs text-amber-700 font-semibold mt-0.5">
                Order-to-Audit Manufacturing ERP
              </p>
            </div>

            {error && (
              <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Username</label>
                <input
                  type="text"
                  placeholder="Enter your name"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Email Address</label>
                <input
                  type="email"
                  placeholder="name@arusuvai.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">Select Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value as UserRole)}
                  className="w-full rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-amber-500 focus:outline-none focus:ring-1 focus:ring-amber-500"
                  required
                >
                  <option value="">-- Select Role --</option>
                  <option value="admin">Factory Admin</option>
                  <option value="production">Production Supervisor</option>
                  <option value="salesman">Field Salesman</option>
                  <option value="auditor">Auditor (Read-Only)</option>
                  <option value="accountant">Accountant</option>
                  <option value="owner">Owner</option>
                </select>
              </div>

              <button
                type="submit"
                className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-amber-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-amber-700 transition-colors shadow-md shadow-amber-600/20"
              >
                <LogIn className="w-4 h-4" />
                Sign In to Arusuvai ERP
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}

import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/lib/auth-context";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "Arusuvai — Order-to-Audit Manufacturing ERP",
  description: "Arusuvai South Indian Snacks Manufacturing ERP: Sales Orders, BOM Production, Stock Ledger, GST Billing, and Audit Reports.",
  icons: { icon: "/arusuvai-logo.png" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="font-sans antialiased">
        <AuthProvider>
          <AppShell>{children}</AppShell>
        </AuthProvider>
      </body>
    </html>
  );
}

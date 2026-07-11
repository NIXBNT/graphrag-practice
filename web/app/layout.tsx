import type { Metadata } from "next";
import "./globals.css";
import { AppProvider } from "@/lib/app-context";
import { AppShell } from "@/components/app-shell";
import { AuthGate } from "@/components/auth-gate";

export const metadata: Metadata = {
  title: { default: "Governed Evidence", template: "%s · Governed Evidence" },
  description: "Mock-data governed evidence platform proof of concept",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en-AU">
      <body>
        <a className="skip-link" href="#main-content">Skip to main content</a>
        <AuthGate><AppProvider><AppShell>{children}</AppShell></AppProvider></AuthGate>
      </body>
    </html>
  );
}

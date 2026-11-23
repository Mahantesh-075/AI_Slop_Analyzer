import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "AI Slop Analyzer - Passive Code, UI & Risk Audit",
  description: "Detect machine slop, security leaks, crash risks, and waste in public websites and Git repos.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
      </head>
      <body className="min-h-screen flex flex-col bg-slate-50 text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}

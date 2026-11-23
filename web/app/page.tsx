"use client";

import React, { useState } from "react";
import { Shield, Sparkles, Terminal, BookOpen, Layers, CheckCircle2 } from "lucide-react";
import { ScanDetails } from "../lib/api";
import { ScanForm } from "../components/ScanForm";
import { ScanProgress } from "../components/ScanProgress";
import { ReportView } from "../components/ReportView";

export default function Home() {
  const [currentScan, setCurrentScan] = useState<ScanDetails | null>(null);

  function handleScanStarted(scan: ScanDetails) {
    setCurrentScan(scan);
  }

  function handleScanUpdated(updated: ScanDetails) {
    setCurrentScan(updated);
  }

  function handleScanFinished(finished: ScanDetails) {
    setCurrentScan(finished);
  }

  function handleReset() {
    setCurrentScan(null);
  }

  return (
    <div className="flex-1 flex flex-col">
      {/* Top Navigation */}
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur-md sticky top-0 z-40">
        <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5 cursor-pointer" onClick={handleReset}>
            <div className="h-9 w-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white shadow-sm shadow-indigo-200">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <span className="font-extrabold text-base tracking-tight text-slate-900 block leading-tight">
                AI Slop Analyzer
              </span>
              <span className="text-[10px] font-semibold text-indigo-600 uppercase tracking-widest block">
                Passive Quality & Risk Audit
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <a
              href="https://namethatui.com/"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden sm:flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-indigo-600 transition-colors"
            >
              <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
              <span>Name That UI</span>
            </a>
            <a
              href="/health"
              target="_blank"
              className="text-xs font-semibold text-slate-500 hover:text-slate-800 transition-colors px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50"
            >
              API Status
            </a>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-10">
        {!currentScan && (
          <div className="space-y-12">
            {/* Hero Section */}
            <div className="text-center max-w-3xl mx-auto space-y-4">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-50 border border-indigo-100 text-indigo-700 text-xs font-semibold">
                <Sparkles className="h-3.5 w-3.5" />
                <span>Passive AI Audit for Websites and Git Repositories</span>
              </div>
              <h1 className="text-4xl md:text-5xl font-black text-slate-900 tracking-tight leading-tight">
                Ship apps that are secure, fast, and look hand-crafted.
              </h1>
              <p className="text-sm md:text-base text-slate-600 max-w-2xl mx-auto leading-relaxed">
                Vibe-coding with AI produces working demos quickly—often leaving exposed API keys, missing rate limits, purple gradient cliches, chatbot leftovers, and crash risks. Get a senior-level audit before launch.
              </p>
            </div>

            {/* Scan Form */}
            <ScanForm onScanStarted={handleScanStarted} />

            {/* Feature Cards Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-6">
              <div className="rounded-2xl bg-white border border-slate-200/80 p-6 shadow-sm">
                <div className="h-10 w-10 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center mb-4">
                  <Shield className="h-5 w-5" />
                </div>
                <h4 className="text-sm font-bold text-slate-900">Passive & SSRF Safe</h4>
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                  Passive checks only. Never executes target code, never sends fuzzing or brute-force traffic. Strict validation blocks private subnets and metadata IPs.
                </p>
              </div>

              <div className="rounded-2xl bg-white border border-slate-200/80 p-6 shadow-sm">
                <div className="h-10 w-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-4">
                  <Layers className="h-5 w-5" />
                </div>
                <h4 className="text-sm font-bold text-slate-900">9-Category Slop Score</h4>
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                  Transparent 0 to 100 score across Security, Reliability, Cost Exposure, Legal, UI, Copy, Code, Waste, and Hygiene, weighted by architectural severity.
                </p>
              </div>

              <div className="rounded-2xl bg-white border border-slate-200/80 p-6 shadow-sm">
                <div className="h-10 w-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-4">
                  <Terminal className="h-5 w-5" />
                </div>
                <h4 className="text-sm font-bold text-slate-900">Senior-Level Remediation</h4>
                <p className="text-xs text-slate-500 mt-1 leading-relaxed">
                  Each finding maps to an actionable fix template with exact code snippets, configuration rules, effort estimates, and pre-launch compliance checklists.
                </p>
              </div>
            </div>
          </div>
        )}

        {currentScan && (currentScan.status === "queued" || currentScan.status === "fetching" || currentScan.status === "analyzing" || currentScan.status === "scoring" || currentScan.status === "failed") && (
          <div className="py-8">
            <ScanProgress
              scan={currentScan}
              onUpdate={handleScanUpdated}
              onFinished={handleScanFinished}
            />
          </div>
        )}

        {currentScan && currentScan.status === "done" && (
          <ReportView scan={currentScan} onReset={handleReset} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-8 mt-auto">
        <div className="max-w-6xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-800">AI Slop Analyzer</span>
            <span>&bull;</span>
            <span>Measures slop signals and risk, not authorship.</span>
          </div>

          <div className="flex items-center gap-6">
            <a href="https://namethatui.com/" target="_blank" rel="noopener noreferrer" className="hover:text-indigo-600 transition-colors">
              Name That UI
            </a>
            <a href="https://github.com/donnemartin/system-design-primer" target="_blank" rel="noopener noreferrer" className="hover:text-indigo-600 transition-colors">
              System Design Primer
            </a>
            <a href="https://github.com/OWASP/CheatSheetSeries" target="_blank" rel="noopener noreferrer" className="hover:text-indigo-600 transition-colors">
              OWASP Cheat Sheets
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}

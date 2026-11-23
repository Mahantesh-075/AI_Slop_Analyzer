"use client";

import React, { useEffect } from "react";
import { Loader2, CheckCircle2, Clock, AlertCircle } from "lucide-react";
import { fetchScanStatus, ScanDetails } from "../lib/api";

interface ScanProgressProps {
  scan: ScanDetails;
  onUpdate: (updatedScan: ScanDetails) => void;
  onFinished: (finishedScan: ScanDetails) => void;
}

const STEPS = [
  { key: "queued", label: "Queued", desc: "Waiting for worker allocation" },
  { key: "fetching", label: "Fetching", desc: "Passive crawler / sandbox clone" },
  { key: "analyzing", label: "Analyzing", desc: "Running AST, UI, and security rules" },
  { key: "scoring", label: "Scoring", desc: "Calculating category weights and score" },
  { key: "done", label: "Complete", desc: "Report generated" },
];

export function ScanProgress({ scan, onUpdate, onFinished }: ScanProgressProps) {
  useEffect(() => {
    if (scan.status === "done" || scan.status === "failed") {
      return;
    }

    const interval = setInterval(async () => {
      try {
        const latest = await fetchScanStatus(scan.id);
        onUpdate(latest);
        if (latest.status === "done" || latest.status === "failed") {
          clearInterval(interval);
          onFinished(latest);
        }
      } catch (err) {
        console.error("Polling error:", err);
      }
    }, 1500);

    return () => clearInterval(interval);
  }, [scan.id, scan.status]);

  const currentStepIndex = STEPS.findIndex((s) => s.key === scan.status);
  const activeIndex = currentStepIndex >= 0 ? currentStepIndex : 2;

  return (
    <div className="w-full max-w-2xl mx-auto bg-white rounded-2xl shadow-xl border border-slate-200/80 p-8">
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center h-12 w-12 rounded-full bg-indigo-50 text-indigo-600 mb-3">
          {scan.status === "failed" ? (
            <AlertCircle className="h-6 w-6 text-red-600" />
          ) : (
            <Loader2 className="h-6 w-6 animate-spin" />
          )}
        </div>
        <h3 className="text-lg font-bold text-slate-900">
          {scan.status === "failed" ? "Scan Failed" : "Analyzing Target in Sandboxed Runner"}
        </h3>
        <p className="text-xs text-slate-500 mt-1 font-mono break-all max-w-md mx-auto">
          {scan.target}
        </p>
      </div>

      {scan.status === "failed" ? (
        <div className="rounded-xl bg-red-50 p-4 border border-red-200 text-red-800 text-xs">
          <p className="font-semibold">Execution Failure:</p>
          <p className="mt-1">{scan.error_message || "An unexpected error occurred during scan execution."}</p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Progress Stepper */}
          <div className="grid grid-cols-5 gap-2">
            {STEPS.map((step, idx) => {
              const isPast = idx < activeIndex;
              const isCurrent = idx === activeIndex;

              return (
                <div key={step.key} className="text-center">
                  <div
                    className={`h-2 rounded-full mb-2 transition-all duration-500 ${
                      isPast
                        ? "bg-emerald-500"
                        : isCurrent
                        ? "bg-indigo-600 animate-pulse"
                        : "bg-slate-200"
                    }`}
                  />
                  <span
                    className={`block text-[11px] font-semibold ${
                      isPast
                        ? "text-emerald-700"
                        : isCurrent
                        ? "text-indigo-600"
                        : "text-slate-400"
                    }`}
                  >
                    {step.label}
                  </span>
                </div>
              );
            })}
          </div>

          {/* Status Message */}
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 flex items-center justify-between text-xs text-slate-600">
            <span className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-slate-400" />
              <span>Scope analyzed: <strong className="text-slate-800">{scan.pages_analyzed}</strong> pages / files</span>
            </span>
            <span className="font-mono text-indigo-600 font-semibold uppercase tracking-wider text-[11px]">
              Status: {scan.status}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

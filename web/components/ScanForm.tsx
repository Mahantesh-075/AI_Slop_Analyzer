"use client";

import React, { useState } from "react";
import { Globe, GitBranch, ShieldCheck, AlertTriangle, ArrowRight, Sparkles } from "lucide-react";
import { submitScan, ScanDetails } from "../lib/api";

interface ScanFormProps {
  onScanStarted: (scan: ScanDetails) => void;
}

export function ScanForm({ onScanStarted }: ScanFormProps) {
  const [targetType, setTargetType] = useState<"url" | "repo">("url");
  const [target, setTarget] = useState("");
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleScan(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!consent) {
      setError("Consent confirmation required: You must confirm that you own this project or have authorized permission to scan it.");
      return;
    }

    if (!target.trim()) {
      setError("Please enter a valid URL or Git repository target.");
      return;
    }

    try {
      setLoading(true);
      const scan = await submitScan({
        target: target.trim(),
        target_type: targetType,
        consent: true,
      });
      onScanStarted(scan);
    } catch (err: any) {
      setError(err.message || "Failed to initiate scan");
    } finally {
      setLoading(false);
    }
  }

  function applyPreset(presetTarget: string, presetType: "url" | "repo") {
    setTarget(presetTarget);
    setTargetType(presetType);
    setConsent(true);
    setError(null);
  }

  return (
    <div className="w-full max-w-2xl mx-auto bg-white rounded-2xl shadow-xl border border-slate-200/80 p-8">
      <div className="flex items-center justify-between border-b border-slate-100 pb-5 mb-6">
        <div>
          <h2 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-indigo-600" />
            Audit Project for AI Slop & Risk
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Passive inspection of public web apps, DOM, CSS, API keys, and Git repositories.
          </p>
        </div>

        {/* Type Toggle */}
        <div className="flex bg-slate-100 p-1 rounded-xl">
          <button
            type="button"
            onClick={() => setTargetType("url")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              targetType === "url"
                ? "bg-white text-indigo-600 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <Globe className="h-3.5 w-3.5" />
            Website URL
          </button>
          <button
            type="button"
            onClick={() => setTargetType("repo")}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
              targetType === "repo"
                ? "bg-white text-indigo-600 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            <GitBranch className="h-3.5 w-3.5" />
            Git Repo
          </button>
        </div>
      </div>

      <form onSubmit={handleScan} className="space-y-5">
        {error && (
          <div className="flex items-start gap-3 rounded-xl bg-red-50 p-4 border border-red-200 text-red-800 text-xs">
            <AlertTriangle className="h-4 w-4 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <span className="font-semibold">Scan Error: </span>
              {error}
            </div>
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5">
            {targetType === "url" ? "Public Website URL (HTTPS only)" : "Public Git Repository URL or Clone Target"}
          </label>
          <div className="relative">
            <input
              type="text"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              placeholder={
                targetType === "url"
                  ? "https://your-cool-app.vercel.app"
                  : "https://github.com/username/project.git"
              }
              className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              required
            />
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            {targetType === "url"
              ? "Crawls up to 30 same-origin pages passively. Never sends exploit payloads or fuzzing traffic."
              : "Cloned read-only in an isolated temporary sandbox (≤ 500 MB limit). Never executes target code."}
          </p>
        </div>

        {/* Mandatory Consent Box (Hard Constraint 6) */}
        <div className="rounded-xl bg-slate-50 border border-slate-200 p-4">
          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
              required
            />
            <div className="text-xs">
              <span className="font-semibold text-slate-800">
                I own this project or have authorized permission to scan it.
              </span>
              <p className="text-slate-500 mt-0.5">
                Required for passive security auditing. Scan consent is recorded with the audit timestamp.
              </p>
            </div>
          </label>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          disabled={loading}
          className="w-full flex items-center justify-center gap-2 rounded-xl bg-indigo-600 py-3.5 px-6 text-sm font-semibold text-white shadow-md hover:bg-indigo-700 active:bg-indigo-800 disabled:opacity-50 transition-all"
        >
          {loading ? (
            <span>Initiating Passive Audit...</span>
          ) : (
            <>
              <span>Analyze for AI Slop & Security Risks</span>
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>

      {/* Preset Demo Buttons for Beginners */}
      <div className="mt-6 pt-5 border-t border-slate-100">
        <p className="text-xs font-semibold text-slate-600 mb-2.5">
          Quick Test Demos (Try pre-configured fixtures):
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => applyPreset("https://bad-vibe-demo.com", "url")}
            className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 transition-colors"
          >
            🔥 Demo Bad Site (Vulnerabilities & Slop)
          </button>
          <button
            type="button"
            onClick={() => applyPreset("fixtures/bad_repo", "repo")}
            className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-1.5 text-xs font-medium text-amber-700 hover:bg-amber-100 transition-colors"
          >
            📦 Demo Bad Repo (Waste & Secrets)
          </button>
          <button
            type="button"
            onClick={() => applyPreset("fixtures/human_sample", "repo")}
            className="rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-medium text-emerald-700 hover:bg-emerald-100 transition-colors"
          >
            ✨ Demo Clean Human Project (Clean Band)
          </button>
        </div>
      </div>
    </div>
  );
}

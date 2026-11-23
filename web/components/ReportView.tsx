"use client";

import React, { useState, useEffect } from "react";
import {
  Download,
  AlertTriangle,
  Shield,
  Layers,
  FileText,
  RotateCcw,
  CheckCircle2,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  Flame,
  FileCode,
  Sparkles,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import { ScanDetails, FindingItem, fetchFindings, getReportDownloadUrl } from "../lib/api";
import { DisputeModal } from "./DisputeModal";
import { ChecklistTab } from "./ChecklistTab";
import { EducationalResources } from "./EducationalResources";

interface ReportViewProps {
  scan: ScanDetails;
  onReset: () => void;
}

export function ReportView({ scan, onReset }: ReportViewProps) {
  const [activeTab, setActiveTab] = useState<"findings" | "markdown" | "checklist" | "learning">("findings");
  const [findings, setFindings] = useState<FindingItem[]>([]);
  const [loadingFindings, setLoadingFindings] = useState(true);
  const [markdownContent, setMarkdownContent] = useState<string>("");
  const [selectedDisputeFinding, setSelectedDisputeFinding] = useState<FindingItem | null>(null);
  const [expandedFindings, setExpandedFindings] = useState<Record<string, boolean>>({});

  useEffect(() => {
    async function loadData() {
      try {
        setLoadingFindings(true);
        const [items, reportRes] = await Promise.all([
          fetchFindings(scan.id),
          fetch(getReportDownloadUrl(scan.id)).then((r) => r.text()),
        ]);
        setFindings(items);
        setMarkdownContent(reportRes);
      } catch (err) {
        console.error("Failed to load report data:", err);
      } finally {
        setLoadingFindings(false);
      }
    }
    loadData();
  }, [scan.id]);

  function toggleExpand(id: string) {
    setExpandedFindings((prev) => ({ ...prev, [id]: !prev[id] }));
  }

  function handleDisputed(findingId: string) {
    setFindings((prev) =>
      prev.map((f) => (f.id === findingId ? { ...f, is_disputed: true } : f))
    );
  }

  const score = scan.score ?? 0;
  const band = scan.band || "Clean";
  const confidence = scan.confidence || "High";

  const bandColors = {
    Clean: { bg: "bg-emerald-50 text-emerald-800 border-emerald-300", badge: "bg-emerald-500 text-white" },
    "Light slop": { bg: "bg-amber-50 text-amber-800 border-amber-300", badge: "bg-amber-500 text-white" },
    "Heavy slop": { bg: "bg-orange-50 text-orange-800 border-orange-300", badge: "bg-orange-500 text-white" },
    "Pure slop": { bg: "bg-rose-50 text-rose-800 border-rose-300", badge: "bg-rose-600 text-white" },
  }[band] || { bg: "bg-slate-50 text-slate-800 border-slate-300", badge: "bg-slate-600 text-white" };

  const criticalAndHigh = findings.filter((f) => f.severity === "critical" || f.severity === "high");
  const mediumAndLow = findings.filter((f) => f.severity === "medium" || f.severity === "low");

  return (
    <div className="w-full max-w-5xl mx-auto space-y-6">
      {/* Top Banner / Slop Score Card */}
      <div className={`rounded-2xl p-6 md:p-8 border shadow-lg transition-all ${bandColors.bg}`}>
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center gap-2.5">
              <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${bandColors.badge}`}>
                {band}
              </span>
              <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-white/70 border border-current text-slate-700">
                Audit Confidence: {confidence}
              </span>
            </div>
            <h2 className="text-2xl font-extrabold tracking-tight text-slate-900">
              AI Slop Audit Score
            </h2>
            <p className="text-xs text-slate-600 max-w-xl">
              Target: <code className="font-mono bg-white/80 px-2 py-0.5 rounded border border-slate-200">{scan.target}</code> ({scan.pages_analyzed} pages/files scanned).
            </p>
            <p className="text-[11px] text-slate-500 italic">
              *Notice: This score measures slop signals, architectural risk, and quality defects—not authorship.
            </p>
          </div>

          <div className="flex items-center gap-6 self-stretch md:self-auto justify-between md:justify-end border-t md:border-t-0 pt-4 md:pt-0 border-current/20">
            <div className="text-center">
              <span className="text-5xl md:text-6xl font-black tracking-tight text-slate-900">
                {Math.round(score)}
              </span>
              <span className="text-sm font-bold text-slate-500 block">/ 100</span>
            </div>

            <div className="flex flex-col gap-2">
              <a
                href={getReportDownloadUrl(scan.id)}
                download
                className="flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-bold text-white shadow hover:bg-black transition-all"
              >
                <Download className="h-4 w-4" />
                <span>Download Report.md</span>
              </a>
              <button
                type="button"
                onClick={onReset}
                className="flex items-center justify-center gap-2 rounded-xl bg-white px-4 py-2 text-xs font-semibold text-slate-700 border border-slate-300 hover:bg-slate-100 transition-all"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span>New Scan</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-200 gap-2 overflow-x-auto pb-px">
        <button
          onClick={() => setActiveTab("findings")}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 whitespace-nowrap transition-all ${
            activeTab === "findings"
              ? "border-indigo-600 text-indigo-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <Layers className="h-4 w-4" />
          <span>Findings & Fixes ({findings.length})</span>
        </button>

        <button
          onClick={() => setActiveTab("markdown")}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 whitespace-nowrap transition-all ${
            activeTab === "markdown"
              ? "border-indigo-600 text-indigo-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <FileText className="h-4 w-4" />
          <span>Markdown Report Preview</span>
        </button>

        <button
          onClick={() => setActiveTab("checklist")}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 whitespace-nowrap transition-all ${
            activeTab === "checklist"
              ? "border-indigo-600 text-indigo-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <Shield className="h-4 w-4" />
          <span>36-Point Pre-Launch Checklist</span>
        </button>

        <button
          onClick={() => setActiveTab("learning")}
          className={`flex items-center gap-2 py-3 px-4 text-xs font-bold border-b-2 whitespace-nowrap transition-all ${
            activeTab === "learning"
              ? "border-indigo-600 text-indigo-600"
              : "border-transparent text-slate-500 hover:text-slate-800"
          }`}
        >
          <Sparkles className="h-4 w-4" />
          <span>Name That UI & Learning Center</span>
        </button>
      </div>

      {/* Tab 1: Findings and Recommendations */}
      {activeTab === "findings" && (
        <div className="space-y-6">
          {/* Critical & High Findings */}
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
              <AlertTriangle className="h-4 w-4 text-rose-600" />
              Critical & High Priority Findings ({criticalAndHigh.length})
            </h3>

            {criticalAndHigh.length === 0 ? (
              <div className="rounded-xl bg-white border border-slate-200 p-6 text-center text-xs text-slate-500">
                <CheckCircle2 className="h-8 w-8 text-emerald-500 mx-auto mb-2" />
                No critical or high severity vulnerabilities detected!
              </div>
            ) : (
              <div className="space-y-3">
                {criticalAndHigh.map((f) => (
                  <div
                    key={f.id}
                    className="rounded-xl bg-white border border-slate-200 p-5 shadow-sm space-y-3"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                              f.severity === "critical"
                                ? "bg-rose-100 text-rose-800"
                                : "bg-amber-100 text-amber-800"
                            }`}
                          >
                            {f.severity}
                          </span>
                          <span className="font-mono text-xs text-slate-400">[{f.rule_id}]</span>
                          <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-600 capitalize">
                            {f.category}
                          </span>
                        </div>
                        <h4 className="text-sm font-bold text-slate-900">{f.title || f.rule_id}</h4>
                        <p className="text-xs text-slate-500 font-mono">Location: {f.location}</p>
                      </div>

                      <div className="flex items-center gap-2">
                        {(f.disputed || f.is_disputed) ? (
                          <span className="text-[11px] font-semibold text-amber-600 bg-amber-50 px-2 py-1 rounded border border-amber-200">
                            Disputed (Under Review)
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setSelectedDisputeFinding(f)}
                            className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-colors"
                          >
                            Dispute FP
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-700">
                      <span className="font-semibold text-slate-900 block mb-1">Evidence (Secrets Redacted):</span>
                      <code className="font-mono text-[11px] text-slate-800 break-all">{f.evidence}</code>
                    </div>

                    {f.why_it_matters && (
                      <p className="text-xs text-slate-600">
                        <strong className="text-slate-800">Why it matters: </strong>
                        {f.why_it_matters}
                      </p>
                    )}

                    {f.suggested_fix && (
                      <div className="rounded-lg bg-indigo-50/60 border border-indigo-100 p-3 text-xs text-indigo-900">
                        <strong className="text-indigo-950 block mb-1">Senior-Level Fix:</strong>
                        <p>{f.suggested_fix}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Medium & Low Findings Table */}
          {mediumAndLow.length > 0 && (
            <div>
              <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
                <FileCode className="h-4 w-4 text-indigo-600" />
                Medium & Low Priority Findings ({mediumAndLow.length})
              </h3>
              <div className="rounded-xl bg-white border border-slate-200 overflow-hidden shadow-sm">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-700 border-b border-slate-200 font-semibold">
                    <tr>
                      <th className="py-2.5 px-4">ID</th>
                      <th className="py-2.5 px-4">Title</th>
                      <th className="py-2.5 px-4">Severity</th>
                      <th className="py-2.5 px-4">Category</th>
                      <th className="py-2.5 px-4">Location</th>
                      <th className="py-2.5 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 text-slate-600">
                    {mediumAndLow.map((m) => (
                      <tr key={m.id} className="hover:bg-slate-50/60 transition-colors">
                        <td className="py-2.5 px-4 font-mono text-[11px] font-semibold text-slate-800">{m.rule_id}</td>
                        <td className="py-2.5 px-4 font-medium text-slate-900">{m.title || m.rule_id}</td>
                        <td className="py-2.5 px-4">
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
                              m.severity === "medium"
                                ? "bg-amber-100 text-amber-800"
                                : "bg-slate-100 text-slate-700"
                            }`}
                          >
                            {m.severity}
                          </span>
                        </td>
                        <td className="py-2.5 px-4 capitalize">{m.category}</td>
                        <td className="py-2.5 px-4 font-mono text-[11px] truncate max-w-[200px]" title={m.location}>
                          {m.location}
                        </td>
                        <td className="py-2.5 px-4 text-right">
                          <button
                            type="button"
                            onClick={() => setSelectedDisputeFinding(m)}
                            className="text-[11px] text-slate-500 hover:text-indigo-600"
                          >
                            Dispute
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Markdown Report Preview */}
      {activeTab === "markdown" && (
        <div className="rounded-2xl bg-white border border-slate-200 p-6 md:p-8 shadow-sm">
          <div className="flex items-center justify-between pb-4 mb-4 border-b border-slate-100">
            <h3 className="text-sm font-bold text-slate-900">Generated Markdown Report</h3>
            <a
              href={getReportDownloadUrl(scan.id)}
              download
              className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Download .md</span>
            </a>
          </div>
          <div className="prose prose-slate max-w-none text-xs leading-relaxed overflow-x-auto">
            <ReactMarkdown>{markdownContent}</ReactMarkdown>
          </div>
        </div>
      )}

      {/* Tab 3: Pre-Launch Checklist */}
      {activeTab === "checklist" && <ChecklistTab />}

      {/* Tab 4: Name That UI & Learning Center */}
      {activeTab === "learning" && <EducationalResources />}

      {/* Dispute Modal */}
      {selectedDisputeFinding && (
        <DisputeModal
          findingId={selectedDisputeFinding.id}
          findingTitle={selectedDisputeFinding.title || selectedDisputeFinding.rule_id}
          isOpen={true}
          onClose={() => setSelectedDisputeFinding(null)}
          onDisputed={handleDisputed}
        />
      )}
    </div>
  );
}

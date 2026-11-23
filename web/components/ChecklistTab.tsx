"use client";

import React, { useState } from "react";
import { CheckSquare, Square, ShieldCheck, AlertCircle } from "lucide-react";

interface ChecklistItem {
  id: number;
  title: string;
  category: string;
  description: string;
}

const DEFAULT_CHECKLIST: ChecklistItem[] = [
  { id: 1, title: "Add a privacy policy", category: "Legal", description: "Explain what data is collected, how it is used, and who it is shared with." },
  { id: 2, title: "Add terms of service", category: "Legal", description: "Establish clear acceptable use rules, billing policies, and disclaimers." },
  { id: 3, title: "Add a cookie banner", category: "Legal", description: "Provide explicit cookie consent mechanism before firing non-essential trackers." },
  { id: 4, title: "Add unsubscribe option to marketing emails", category: "Legal", description: "Include one-click unsubscribe links in compliance with CAN-SPAM / GDPR." },
  { id: 5, title: "Set data retention limits", category: "Reliability", description: "Define and enforce automatic purge schedules for inactive user data and logs." },
  { id: 6, title: "Fix colour contrast", category: "UI", description: "Ensure all foreground text satisfies WCAG AA contrast ratio of at least 4.5:1." },
  { id: 7, title: "Remove fake countdown timers", category: "Legal", description: "Eliminate artificial urgency counters that reset on page refresh (FTC dark pattern violation)." },
  { id: 8, title: "Add alt text to images", category: "UI", description: "Provide descriptive alt attributes for informational images for screen readers." },
  { id: 9, title: "Enable keyboard navigation", category: "UI", description: "Ensure interactive elements have visible focus rings and logical tab ordering." },
  { id: 10, title: "Don't use customer logos without permission", category: "Legal", description: "Verify trademark rights and obtain explicit written consent before displaying company logos." },
  { id: 11, title: "Verify image, font, and code licenses", category: "Hygiene", description: "Audit commercial rights for third-party fonts, stock photos, and GPL-licensed dependencies." },
  { id: 12, title: "Enable data access and deletion requests", category: "Legal", description: "Provide a working account deletion flow that cascades and removes all personal records." },
  { id: 13, title: "Remove dark patterns", category: "UI", description: "Eliminate pre-checked add-on checkboxes, disguised ads, and confusing double negatives." },
  { id: 14, title: "Label AI generated content", category: "Copy", description: "Disclose AI-synthesized imagery, automated responses, and summaries transparently." },
  { id: 15, title: "Add checkbox to accept privacy policy & terms of service", category: "Legal", description: "Record affirmative, unbundled agreement during user signup." },
  { id: 16, title: "Add a refund policy", category: "Legal", description: "Publish clear, upfront return and refund conditions for paid features and subscriptions." },
  { id: 17, title: "Make subscriptions easy to cancel", category: "Legal", description: "Provide a self-service cancellation button matching FTC click-to-cancel mandates." },
  { id: 18, title: "Stop collecting unnecessary data", category: "Security", description: "Apply data minimization: omit requesting phone numbers or birthdates unless strictly required." },
  { id: 19, title: "Remove fake reviews and fabricated quotes", category: "Legal", description: "Eliminate mock testimonials and stock-photo avatar quotes." },
  { id: 20, title: "Remove unsupported claims", category: "Legal", description: "Ground all performance, security, and uptime statements in demonstrable benchmarks." },
  { id: 21, title: "Obtain parental consent before collecting children's data", category: "Legal", description: "Enforce COPPA verification if your platform is reachable by minors under 13." },
  { id: 22, title: "Record acceptance of terms", category: "Legal", description: "Persist user ID, timestamp, and terms version in audit logs upon consent." },
  { id: 23, title: "Check open source licence obligations", category: "Hygiene", description: "Include copyright notices and attribution statements for MIT/Apache/BSD dependencies." },
  { id: 24, title: "Add separate marketing consent", category: "Legal", description: "Do not bundle promotional newsletters into mandatory transactional terms agreement." },
  { id: 25, title: "Remove false SOC 2 claims", category: "Security", description: "Never display SOC 2 or HIPAA compliance badges unless an accredited audit report is held." },
  { id: 26, title: "Check DMCA registration requirements", category: "Legal", description: "Register a designated copyright agent with the U.S. Copyright Office to claim safe harbor." },
  { id: 27, title: "Prevent unauthorized AI training on user data", category: "Security", description: "Ensure terms specify whether user uploads or prompts are fed into model fine-tuning." },
  { id: 28, title: "Disclose auto-renewals clearly", category: "Legal", description: "State renewal cadence, billing amounts, and notice timelines prior to initial checkout." },
  { id: 29, title: "Audit third-party SDKs, analytics, and trackings", category: "Security", description: "Review network payloads from tracking scripts for accidental leakage of user PII." },
  { id: 30, title: "Setup data processing agreements (DPAs)", category: "Legal", description: "Execute standard contractual clauses with cloud hosts, database providers, and AI APIs." },
  { id: 31, title: "Block trackers until users consent", category: "Security", description: "Gate Google Analytics and advertising beacons behind explicit user acceptance." },
  { id: 32, title: "Publish subprocessor list", category: "Legal", description: "Disclose the list of cloud vendors (e.g. AWS, Supabase, OpenAI, Resend) processing customer records." },
  { id: 33, title: "State realistic uptime commitments", category: "Reliability", description: "Avoid promising 99.99% availability without redundant infrastructure and disaster recovery." },
  { id: 34, title: "Remove hidden fees", category: "Legal", description: "Display the total price including processing charges before payment confirmation." },
  { id: 35, title: "Add business contact details", category: "Legal", description: "Provide a genuine contact email, company address, and legal entity details in the footer." },
  { id: 36, title: "Conduct systematic verification (zero defect discipline)", category: "Security", description: "Verify all endpoints, environment secrets, and error handling before public launch." },
];

export function ChecklistTab() {
  const [checkedItems, setCheckedItems] = useState<Record<number, boolean>>({});

  function toggleItem(id: number) {
    setCheckedItems((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  }

  const completedCount = Object.values(checkedItems).filter(Boolean).length;
  const progressPercent = Math.round((completedCount / DEFAULT_CHECKLIST.length) * 100);

  return (
    <div className="space-y-6">
      <div className="rounded-xl bg-indigo-50 border border-indigo-100 p-5 flex items-center justify-between">
        <div>
          <h4 className="text-sm font-bold text-indigo-950 flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-indigo-600" />
            36-Point Vibe-Coding Compliance Checklist
          </h4>
          <p className="text-xs text-indigo-800/80 mt-1">
            "My vibe coded app doesn't want to be in trouble": Pre-launch legal, accessibility, and security audit.
          </p>
        </div>
        <div className="text-right">
          <span className="text-2xl font-extrabold text-indigo-600">{progressPercent}%</span>
          <p className="text-[11px] text-indigo-700 font-medium">
            {completedCount} of {DEFAULT_CHECKLIST.length} completed
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {DEFAULT_CHECKLIST.map((item) => {
          const isDone = !!checkedItems[item.id];
          return (
            <div
              key={item.id}
              onClick={() => toggleItem(item.id)}
              className={`p-3.5 rounded-xl border transition-all cursor-pointer flex items-start gap-3 select-none ${
                isDone
                  ? "bg-emerald-50/50 border-emerald-200 text-slate-800"
                  : "bg-white border-slate-200 hover:border-slate-300 text-slate-700"
              }`}
            >
              <button
                type="button"
                className="mt-0.5 flex-shrink-0 text-slate-400 focus:outline-none"
              >
                {isDone ? (
                  <CheckSquare className="h-5 w-5 text-emerald-600" />
                ) : (
                  <Square className="h-5 w-5 hover:text-slate-600" />
                )}
              </button>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <span className={`text-xs font-semibold ${isDone ? "line-through text-emerald-900" : "text-slate-900"}`}>
                    {item.id}. {item.title}
                  </span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 font-medium text-slate-600">
                    {item.category}
                  </span>
                </div>
                <p className="text-[11px] text-slate-500 mt-0.5">{item.description}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

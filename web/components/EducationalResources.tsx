"use client";

import React from "react";
import { BookOpen, ExternalLink, Layout, Code2, ShieldAlert, Cpu } from "lucide-react";

export function EducationalResources() {
  const uiElements = [
    { name: "Bento Grid", desc: "Asymmetric multi-column card layout showcasing features with diverse cell proportions." },
    { name: "Combobox / Autocomplete", desc: "Input paired with a dynamic dropdown filter list for fast keyboard selection." },
    { name: "Drawer / Sheet", desc: "Slide-over panel anchored to the viewport edge for secondary tasks without route changes." },
    { name: "KPI / Metric Card", desc: "Prominent stat display featuring label, formatted number, and trend indicators." },
    { name: "Skeleton Loader", desc: "Wireframe placeholder mimicking content shape to prevent layout shifts (CLS)." },
    { name: "Toast / Notification", desc: "Transient, non-modal status popup confirming asynchronous actions." },
    { name: "Stepper / Wizard", desc: "Multi-stage progress tracker guiding users through ordered workflows." },
    { name: "Marquee", desc: "Smooth horizontal ticker display for client logos or customer testimonials." },
  ];

  const githubRepos = [
    {
      name: "donnemartin/system-design-primer",
      desc: "Comprehensive open-source guide to designing scalable, production-grade distributed architectures.",
      category: "Architecture",
      url: "https://github.com/donnemartin/system-design-primer",
    },
    {
      name: "OWASP/CheatSheetSeries",
      desc: "Actionable engineering recipes for password storage, authentication, input validation, and CSP.",
      category: "Security",
      url: "https://github.com/OWASP/CheatSheetSeries",
    },
    {
      name: "kamranahmedse/developer-roadmap",
      desc: "Community-driven visual roadmaps and study guides for modern full-stack web development.",
      category: "Learning",
      url: "https://github.com/kamranahmedse/developer-roadmap",
    },
    {
      name: "ashishps1/awesome-low-level-design",
      desc: "Real-world code examples of SOLID principles, design patterns, and clean component structures.",
      category: "Code Quality",
      url: "https://github.com/ashishps1/awesome-low-level-design",
    },
  ];

  return (
    <div className="space-y-8">
      {/* Name That UI Feature Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-slate-900 to-indigo-950 p-6 text-white shadow-lg border border-indigo-900/50">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-indigo-500/20 px-3 py-1 text-xs font-semibold text-indigo-300 border border-indigo-500/30 mb-3">
              <Layout className="h-3.5 w-3.5" />
              <span>Recommended UI Directory</span>
            </div>
            <h3 className="text-xl font-bold tracking-tight">Name That UI Directory</h3>
            <p className="mt-1 text-sm text-slate-300 max-w-xl">
              Know what UI element you want to build but don't know the exact name? Discover standard, accessible component terms to stop asking AI for vague generic layouts.
            </p>
          </div>
          <a
            href="https://namethatui.com/"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-xs font-bold text-white shadow-md hover:bg-indigo-500 transition-all flex-shrink-0"
          >
            <span>Explore NameThatUI.com</span>
            <ExternalLink className="h-4 w-4" />
          </a>
        </div>

        {/* UI Elements Quick Reference */}
        <div className="mt-6 pt-6 border-t border-indigo-900/40 grid grid-cols-2 md:grid-cols-4 gap-3">
          {uiElements.map((el) => (
            <div key={el.name} className="rounded-xl bg-white/5 p-3 border border-white/10">
              <h5 className="text-xs font-bold text-indigo-200">{el.name}</h5>
              <p className="text-[11px] text-slate-400 mt-1 leading-snug">{el.desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Curated GitHub Repositories */}
      <div>
        <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
          <BookOpen className="h-4 w-4 text-indigo-600" />
          Essential Engineering Repositories to Adopt
        </h4>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {githubRepos.map((repo) => (
            <a
              key={repo.name}
              href={repo.url}
              target="_blank"
              rel="noopener noreferrer"
              className="p-4 rounded-xl bg-white border border-slate-200 hover:border-indigo-300 hover:shadow-md transition-all group block"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-indigo-600 font-mono group-hover:underline">
                  {repo.name}
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 font-medium text-slate-600">
                  {repo.category}
                </span>
              </div>
              <p className="text-xs text-slate-600 mt-2">{repo.desc}</p>
              <div className="mt-3 flex items-center gap-1 text-[11px] font-semibold text-slate-400 group-hover:text-indigo-600">
                <span>View on GitHub</span>
                <ExternalLink className="h-3 w-3" />
              </div>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
}

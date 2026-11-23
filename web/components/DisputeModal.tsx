"use client";

import React, { useState } from "react";
import { AlertCircle, CheckCircle2, X } from "lucide-react";
import { disputeFinding } from "../lib/api";

interface DisputeModalProps {
  findingId: string;
  findingTitle: string;
  isOpen: boolean;
  onClose: () => void;
  onDisputed: (findingId: string) => void;
}

export function DisputeModal({ findingId, findingTitle, isOpen, onClose, onDisputed }: DisputeModalProps) {
  const [reason, setReason] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  if (!isOpen) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!reason.trim()) {
      setError("Please provide a reason for disputing this finding.");
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);
      await disputeFinding(findingId, reason.trim());
      setSuccess(true);
      setTimeout(() => {
        onDisputed(findingId);
        onClose();
      }, 1200);
    } catch (err: any) {
      setError(err.message || "Failed to submit dispute");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm">
      <div className="relative w-full max-w-md rounded-xl bg-white p-6 shadow-2xl border border-slate-200">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-600"
        >
          <X className="h-5 w-5" />
        </button>

        <h3 className="text-lg font-bold text-slate-900">Dispute Finding</h3>
        <p className="mt-1 text-xs text-slate-500">
          Mark a false positive for: <span className="font-semibold text-slate-700">{findingTitle}</span>
        </p>

        {success ? (
          <div className="mt-6 flex items-center gap-3 rounded-lg bg-emerald-50 p-4 text-emerald-800 border border-emerald-200">
            <CheckCircle2 className="h-5 w-5 text-emerald-600 flex-shrink-0" />
            <p className="text-sm font-medium">Dispute submitted successfully! Thank you for the feedback.</p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-4 space-y-4">
            {error && (
              <div className="flex items-center gap-2 rounded-lg bg-red-50 p-3 text-xs text-red-700 border border-red-200">
                <AlertCircle className="h-4 w-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Reason / Clarification (e.g. public client token, false positive context)
              </label>
              <textarea
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Explain why this finding should not be flagged..."
                rows={3}
                className="w-full rounded-lg border border-slate-300 p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                required
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isSubmitting}
                className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {isSubmitting ? "Submitting..." : "Submit Dispute"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

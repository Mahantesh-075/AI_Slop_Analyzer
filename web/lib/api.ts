export interface ScanRequest {
  target: string;
  target_type: "url" | "repo";
  consent: boolean;
}

export interface CategoryScore {
  name: string;
  raw_points: number;
  max_points: number;
  sub_score: number;
  weight: number;
  weighted_score: number;
  finding_count: number;
}

export interface FindingItem {
  id: string;
  scan_id: string;
  rule_id: string;
  title?: string;
  category: string;
  severity: "critical" | "high" | "medium" | "low";
  location: string;
  evidence: string;
  why_it_matters?: string;
  suggested_fix?: string;
  fix_template_id?: string;
  disputed?: boolean;
  is_disputed?: boolean;
  dispute_reason?: string;
}

export interface ScanDetails {
  id: string;
  target: string;
  target_type: "url" | "repo";
  status: "queued" | "fetching" | "analyzing" | "scoring" | "done" | "failed";
  has_consent: boolean;
  score?: number;
  band?: "Clean" | "Light slop" | "Heavy slop" | "Pure slop";
  confidence?: "High" | "Medium" | "Low";
  pages_analyzed: number;
  total_pages: number;
  error_message?: string;
  created_at: string;
  completed_at?: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function submitScan(payload: ScanRequest): Promise<ScanDetails> {
  const res = await fetch(`${API_BASE}/api/scans`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Scan request failed with status ${res.status}`);
  }
  return res.json();
}

export async function fetchScan(scanId: string): Promise<ScanDetails> {
  const res = await fetch(`${API_BASE}/api/scans/${scanId}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch scan ${scanId}`);
  }
  return res.json();
}

export async function fetchScanStatus(scanId: string): Promise<ScanDetails> {
  const res = await fetch(`${API_BASE}/api/scans/${scanId}/status`);
  if (!res.ok) {
    throw new Error(`Failed to poll status for scan ${scanId}`);
  }
  return res.json();
}

export async function fetchFindings(scanId: string): Promise<FindingItem[]> {
  const res = await fetch(`${API_BASE}/api/scans/${scanId}/findings`);
  if (!res.ok) {
    throw new Error(`Failed to fetch findings for scan ${scanId}`);
  }
  return res.json();
}

export async function disputeFinding(findingId: string, reason: string): Promise<any> {
  const res = await fetch(`${API_BASE}/api/findings/${findingId}/dispute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ reason }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || "Dispute submission failed");
  }
  return res.json();
}

export function getReportDownloadUrl(scanId: string): string {
  return `${API_BASE}/api/scans/${scanId}/report.md`;
}

export async function fetchResources(): Promise<any> {
  const res = await fetch(`${API_BASE}/api/resources`);
  if (!res.ok) {
    return null;
  }
  return res.json();
}

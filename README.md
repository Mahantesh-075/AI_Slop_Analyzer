# AI Slop Analyzer

[![CI](https://github.com/Mahantesh-075/AI_Slop_Analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Mahantesh-075/AI_Slop_Analyzer/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Passive AI Slop and Risk Analyzer**: Evaluates public websites and Git repositories for machine-generated slop, security vulnerabilities, crash hazards, legal pitfalls, and waste, producing a senior-level actionable Markdown report.

---

## Important Notice on Authorship vs Risk
> [!NOTE]
> **The AI Slop Score measures slop signals, architectural risk, and quality defects—NOT authorship.**
> The analyzer does not claim to prove whether human or machine generated code or copy. It identifies low-effort, risky, unvetted patterns common in vibe-coded applications.

---

## Features & Capabilities

- **Passive Analysis Only**: Zero active exploit payloads, zero brute-force attempts, zero unauthorized mutations.
- **Strict SSRF & Private Network Protection**: Mandatory HTTPS enforcement, DNS resolution before fetch, and complete exclusion of RFC 1918, link-local, loopback, and cloud metadata (`169.254.169.254`).
- **Secret Redaction**: All tokens, API keys, and credentials in evidence and reports are automatically masked to the first 4 and last 2 characters (e.g. `sk_l***ab`).
- **Consent-Gated Scanning**: Mandatory affirmative user consent check (`"I own this project or have permission to scan it"`) stored with audit metadata.
- **Explainable 0–100 Scoring**: Weighted scoring across 9 categories traceable to rule evidence.
- **Developer Knowledge Base & "Name That UI"**: Integrated guidance linking to [Name That UI](https://namethatui.com/) to help developers identify standard UI components, plus curated GitHub repositories for system design and security.
- **36-Point Compliance Checklist**: Pre-launch survival guide ("My vibe coded app doesn't want to be in trouble") covering privacy policies, cookie banners, DMCA, rate limiting, and FTC dark pattern prevention.

---

## 9 Scoring Categories & Weights

| Category | Weight | Description |
|---|---|---|
| **Security** | 25% | Client secrets, missing headers, open storage, unhashed credentials |
| **Reliability & Crash Risk** | 20% | DB connection exhaustion, unhandled promises, missing error boundaries |
| **Cost & Abuse Exposure** | 10% | Unbounded loops calling paid APIs, missing OTP/SMS rate limits, bulk creates |
| **Legal & Store Readiness** | 10% | Missing privacy policy/ToS, dark patterns, fake claims, auto-renewals |
| **UI & Visual Slop** | 10% | Purple-to-blue gradients, emoji nav, low contrast, missing alt attributes |
| **Copy & Writing Slop** | 10% | AI buzzwords ("delve", "tapestry"), burstiness anomalies, chatbot leftovers |
| **Code & Hallucinations** | 10% | Non-existent packages/methods, deprecated APIs, empty catches |
| **Waste & Bloat** | 2.5% | Unused dependencies, duplicate libraries, stray debug logs |
| **Repo Hygiene** | 2.5% | Missing README/LICENSE/.gitignore, secrets in git commits |

### Score Bands
- **0 to 24 (Clean)**: Production-grade, thoughtful human craftsmanship.
- **25 to 49 (Light slop)**: Fixable in a day; minor styling or hygiene signals.
- **50 to 74 (Heavy slop)**: Multiple operational and security risks; not launch-ready.
- **75 to 100 (Pure slop)**: Demo-grade; requires architectural overhaul.

---

## 36-Point Vibe-Coding Compliance Checklist
Derived from real-world legal and security risks ("My vibe coded app doesn't want to be in trouble"):
1. Add a privacy policy
2. Add terms of service
3. Add a cookie banner
4. Add unsubscribe option to marketing emails
5. Set data retention limits
6. Fix colour contrast (WCAG AA)
7. Remove fake countdown timers
8. Add alt text to images
9. Enable keyboard navigation
10. Don't use customer logos without permission
11. Verify image, font, and code licenses
12. Enable data access and deletion requests
13. Remove dark patterns
14. Label AI generated content
15. Add checkbox to accept privacy policy & terms of service
16. Add a refund policy
17. Make subscriptions easy to cancel (FTC compliance)
18. Stop collecting unnecessary data (data minimization)
19. Remove fake reviews and fabricated quotes
20. Remove unsupported claims
21. Obtain parental consent for children's data
22. Record acceptance of terms with timestamps
23. Check open source licence obligations
24. Add separate marketing consent
25. Remove false SOC 2 / HIPAA claims
26. Check DMCA registration requirements
27. Prevent unauthorized AI training on user data
28. Disclose auto-renewals clearly
29. Audit third-party SDKs, analytics, and trackings
30. Setup data processing agreements (DPAs)
31. Block trackers until users consent
32. Publish subprocessor list
33. State realistic uptime commitments
34. Remove hidden fees
35. Add business contact details
36. Conduct systematic verification (zero defect discipline)

---

## Quick Setup (< 10 Steps)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Mahantesh-075/AI_Slop_Analyzer.git
   cd AI_Slop_Analyzer
   ```
2. **Copy environment variables:**
   ```bash
   cp .env.example .env
   ```
3. **Start services with Docker Compose:**
   ```bash
   docker compose up -d
   ```
4. **Alternatively, setup local Python environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Or .venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
5. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```
6. **Start FastAPI application:**
   ```bash
   uvicorn api.main:app --reload --port 8000
   ```
7. **Verify health endpoint:**
   ```bash
   curl http://localhost:8000/health
   ```
8. **Submit a test scan with consent:**
   ```bash
   curl -X POST http://localhost:8000/api/scans \
     -H "Content-Type: application/json" \
     -d '{"target": "https://example.com", "target_type": "url", "consent": true}'
   ```
9. **Run the test suite:**
   ```bash
   pytest -v --cov=engine --cov=api --cov=db
   ```

---

## How to Add a Rule
Rules are stored as data in `rules/<category>.yaml` (e.g. `rules/security.yaml`).
Each rule adheres to `rules/schema.py`:
```yaml
- id: "SEC-010"
  title: "Hardcoded API Key in Client Bundle"
  category: "security"
  severity: "critical"
  points: 15
  detector: "secret_regex"
  pattern: "sk_live_[0-9a-zA-Z]{24,}"
  evidence_template: "Detected active API key pattern at {location}"
  fix_template_id: "FIX-SEC-001"
  version: "1.0.0"
  enabled: true
  prd_section: "7.1"
```

## How to Dispute a Finding
Users can dispute findings directly from the report or via the API:
```http
POST /api/findings/{finding_id}/dispute
Content-Type: application/json

{
  "reason": "This is a public read-only publishable client key, not a server secret."
}
```

---

## GitHub Action & CI Quality Gate
You can enforce slop and risk quality thresholds in your GitHub Actions workflows using the included action:

```yaml
- name: Run AI Slop Analyzer Gate
  uses: ./
  with:
    target: '.'
    target-type: 'repo'
    max-slop-score: '25.0' # Fails build if score > 25 (Clean band)
    sarif-file: 'slop-report.sarif'

- name: Upload SARIF to GitHub Code Scanning
  uses: github/codeql-action/upload-sarif@v4
  if: success()
  with:
    sarif_file: 'slop-report.sarif'
```

Alternatively, run the standalone CLI locally:
```bash
python cli.py --target . --max-score 25.0 --sarif-file slop-report.sarif
```

---

## SARIF 2.1.0 Export
Findings are available in standard OASIS SARIF 2.1.0 format for GitHub Code Scanning and IDE linters:
```http
GET /api/scans/{scan_id}/sarif
```

---

## Progress & Roadmap

- [x] **Phase 1: Project scaffold, Docker compose, config loading, database models and migrations, health endpoint, consent-gated scan creation endpoint, SSRF validator with unit tests.**
- [x] **Phase 2: URL fetcher and crawler (<=30 pages), robots.txt checker, security rule pack and fix templates, rule evaluator, PRD Section 8 scorer, 11-section Markdown report generator, and end-to-end golden-file test on bad fixture site.**
- [x] **Phase 3: Isolated Git repo cloner (<= 500 MB), dependency manifest parsing, waste & bloat detector, repo hygiene checker, Semgrep/Gitleaks/OSV-Scanner subprocess adapters with 'not available' fallbacks, and end-to-end tests on bad fixture repo.**
- [x] **Phase 4: Copy rules (AI vocab, em dash rate, chatbot leftovers, placeholder text, burstiness CV), UI rules (purple gradients, emoji nav, alt text, safe-area insets, blobs, contrast), code rules (generic names, console logs, empty catches, unused imports, hardcoded localhost, AI loops), human sample fixture benchmark, positive/negative tests for every rule, 104 passing tests at 90% coverage.**
- [x] **Phase 5: Suggestions engine with senior prompting habits, full PRD Section 9 report polish, Next.js (TypeScript) & Tailwind web frontend, live status polling stepper, interactive findings accordion, dispute modal, Name That UI learning center, and 36-point compliance checklist tab.**
- [x] **Phase 6: CI workflow (.github/workflows/ci.yml), GitHub Action wrapper (action.yml) and CLI gate (cli.py) that fails builds above a threshold, SARIF 2.1.0 export endpoint, dispute verification, and final documentation.**

---

## Prompt & PRD Alignment
- **9 Scoring Categories & Weight Normalization:** As noted in ADR-001, PRD Section 7.8 allocated 5% to "Waste and Bloat" with Repo Hygiene included within it. Per the user prompt's specification of 9 distinct categories with Section 8 weights, the 5% was split equally into 2.5% for Waste and 2.5% for Hygiene, totaling 100%. All category maximum points and weights are cleanly externalized in `config/scoring.yaml`.
- **Passive Analysis Strict Constraint:** Zero active exploit payloads or state mutations. All checks are static, passive, or header-based.
- **SSRF Defense:** Strict HTTPS enforcement, DNS resolution before fetch, and complete exclusion of RFC 1918, loopbacks, link-local, and cloud metadata (`169.254.169.254`).

---

## Future Ideas
- Private repository auditing via GitHub App.
- Automated PR remediation engine for low-risk fixes.
- Browser extension for instant on-page slop detection.

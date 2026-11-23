# PRD: AI Slop Analyzer

**Version:** 1.0 (Draft)
**Owner:** Project team
**Status:** Planning

---

## 1. Summary

AI Slop Analyzer takes a live website URL or a project repository and produces a Markdown report. The report covers:

- An **AI Slop Score** (0 to 100) that shows how much of the project looks machine-generated and low-effort.
- Concrete **problems**: security holes, crash risks, waste files, weak code, UI slop, and copy that reads as generated.
- **Senior-level fixes** for each problem, ordered by priority.

The goal is to help vibe coders and small teams ship apps that are secure, fast, legally safe, and look hand-crafted.

---

## 2. Problem

AI app builders (Lovable, Bolt, Replit, Cursor, Claude Code, and similar tools) produce working demos quickly. The output often has predictable defects:

| Category | Typical defect | Real-world impact (from source material) |
|---|---|---|
| Security | API keys in client code, `.env` committed to git, open Supabase storage, weak JWT secret, IDOR, username injection | Account takeover, data leaks, bills from abuse |
| Abuse and cost | No rate limits on SMS/email sends, AI calls in a loop, unlimited uploads | Thousands of dollars in charges |
| Crash and load | Connection pool exhaustion, no caching, 500 errors under burst traffic | App goes down at launch |
| Legal and store | No privacy policy, no ToS/EULA, no account deletion, no "AI usage" disclosure, fake testimonials | Lawsuits, App Store rejection |
| UI and copy | Purple gradients, emoji nav, "Unlock the power of...", centered everything, fake stat banners | Looks generated, loses trust |
| Waste | Unused dependencies, duplicate components, dead routes, placeholder text (Lorem ipsum), leftover debug logs | Slower builds, bigger bundles |
| Hallucinated code | Calls to non-existent APIs or packages, deprecated methods, invented config keys | Runtime errors |

There is no single tool that checks all of these from a URL or repo.

---

## 3. Goals and Non-Goals

### Goals
1. Accept a public URL or a repo link and return a full report in under 3 minutes for a typical site.
2. Give a transparent score where every point traces to a visible rule and evidence.
3. Report security, reliability, legal, UI, copy, and waste issues in one place.
4. Give fixes written at senior-developer level: specific, prioritized, with code or config examples.
5. Keep the report readable on mobile and usable as a `.md` file in a repo.

### Non-Goals
- Proving that a human or AI wrote something. The tool reports **signals**, not authorship.
- Actively attacking the target. The tool performs **passive, read-only** checks only.
- Replacing a full penetration test or a legal review.
- Rewriting the user's code automatically in v1.

---

## 4. Users

| User | Need |
|---|---|
| Vibe coder (non-engineer) | Know what to fix before launch, in plain language |
| Indie developer | Fast audit before release or App Store submission |
| Student / final-year team | Learn what senior engineers check for |
| Agency / freelancer | Quality gate before handing a client a site |

---

## 5. Inputs

| Input | Behavior |
|---|---|
| Public website URL | Crawl up to N pages (default 30), fetch HTML, CSS, JS bundles, headers, and visible text |
| Git repo URL (public) | Clone read-only, analyze code, config, dependencies, and git history |
| Private repo | Out of scope for v1. Later: GitHub App with read-only scope |
| Uploaded ZIP | Optional v1.1 |

Validation rules:
- URL must be `https://`. Reject localhost, private IP ranges, and cloud metadata addresses (SSRF protection).
- Respect `robots.txt`. Use a identifiable User-Agent. Rate-limit requests per host.

---

## 6. Analysis Pipeline

```
Input → Validate → Fetch/Clone → Extract → Run rule engines → Score → Generate report → Deliver .md
```

1. **Validate:** URL/repo safety checks, size limits (repo ≤ 500 MB, site ≤ 30 pages).
2. **Fetch:** Headless browser for SPA content (Playwright), plain HTTP for static pages. Capture headers, DOM, and network requests.
3. **Extract:** Visible text, component/class names, dependency manifests (`package.json`, `requirements.txt`), config files, `.env*` presence, git log.
4. **Rule engines** (run in parallel, see Section 7).
5. **Score** (Section 8).
6. **Report** (Section 9).
7. **Deliver:** Downloadable `.md` file, plus an in-app preview.

---

## 7. Detection Rule Engines

Rules are stored as data (YAML or JSON), not hardcoded. Each rule has an ID, category, severity, detection logic, evidence format, and fix template. This makes rules reviewable and easy to extend.

### 7.1 Security (weight: 25%)
- Secrets in client bundles: API key patterns (`sk_`, `AKIA`, `supabase service_role`, JWT with `service_role` claim)
- `.env` or `.git` folder exposed over HTTP (`/.git/config`, `/.env`)
- Missing security headers: CSP, HSTS, X-Frame-Options, X-Content-Type-Options
- Outdated framework versions with known CVEs (check against dependency manifest)
- Open storage buckets (public listing or anonymous write)
- Weak or default JWT secrets (dictionary and length checks, static analysis only)
- Missing rate limiting on auth, OTP, and send-code endpoints (detected from code, not by sending traffic)
- Admin routes without auth guards
- Username and input fields with no length or character validation

### 7.2 Reliability and Crash Risk (weight: 20%)
- Database connections created per request (no pooling)
- No caching on repeated reads
- Missing error boundaries and generic 500 pages
- Unhandled promise rejections and missing `try/catch` on async calls
- Race conditions in payment or inventory code (static pattern: read-then-write without transaction)
- Time-zone handling using local time without UTC storage
- Hardcoded localhost URLs or ports
- Source maps exposed in production

### 7.3 Cost and Abuse Exposure (weight: 10%)
- Outbound SMS or email endpoints with no per-user or per-IP limit
- AI or paid API calls inside loops or unbounded retries
- Uploads with no size limit
- Bulk-create endpoints with no max count
- Free-trial logic that resets on account creation

### 7.4 Legal and App Store Readiness (weight: 10%)
- Missing privacy policy, Terms of Service, EULA
- Privacy policy missing third-party processors (analytics, email, AI providers)
- No "we collect user data" disclosure
- No account deletion flow
- No report or contact mechanism
- Ads, fake reviews, or fake testimonials (pattern match on claims with no source)
- Android-only build listed as iOS, or "beta" wording on a production listing
- Login with Google only, with no alternative (review risk)

### 7.5 UI and Visual Slop (weight: 10%)
- Purple-to-blue or pink gradient hero and gradient text
- Glow effects, glossy blobs, pill badges above headlines
- Emoji used as navigation icons
- Everything centered, uniform card grids with icon boxes
- Default font stack (Inter everywhere with no typographic hierarchy)
- Stat banners with round numbers and no source
- Missing loading states, skeleton loaders, empty states, focus styles
- Missing safe-area insets on mobile
- Tiny all-caps labels, low-contrast text (check WCAG AA contrast)
- Missing `alt` text, form labels, and keyboard navigation

### 7.6 Copy and Writing Slop (weight: 10%)
- AI-favored vocabulary: "delve", "tapestry", "unlock the power of", "seamless", "robust", "elevate", "game-changer", "it's worth noting"
- Em dash density and curly-quote mixing (check per 1,000 words against a baseline)
- Significance inflation: "revolutionizing", "pivotal moment", "testament to"
- Chatbot leftovers: "As an AI language model", "I hope this helps", "Certainly!"
- Generic hero copy with no concrete claim
- Repetitive sentence structure (burstiness and trigram repetition checks)
- Placeholder text: Lorem ipsum, "Your text here", "John Doe", "example.com"

### 7.7 Code and Hallucination Signals (weight: 10%)
- Imports of packages that do not exist in the registry (check npm/PyPI)
- Calls to methods that do not exist in the installed version
- Deprecated APIs for the detected framework version
- Commented-out code blocks over a set size
- Generic function names with no domain meaning (`handleData`, `processItem`, `doStuff`)
- Excessive console logs left in production
- Duplicate functions or near-identical components
- Empty catch blocks

### 7.8 Waste and Bloat (weight: 5%)
- Unused dependencies (imported nowhere)
- Duplicate packages for the same purpose (two date libraries, two HTTP clients)
- Unused assets (images, fonts, icons not referenced)
- Large unminified bundles
- Dead routes (linked nowhere)
- Stray files: `.DS_Store`, `node_modules` committed, `.bak`, `test-old.js`, `*.log`
- Unused environment variables

### 7.9 Repo Hygiene (included in 7.8 weighting)
- No README, no LICENSE, no `.gitignore`
- No tests, no CI config
- Secrets in git history (detected through commit diffs)
- Commit messages like "fix", "update", "asdf" in bulk
- `CLAUDE.md` or agent config present without real content (informational)

---

## 8. AI Slop Score

### 8.1 Formula

Each category produces a sub-score from 0 (clean) to 100 (worst). The overall score is the weighted sum.

```
Overall = Σ (category_sub_score × category_weight)
```

Sub-score = min(100, Σ severity_points of triggered rules ÷ category_max_points × 100)

Severity points:

| Severity | Points | Example |
|---|---|---|
| Critical | 15 | Exposed service key, `.env` in public path |
| High | 8 | No rate limit on OTP, no privacy policy |
| Medium | 4 | Purple gradient hero, placeholder text |
| Low | 1 | One unused import |

### 8.2 Bands

| Score | Band | Meaning |
|---|---|---|
| 0 to 24 | Clean | Mostly human-crafted and production-ready |
| 25 to 49 | Light slop | Some generated patterns, fixable in a day |
| 50 to 74 | Heavy slop | Multiple risks, not ready for real users |
| 75 to 100 | Pure slop | Demo-grade; do not launch without a rewrite of key parts |

### 8.3 Important caveats
- The score measures **slop signals and risk**, not authorship. The report must say this in plain words.
- Each score must link to the evidence that caused it.
- Show a confidence level (High / Medium / Low) based on how much of the project was reachable.

---

## 9. Report Specification (`.md` output)

File name: `slop-report-<domain-or-repo>-<YYYYMMDD>.md`

Required sections, in order:

1. **Header:** Target, date, scan scope (pages/files analyzed), analyzer version
2. **Summary:** Overall score, band, confidence, top 3 issues in one sentence each
3. **Score breakdown:** Table of 9 categories with sub-score and weight
4. **Critical and high findings:** Each finding has ID, title, location (URL or file:line), evidence (short snippet, secrets redacted), why it matters, and fix
5. **Medium and low findings:** Compact table
6. **Waste files:** List with path and reason
7. **Hallucination and code findings:** List with file:line and what is wrong
8. **Copy and UI slop:** Examples with quotes (short) and suggested rewrites
9. **Senior-level improvement plan:** Ordered steps, grouped as "Fix today", "Fix this week", "Polish"
10. **Checklist:** Pre-launch checklist as Markdown task list
11. **Method and limits:** What was not checked, false-positive notes, how to dispute a finding

Formatting rules:
- Redact secrets. Show only the first 4 and last 2 characters.
- Keep each finding under 150 words.
- Use tables for lists of more than three items.

---

## 10. Senior-Level Suggestions Engine

Each finding maps to a fix template. Templates include:
- **What to change** (one sentence)
- **Why senior engineers do it** (one sentence)
- **Example** (code, config, or copy)
- **Effort** (XS, S, M, L)

Example mappings:

| Finding | Senior-level fix |
|---|---|
| Secret in client bundle | Move the call to a server function; rotate the key; add the key to `.gitignore` and a secret scanner in CI |
| No rate limit on send-code | Limit per phone number and per IP; add exponential backoff; cap daily sends |
| Per-request DB connection | Use a connection pool (PgBouncer or the ORM's pool); cache reads with a TTL |
| Purple gradient hero | Pick a 2-color palette from a design token file; use one typeface pair; one accent color |
| Missing privacy policy | Generate a draft, have a lawyer review it, link it in the footer and at sign-up |
| Generic function names | Rename to domain verbs (`calculateInvoiceTotal`, not `processData`) |
| Lorem ipsum in production | Replace with real content or remove the section |
| No account deletion | Add a delete endpoint that removes user data and cascades to related tables; add a UI button |

Suggestions must also cover the **prompting habit**, since the source material points to repeated patterns: ask the AI for one feature at a time, require tests before merge, review diffs, and keep a `CLAUDE.md` or `AGENTS.md` with project rules.

---

## 11. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Accept a public URL and return a report | Must |
| FR-02 | Accept a public Git repo URL and return a report | Must |
| FR-03 | Compute overall and per-category score | Must |
| FR-04 | Generate downloadable `.md` report | Must |
| FR-05 | Every finding includes evidence and location | Must |
| FR-06 | Secret values are redacted in output | Must |
| FR-07 | Show confidence level per scan | Must |
| FR-08 | Support dispute/feedback button per finding | Should |
| FR-09 | Compare two scans of the same target over time | Should |
| FR-10 | Export findings as SARIF for GitHub code scanning | Should |
| FR-11 | GitHub Action that fails a build above a threshold | Should |
| FR-12 | Private repo support through GitHub App | Could |
| FR-13 | Auto-generate fix pull requests | Could (v2) |

---

## 12. Non-Functional Requirements

| Area | Target |
|---|---|
| Performance | Typical site scan under 3 minutes; typical repo scan under 5 minutes |
| Accuracy | False-positive rate under 15% on a labeled test set of 100 projects (target for v1) |
| Security | No execution of target code; sandboxed clone and fetch; SSRF protection; no storage of secrets |
| Privacy | Delete scan data after 7 days unless the user saves it; no training on user code without consent |
| Reliability | Retry failed fetches twice; partial reports allowed with a "incomplete" flag |
| Accessibility | Report viewable on mobile; semantic Markdown |
| Scalability | Queue-based workers; 50 concurrent scans in v1 |

---

## 13. Ethics, Legal, and Safety

- **Passive checks only.** Do not send attack payloads, brute-force logins, or probe for exploits. Detect risk from code and public responses. This matters because the source material lists attack techniques; the analyzer must detect misconfigurations, not demonstrate them.
- **Consent.** The user must confirm they own the project or have permission to scan it.
- **Robots and terms.** Respect `robots.txt` and rate limits.
- **No false authorship claims.** The report must not say a human or AI "wrote" the code.
- **Shame-free tone.** Findings are phrased as improvements, not insults.
- **Data handling.** Store only what is needed to produce the report; purge on schedule.

---

## 14. Architecture (proposed)

```
[Web UI / CLI] → [API (FastAPI)] → [Job queue (Redis + RQ or Celery)]
                                        ↓
                    [Workers: fetcher (Playwright), repo cloner, extractor]
                                        ↓
                    [Rule engines: security, reliability, UI, copy, code, waste]
                                        ↓
                    [Scorer] → [Report generator (Jinja2 → Markdown)]
                                        ↓
                    [PostgreSQL: scans, findings, rules]  [Object store: reports]
```

### Suggested stack
- **Backend:** Python 3.12, FastAPI, Pydantic
- **Workers:** Celery or RQ with Redis
- **Fetching:** Playwright (headless Chromium), httpx
- **Repo analysis:** GitPython, tree-sitter for parsing JS/TS/Python
- **Security tools (run as libraries or subprocesses):** Semgrep, Gitleaks or TruffleHog, OSV-Scanner
- **Text analysis:** rule-based pattern engine (regex plus spaCy for sentence stats)
- **Database:** PostgreSQL with SQLAlchemy and Alembic
- **Frontend:** Next.js or plain React with Tailwind; report preview with a Markdown renderer
- **Deployment:** Docker, Docker Compose for dev, GitHub Actions for CI/CD, deploy to Render, Fly.io, or AWS ECS
- **Observability:** OpenTelemetry traces, Prometheus metrics, structured JSON logs

---

## 15. Data Model (summary)

| Table | Key fields |
|---|---|
| `scans` | id, target_type (url/repo), target, status, score, band, confidence, created_at |
| `findings` | id, scan_id, rule_id, category, severity, location, evidence (redacted), fix_template_id |
| `rules` | id, category, severity, points, detector, version, enabled |
| `fix_templates` | id, title, what, why, example, effort |
| `scan_pages` | id, scan_id, url, status_code, bytes, analyzed |

---

## 16. API (summary)

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/scans` | Start scan (url or repo, consent flag) |
| GET | `/api/scans/{id}` | Status and summary |
| GET | `/api/scans/{id}/report.md` | Download Markdown report |
| GET | `/api/scans/{id}/findings` | JSON findings with filters |
| POST | `/api/findings/{id}/dispute` | Mark a false positive |
| GET | `/api/rules` | List active rules and versions |

---

## 17. Milestones

| Phase | Scope | Exit criteria |
|---|---|---|
| M1 (Weeks 1-2) | URL fetch, header and secret checks, basic score, Markdown output | Scans 20 sample sites end to end |
| M2 (Weeks 3-4) | Repo analysis, waste detection, dependency checks, copy and UI rules | Scans 20 sample repos; rule tests pass |
| M3 (Weeks 5-6) | Suggestions engine, report polish, web UI, queue and workers | Users can run scans from browser |
| M4 (Weeks 7-8) | Labeled test set (100 projects), tuning, false-positive review, CI action | FP rate under 15% |
| M5 (Later) | Private repos, PR-based fixes, scan history comparison | Beta with 50 users |

---

## 18. Success Metrics

- Scans completed per week
- Percentage of findings marked useful (thumbs up) versus disputed
- Repeat scans on the same target (signal that users are fixing issues)
- Average score change between first and second scan
- Pre-launch checklist completion rate

---

## 19. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| False positives on human writing (especially non-native and plain-English writers) | Report signals, not verdicts; include a fairness test set; allow dispute |
| Misuse to scan others' sites without permission | Consent step, rate limits, abuse reporting |
| Rules go stale as AI tools change | Versioned rule pack; quarterly review; community contributions |
| Heavy JS sites slow to scan | Page cap, timeouts, partial reports |
| Users treat score as legal or security certification | Clear disclaimer on every report |

---

## 20. Open Questions

1. Should the score include copy slop at all, or keep it separate as a "style" score? (Recommendation: separate sub-score, lower weight.)
2. Which languages beyond English for v1? (Recommendation: English only.)
3. Is a free tier limited to N scans per day? (Needed for cost control.)
4. Should the report mention the AI tool used if detected (e.g., a generator's default template)? (Recommendation: no, avoid guessing.)

---

## 21. Reference Repositories

These are open-source projects to study, borrow patterns from, or integrate. Check each license before reuse.

### Slop and AI-writing detection
| Repo | Why it matters |
|---|---|
| `blader/humanizer` | Pattern catalog for AI writing (41 patterns), voice calibration, false-positive guardrails. Good model for the copy engine. |
| `brandonwise/humanizer` | Explainable 0 to 100 scoring, tiered vocabulary, repo-wide scanning with CI gates. Good model for the score design. |
| `mandakan/llm-slop-detector` | Rule engine across browser, VS Code, CLI, and web. Shows one rule engine serving many surfaces. |
| `halans/ai-pattern-detection` | Pattern-based scorer with severity points (CRITICAL = 15 points). Matches the points model in Section 8. |
| `jman4162/slopscore` (PyPI: slopscore-lint) | Linter-style design with evidence spans, SARIF output, GitHub Action, and pre-commit hook. Strongest model for CI integration. |
| `youngfreezy/unslopify` | Pre-commit and GitHub Action gate for docs and README slop. Good model for the CI step. |
| `harishkotra/slopsentry` | Real-time content detection prompt design. Useful for an optional LLM-judge stage. |

### Security scanning (use as subprocess or library)
| Repo | Use |
|---|---|
| `semgrep/semgrep` | Static analysis rules for JS, TS, Python |
| `gitleaks/gitleaks` | Secret detection in files and git history |
| `trufflesecurity/trufflehog` | Secret detection with live verification (run in read-only mode only) |
| `google/osv-scanner` | Dependency vulnerability scanning |
| `aquasecurity/trivy` | Container and dependency scanning |
| `OWASP/CheatSheetSeries` | Reference for what to check and how to explain the fix |
| `OWASP/ASVS` | Requirements list for the security rule set |

### Web quality and performance
| Repo | Use |
|---|---|
| `GoogleChrome/lighthouse` | Performance, accessibility, SEO, and best-practices audits |
| `dequelabs/axe-core` | Accessibility rules and contrast checks |
| `microsoft/playwright` | Headless fetching for SPA sites |
| `webhint/webhint` | Web best-practice linter |

### Frontend design and UX
| Repo | Use |
|---|---|
| `refactoringui` (book, community repos) | Spacing, hierarchy, and color rules for the fix templates |
| `shadcn-ui/ui` | Example of consistent component design to recommend |
| `tailwindlabs/tailwindcss` | Design token approach for palette fixes |

### Backend and system design
| Repo | Use |
|---|---|
| `donnemartin/system-design-primer` | Scaling, caching, database, and queue patterns for fix templates |
| `kamranahmedse/developer-roadmap` | Learning paths to link from the senior-level plan |
| `ashishps1/awesome-low-level-design` | Low-level design patterns for code-structure suggestions |
| `fastapi/fastapi` | Backend framework for the analyzer itself |
| `sqlalchemy/alembic` | Migrations for the analyzer's own database |

### DevOps, CI/CD, and deployment
| Repo | Use |
|---|---|
| `actions/starter-workflows` | CI templates to suggest to users |
| `github/super-linter` | Multi-language linting in CI |
| `docker/awesome-compose` | Compose examples for the analyzer's deployment |
| `prometheus/prometheus` and `grafana/grafana` | Observability for the analyzer |

### Database
| Repo | Use |
|---|---|
| `postgres/postgres` | Primary database for the analyzer |
| `pgvector/pgvector` | Only if semantic copy similarity is added later |
| `supabase/supabase` | Common backend in vibe-coded apps; source of many rules in Section 7.1 |

### Keep-in-mind references for AI-built projects
| Repo | Use |
|---|---|
| `anthropics/claude-code` | Reference for `CLAUDE.md`, skills, and hooks layout in agentic projects |
| `agentsmd/agents.md` | Standard for `AGENTS.md` project rules |

---

## 22. Glossary

- **AI slop:** Low-effort, generic, or generated output that looks finished but lacks care, accuracy, or specificity.
- **Guardrail gaps:** Missing controls (auth, rate limits, validation) that AI-built code often omits.
- **Hallucination (code):** Code that references packages, methods, or config keys that do not exist.
- **SARIF:** Standard format for static analysis results, read by GitHub code scanning.
- **SSRF:** Server-side request forgery. A risk when the analyzer fetches user-supplied URLs.

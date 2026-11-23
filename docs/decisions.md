# Architecture Decision Records (ADR) - AI Slop Analyzer

## ADR-001: Category Scoring Weight Normalization
- **Context:** PRD Section 7.8 allocates 5% to "Waste and Bloat", and Section 7.9 notes "Repo Hygiene (included in 7.8 weighting)". Prompt specifies 9 distinct categories with weights from PRD Section 8.
- **Decision:** Split the 5% allocation equally between "Waste and Bloat" (2.5%) and "Repo Hygiene" (2.5%), preserving the exact 100% total weight distribution across 9 categories. Weights and maximum points are externalized in `config/scoring.yaml`.
- **Status:** Accepted.

## ADR-002: Strict Passive SSRF Defense and DNS Rebinding Prevention
- **Context:** Scanning user-submitted URLs introduces severe SSRF vulnerabilities (e.g. AWS/GCP IMDS 169.254.169.254, RFC 1918 private subnets, loopbacks).
- **Decision:** We implement `validate_url_safety` that requires `https://`, resolves DNS prior to any network call, verifies all resolved IPs against comprehensive private and cloud metadata CIDR blocks, and yields validated IP addresses to prevent DNS rebinding attacks.
- **Status:** Accepted.

## ADR-003: Mandatory Consent Gate
- **Context:** Hard Constraint 6 requires explicit permission confirmation before any target is audited.
- **Decision:** The API requires `consent: true` in the JSON request body. Any request without affirmative consent is rejected with `HTTP 400 Bad Request`, and the consent confirmation is persisted on the `Scan` record.
- **Status:** Accepted.

## ADR-004: Secret Redaction Rule
- **Context:** Hard Constraint 3 mandates redacting secret tokens in reports and logs.
- **Decision:** Secrets are masked showing only the first 4 and last 2 characters (e.g., `sk_l***ab`), or entirely masked if length <= 6.
- **Status:** Accepted.

## ADR-005: Integration of "Name That UI" and 36-Point Compliance Checklist
- **Context:** User requested incorporating https://namethatui.com/ for UI element identification, relevant GitHub reference repositories, and a 36-point compliance checklist ("My vibe coded app doesn't want to be in trouble").
- **Decision:** Added `config/resources.yaml` and `config/vibe_checklist.yaml`, exposed via `/api/resources` and integrated into the Senior Improvement Plan & Pre-Launch Checklist.
- **Status:** Accepted.

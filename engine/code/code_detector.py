import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class CodeFinding:
    rule_id: str
    title: str
    category: str
    severity: str
    points: int
    location: str
    evidence: str
    suggested_fix: str
    why_it_matters: str
    fix_example: str
    fix_effort: str
    fix_template_id: str


class CodeDetector:
    """
    Static code analyzer inspecting JavaScript, TypeScript, and Python source files
    for AI hallucination signals, anti-patterns, generic naming, reliability risks,
    and cost exposure.
    Traceable to PRD Section 7.2, 7.3, and 7.7.
    """

    # Generic function names with no domain meaning
    GENERIC_FUNC_NAMES = [
        "handleData", "processItem", "doStuff", "executeTask", "handleClick1",
        "processData", "fetchInfo", "handleAction", "manageData", "process_data",
        "handle_data", "do_stuff", "execute_task", "fetch_info"
    ]

    GENERIC_FUNC_REGEX = re.compile(
        r"(?:function\s+|const\s+|let\s+|var\s+|def\s+)(" +
        "|".join(GENERIC_FUNC_NAMES) +
        r")\s*[\(=]",
        re.IGNORECASE
    )

    # Empty catch / except blocks
    EMPTY_CATCH_JS = re.compile(r"catch\s*\([^)]*\)\s*\{\s*\}")
    EMPTY_EXCEPT_PY = re.compile(r"except(?:\s+[\w.]+)?:\s*(?:pass|\.\.\.)(?:\s*#.*)?(?:\n|$)")

    # Console logs in production
    CONSOLE_LOG_REGEX = re.compile(r"console\.(?:log|debug|info)\s*\([^)]*\)")

    # Hardcoded localhost in production
    LOCALHOST_REGEX = re.compile(r"https?://(?:localhost|127\.0\.0\.1)(?::\d+)?(?:/[^\s\"'`]*)?", re.IGNORECASE)

    # Source map references
    SOURCEMAP_REGEX = re.compile(r"//[#@]\s*sourceMappingURL=\S+\.map")

    # AI calls inside loops
    LOOP_AI_REGEX = re.compile(
        r"(?:for\s*\(|while\s*\(|for\s+\w+\s+in\s+)[^{:\n]*[{:]"
        r"[^}\n]*?(?:openai|anthropic|gemini|createChatCompletion|generateContent)",
        re.IGNORECASE | re.DOTALL
    )

    def scan_file(self, file_path: str, content: str) -> List[CodeFinding]:
        """
        Inspects a single source code file and returns discovered findings.
        """
        if not content or len(content.strip()) < 10:
            return []

        findings: List[CodeFinding] = []
        lines = content.splitlines()

        # 1. Generic Function Names (COD-001)
        for i, line in enumerate(lines, 1):
            match = self.GENERIC_FUNC_REGEX.search(line)
            if match:
                func_name = match.group(1)
                findings.append(CodeFinding(
                    rule_id="COD-001",
                    title="Generic Function Name with No Domain Meaning",
                    category="code",
                    severity="low",
                    points=1,
                    location=f"{file_path}:{i}",
                    evidence=f"Generic function definition '{func_name}' at line {i}",
                    suggested_fix="Rename function to a clear domain verb (e.g. calculateInvoiceTotal, syncCustomerRecord).",
                    why_it_matters="Vague names like 'handleData' or 'processItem' obscure business logic and signal low-effort generation.",
                    fix_example="Replace 'function handleData(input)' with 'function parseStripeWebhookEvent(payload)'.",
                    fix_effort="XS",
                    fix_template_id="FIX-COD-GENERIC-NAME"
                ))
                break  # Cap to first per file

        # 2. Empty Catch Blocks (COD-003)
        if file_path.endswith((".js", ".jsx", ".ts", ".tsx")):
            match = self.EMPTY_CATCH_JS.search(content)
            if match:
                findings.append(CodeFinding(
                    rule_id="COD-003",
                    title="Empty Catch Block Silently Swallowing Errors",
                    category="code",
                    severity="high",
                    points=8,
                    location=file_path,
                    evidence=f"Empty catch block detected: '{match.group(0)}'",
                    suggested_fix="Log errors with context, surface user-friendly recovery messages, or rethrow.",
                    why_it_matters="Silently swallowing exceptions creates hidden failures, corrupted state, and untraceable production bugs.",
                    fix_example="catch (err) { logger.error('Failed to process payment', { error: err }); throw new PaymentError(err); }",
                    fix_effort="XS",
                    fix_template_id="FIX-COD-EMPTY-CATCH"
                ))
        elif file_path.endswith(".py"):
            match = self.EMPTY_EXCEPT_PY.search(content)
            if match:
                findings.append(CodeFinding(
                    rule_id="COD-003",
                    title="Empty Catch Block Silently Swallowing Errors",
                    category="code",
                    severity="high",
                    points=8,
                    location=file_path,
                    evidence=f"Empty except clause detected: '{match.group(0).strip()}'",
                    suggested_fix="Catch specific exceptions and log with traceback using logger.exception().",
                    why_it_matters="Catching exceptions with 'pass' hides syntax errors, network timeouts, and bugs.",
                    fix_example="except DatabaseError as e:\n    logger.exception('DB write failed')\n    raise",
                    fix_effort="XS",
                    fix_template_id="FIX-COD-EMPTY-CATCH"
                ))

        # 3. Excessive Console Logs (COD-002)
        console_matches = self.CONSOLE_LOG_REGEX.findall(content)
        if len(console_matches) >= 3 and not ("test" in file_path.lower() or "spec" in file_path.lower()):
            findings.append(CodeFinding(
                rule_id="COD-002",
                title="Excessive Console Logs in Production Code",
                category="code",
                severity="low",
                points=1,
                location=file_path,
                evidence=f"{len(console_matches)} console logging statement(s) detected in production file.",
                suggested_fix="Replace console.log with structured logging library (e.g. pino, winston, structlog) or strip in build step.",
                why_it_matters="Unstripped console logs leak memory, slow down client rendering, and expose internal data structures.",
                fix_example="Configure Vite / esbuild / Webpack to drop console.log in production builds.",
                fix_effort="XS",
                fix_template_id="FIX-COD-CONSOLE-LOGS"
            ))

        # 4. Hardcoded Localhost in Production (REL-003)
        if not ("test" in file_path.lower() or "spec" in file_path.lower() or "conftest" in file_path.lower() or "setup" in file_path.lower()):
            for i, line in enumerate(lines, 1):
                match = self.LOCALHOST_REGEX.search(line)
                if match and not line.strip().startswith("//") and not line.strip().startswith("#"):
                    findings.append(CodeFinding(
                        rule_id="REL-003",
                        title="Hardcoded Localhost URL in Production File",
                        category="reliability",
                        severity="high",
                        points=8,
                        location=f"{file_path}:{i}",
                        evidence=f"Hardcoded URL: '{match.group(0)}'",
                        suggested_fix="Move service URLs to environment variables (e.g. NEXT_PUBLIC_API_URL, process.env.API_BASE).",
                        why_it_matters="Hardcoded localhost URLs cause deployed staging/production builds to fail immediately when called by real users.",
                        fix_example="const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'https://api.example.com';",
                        fix_effort="XS",
                        fix_template_id="FIX-REL-LOCALHOST"
                    ))
                    break

        # 5. AI or Paid API Calls in Loop (CST-001)
        # Scan for loops calling paid APIs
        for i, line in enumerate(lines, 1):
            if re.search(r"\b(for|while)\b", line) and not line.strip().startswith("//") and not line.strip().startswith("#"):
                # Check next 10 lines
                window = "\n".join(lines[i-1:min(len(lines), i + 10)])
                if re.search(r"\b(openai|anthropic|gemini|createCompletion|createChatCompletion)\b", window, re.IGNORECASE):
                    findings.append(CodeFinding(
                        rule_id="CST-001",
                        title="AI or Paid API Call Inside Loop",
                        category="cost_abuse",
                        severity="high",
                        points=8,
                        location=f"{file_path}:{i}",
                        evidence=f"Loop calling AI SDK detected around line {i}",
                        suggested_fix="Batch prompts into a single API call, use a queue worker (Celery/BullMQ), or add rate-limited concurrency.",
                        why_it_matters="Calling LLMs in unbounded loops can trigger unexpected API cost spikes and rate limit errors.",
                        fix_example="Use Promise.allSettled with p-limit or enqueue jobs to a Redis-backed worker queue.",
                        fix_effort="M",
                        fix_template_id="FIX-CST-AI-LOOP"
                    ))
                    break

        # 6. Unused Imports (COD-004)
        if file_path.endswith(".py"):
            unused_py = self._check_unused_python_imports(lines)
            if unused_py:
                findings.append(CodeFinding(
                    rule_id="COD-004",
                    title="Unused Imports in Source File",
                    category="code",
                    severity="low",
                    points=1,
                    location=file_path,
                    evidence=f"Unreferenced imports: {', '.join(unused_py[:3])}",
                    suggested_fix="Remove unreferenced imports or run an automated linter (ruff / autoflake / eslint).",
                    why_it_matters="Unused imports bloat namespace, increase startup time, and confuse maintainers.",
                    fix_example="Run 'ruff check --fix' or remove unused import statements.",
                    fix_effort="XS",
                    fix_template_id="FIX-COD-UNUSED-IMPORTS"
                ))

        return findings

    def _check_unused_python_imports(self, lines: List[str]) -> List[str]:
        """Simple heuristic for detecting unused Python imported names."""
        imported_names = []
        body_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("import ") or stripped.startswith("from "):
                # Extract imported identifiers
                if " as " in stripped:
                    parts = stripped.split(" as ")
                    imported_names.append(parts[-1].strip().split(",")[0].strip())
                elif stripped.startswith("from "):
                    m = re.match(r"from\s+[\w.]+\s+import\s+([\w,\s]+)", stripped)
                    if m:
                        for name in m.group(1).split(","):
                            clean = name.strip()
                            if clean and clean != "*":
                                imported_names.append(clean)
                elif stripped.startswith("import "):
                    m = re.match(r"import\s+([\w,\s]+)", stripped)
                    if m:
                        for name in m.group(1).split(","):
                            clean = name.strip()
                            if clean:
                                imported_names.append(clean)
            else:
                body_lines.append(line)

        body_text = "\n".join(body_lines)
        unused = []
        for name in imported_names:
            # Check if name is referenced in body
            pattern = rf"\b{re.escape(name)}\b"
            if not re.search(pattern, body_text):
                unused.append(name)

        return unused

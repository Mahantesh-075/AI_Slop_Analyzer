import re
from dataclasses import dataclass
from typing import List, Optional

from engine.copy.text_stats import compute_text_stats, TextStats


@dataclass
class CopyFinding:
    rule_id: str
    title: str
    severity: str
    points: int
    location: str
    evidence: str
    suggested_fix: str
    why_it_matters: str
    fix_example: str
    fix_effort: str
    fix_template_id: str


class CopyDetector:
    """
    Analyzes web page copy, landing page headlines, and documentation text
    for patterns of AI slop, machine cadence, and placeholder text.
    Traceable to PRD Section 7.6.
    """

    # AI-favored vocabulary words and buzzwords
    AI_VOCAB_PATTERNS = [
        (r"\bdelve\b", "delve"),
        (r"\btapestry\b", "tapestry"),
        (r"\bunlock(?:ing)? the power of\b", "unlock the power of"),
        (r"\bseamless(?:ly)?\b", "seamless"),
        (r"\brobust\b", "robust"),
        (r"\belevate\b", "elevate"),
        (r"\bgame-changer\b", "game-changer"),
        (r"\bit's worth noting\b", "it's worth noting"),
        (r"\bbeacon of\b", "beacon of"),
        (r"\bunleash(?:ing)? the power of\b", "unleash the power of"),
        (r"\bsupercharge\b", "supercharge"),
    ]

    # Chatbot conversational leftovers
    CHATBOT_LEFTOVERS = [
        (r"\bas an ai language model\b", "As an AI language model"),
        (r"\bcertainly!\b", "Certainly!"),
        (r"\bi hope this helps\b", "I hope this helps"),
        (r"\bhere is a breakdown\b", "Here is a breakdown"),
        (r"\blet's dive in\b", "Let's dive in"),
        (r"\bi'd be happy to help\b", "I'd be happy to help"),
        (r"\bsure, here is\b", "Sure, here is"),
    ]

    # Placeholder copy
    PLACEHOLDER_PATTERNS = [
        (r"\blorem ipsum\b", "Lorem ipsum"),
        (r"\byour text here\b", "Your text here"),
        (r"\bjohn doe\b", "John Doe"),
        (r"\bexample\.com\b", "example.com"),
        (r"\binsert (?:title|image|text|content) here\b", "Insert [placeholder] here"),
        (r"\bplaceholder text\b", "placeholder text"),
    ]

    # Significance inflation
    INFLATION_PATTERNS = [
        (r"\brevolutioniz(?:ing|e|ed)\b", "revolutionizing"),
        (r"\bpivotal moment\b", "pivotal moment"),
        (r"\btestament to\b", "testament to"),
        (r"\bparadigm shift\b", "paradigm shift"),
        (r"\bunprecedented transformation\b", "unprecedented transformation"),
    ]

    def scan_text(self, text: str, location: str) -> List[CopyFinding]:
        """
        Scans a block of text (from crawled DOM or markdown/docs) and reports copy slop findings.
        """
        if not text or len(text.strip()) < 10:
            return []

        findings: List[CopyFinding] = []
        stats = compute_text_stats(text)

        # 1. AI-Favored Vocabulary (CPY-001)
        matched_vocab = []
        for pattern, label in self.AI_VOCAB_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                matched_vocab.append(match.group(0))

        if matched_vocab:
            evidence_snippet = f"Triggered words: {', '.join(sorted(set(matched_vocab)))[:100]}"
            findings.append(CopyFinding(
                rule_id="CPY-001",
                title="AI-Favored Vocabulary and Buzzwords",
                severity="medium",
                points=4,
                location=location,
                evidence=evidence_snippet,
                suggested_fix="Replace generic AI buzzwords with concrete verbs, specific metrics, and customer outcomes.",
                why_it_matters="Buzzwords like 'delve', 'tapestry', and 'unlock the power of' signal low-effort AI generation and erode reader trust.",
                fix_example="Before: 'Unlock the power of our seamless solution to delve into data.' -> After: 'Export clean CSVs in two clicks.'",
                fix_effort="XS",
                fix_template_id="FIX-CPY-AI-VOCAB"
            ))

        # 2. Chatbot Leftovers (CPY-002)
        matched_leftovers = []
        for pattern, label in self.CHATBOT_LEFTOVERS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                matched_leftovers.append(match.group(0))

        if matched_leftovers:
            findings.append(CopyFinding(
                rule_id="CPY-002",
                title="Chatbot Conversational Leftovers",
                severity="high",
                points=8,
                location=location,
                evidence=f"Chatbot conversational text found: '{', '.join(matched_leftovers)}'",
                suggested_fix="Remove conversational AI boilerplate and write direct, user-facing product copy.",
                why_it_matters="Leaving chatbot assistant greetings or meta-commentary in public code or UI reveals unreviewed AI copy pasting.",
                fix_example="Delete 'Certainly! Here is a breakdown:' and present the feature documentation directly.",
                fix_effort="XS",
                fix_template_id="FIX-CPY-CHATBOT-LEFTOVERS"
            ))

        # 3. Placeholder Content (CPY-003)
        matched_placeholders = []
        for pattern, label in self.PLACEHOLDER_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                matched_placeholders.append(match.group(0))

        if matched_placeholders:
            findings.append(CopyFinding(
                rule_id="CPY-003",
                title="Placeholder Content Left in Production",
                severity="medium",
                points=4,
                location=location,
                evidence=f"Placeholder text detected: '{', '.join(sorted(set(matched_placeholders)))}'",
                suggested_fix="Replace placeholder copy with genuine product information or remove the unfinished section.",
                why_it_matters="Placeholder text indicates an unfinished prototype that was shipped without basic QA.",
                fix_example="Replace 'Lorem ipsum dolor sit amet' or 'John Doe' with genuine user testimonials and product features.",
                fix_effort="XS",
                fix_template_id="FIX-CPY-PLACEHOLDER"
            ))

        # 4. Significance Inflation (CPY-006)
        matched_inflation = []
        for pattern, label in self.INFLATION_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                matched_inflation.append(match.group(0))

        if matched_inflation:
            findings.append(CopyFinding(
                rule_id="CPY-006",
                title="Significance Inflation Copy",
                severity="low",
                points=1,
                location=location,
                evidence=f"Hyperbolic claims detected: '{', '.join(sorted(set(matched_inflation)))}'",
                suggested_fix="Tone down grand claims to factual, demonstrable capabilities.",
                why_it_matters="Overblown phrases like 'revolutionizing' and 'pivotal moment' sound like generated fluff rather than a credible product.",
                fix_example="Before: 'A pivotal moment revolutionizing email.' -> After: 'Filter inbound newsletters automatically.'",
                fix_effort="XS",
                fix_template_id="FIX-CPY-INFLATION"
            ))

        # 5. Em Dash Rate (CPY-004)
        # Check density: > 4 em dashes per 1,000 words on text with at least 50 words, or > 2 in text < 50 words
        if (stats.word_count >= 50 and stats.em_dash_rate_per_1k >= 4.0) or (stats.word_count < 50 and stats.em_dash_count >= 3):
            findings.append(CopyFinding(
                rule_id="CPY-004",
                title="High Em Dash Rate (Machine Cadence)",
                severity="low",
                points=1,
                location=location,
                evidence=f"Em dash count: {stats.em_dash_count} across {stats.word_count} words ({stats.em_dash_rate_per_1k:.1f} per 1k words)",
                suggested_fix="Replace repetitive em dashes with periods, commas, or parentheses to create natural sentence variety.",
                why_it_matters="Excessive em dash usage is a hallmark symptom of LLM generation that creates predictable, monotone pacing.",
                fix_example="Break hyphenated parenthetical clauses into distinct short sentences.",
                fix_effort="XS",
                fix_template_id="FIX-CPY-EM-DASH"
            ))

        # 6. Low Burstiness / Monotonous Sentence Rhythm (CPY-005)
        # LLMs generate uniform sentence lengths: CV < 0.20 when sentence count >= 5 and word count >= 60
        if stats.sentence_count >= 5 and stats.word_count >= 60 and stats.burstiness < 0.20:
            findings.append(CopyFinding(
                rule_id="CPY-005",
                title="Monotonous Sentence Rhythm (Low Burstiness)",
                severity="low",
                points=1,
                location=location,
                evidence=f"Sentence burstiness CV: {stats.burstiness:.3f} across {stats.sentence_count} sentences (avg length: {stats.avg_sentence_length:.1f} words)",
                suggested_fix="Vary sentence lengths: mix punchy 4-word sentences with longer 20-word explanatory sentences.",
                why_it_matters="Human writers vary sentence rhythm dramatically; uniform sentence lengths sound robotic and fatigue readers.",
                fix_example="Write one short sentence. Follow with a longer, more detailed explanation that draws the reader in.",
                fix_effort="S",
                fix_template_id="FIX-CPY-BURSTINESS"
            ))

        return findings

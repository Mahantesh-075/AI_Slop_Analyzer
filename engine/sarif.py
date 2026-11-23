import re
from typing import List, Dict, Any
from config.settings import settings
from engine.evaluator import EvaluatedFinding


def generate_sarif_report(findings: List[EvaluatedFinding], scan_target: str) -> Dict[str, Any]:
    """
    Generates a standard SARIF 2.1.0 compliant dictionary representation of scan findings.
    Traceable to PRD Section 11 (FR-10).
    """
    # Severity to SARIF level mapping
    severity_map = {
        "critical": "error",
        "high": "error",
        "medium": "warning",
        "low": "note"
    }

    rules_dict: Dict[str, Dict[str, Any]] = {}
    results: List[Dict[str, Any]] = []

    for f in findings:
        rule_id = f.rule_id
        if rule_id not in rules_dict:
            rules_dict[rule_id] = {
                "id": rule_id,
                "name": f.title.replace(" ", "") if f.title else rule_id,
                "shortDescription": {
                    "text": f.title or rule_id
                },
                "fullDescription": {
                    "text": f.why_it_matters or f.title or rule_id
                },
                "help": {
                    "text": f"Suggested fix: {f.suggested_fix}\n\nExample:\n{f.fix_example}"
                },
                "properties": {
                    "category": f.category,
                    "severity": f.severity,
                    "points": f.points
                }
            }

        # Parse location: uri and optional line number
        location_raw = f.location
        line_num = 1
        uri = location_raw

        line_match = re.search(r":(\d+)$", location_raw)
        if line_match:
            line_num = int(line_match.group(1))
            uri = location_raw[:line_match.start()]

        level = severity_map.get(f.severity.lower(), "warning")

        results.append({
            "ruleId": rule_id,
            "level": level,
            "message": {
                "text": f"{f.title}: {f.evidence} - Fix: {f.suggested_fix}"
            },
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {
                            "uri": uri,
                            "uriBaseId": "%SRCROOT%"
                        },
                        "region": {
                            "startLine": line_num,
                            "startColumn": 1
                        }
                    }
                }
            ]
        })

    sarif_doc = {
        "$schema": "https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "AI Slop Analyzer",
                        "version": settings.APP_VERSION,
                        "informationUri": "https://github.com/ai-slop-analyzer/ai-slop-analyzer",
                        "rules": list(rules_dict.values())
                    }
                },
                "invocations": [
                    {
                        "executionSuccessful": True,
                        "toolExecutionNotifications": []
                    }
                ],
                "results": results
            }
        ]
    }

    return sarif_doc

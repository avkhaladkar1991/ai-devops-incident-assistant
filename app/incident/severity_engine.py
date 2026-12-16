
import re


SEVERITY_LEVELS = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
}

PRODUCTION_IMPACT_PATTERNS = [
    r"production outage",
    r"production unavailable",
    r"service unavailable",
    r"all requests failing",
    r"critical service disruption",
    r"complete service outage",
]

SIGNIFICANT_IMPACT_PATTERNS = [
    r"production deployment failed",
    r"production deployment rollback",
    r"production traffic affected",
    r"customer-facing service degraded",
    r"significant service degradation",
]

LOW_IMPACT_PATTERNS = [
    r"non-blocking warning",
    r"deprecated feature warning",
    r"optional stage skipped",
    r"non-critical warning",
]


def contains_pattern(text, patterns):
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def assess_severity(analysis):
    """
    Assess incident severity using explicit evidence.

    Does not assume that a Jenkins build failure
    automatically means production impact.
    """

    evidence = analysis.get("evidence", [])

    if not isinstance(evidence, list):
        evidence = []

    evidence_text = "\n".join(
        str(item) for item in evidence
    )

    summary = str(
        analysis.get("incident_summary", "")
    )

    combined_text = f"{summary}\n{evidence_text}"

    if contains_pattern(
        combined_text,
        PRODUCTION_IMPACT_PATTERNS,
    ):
        return {
            "severity": "critical",
            "reason": (
                "Evidence explicitly indicates a major "
                "production outage or service disruption."
            ),
            "assessment_method": "deterministic_evidence",
        }

    if contains_pattern(
        combined_text,
        SIGNIFICANT_IMPACT_PATTERNS,
    ):
        return {
            "severity": "high",
            "reason": (
                "Evidence indicates significant production "
                "deployment or service impact."
            ),
            "assessment_method": "deterministic_evidence",
        }

    if contains_pattern(
        combined_text,
        LOW_IMPACT_PATTERNS,
    ):
        return {
            "severity": "low",
            "reason": (
                "Evidence indicates a warning or non-blocking issue."
            ),
            "assessment_method": "deterministic_evidence",
        }

    ai_severity = str(
        analysis.get("severity", "medium")
    ).lower()

    if ai_severity not in SEVERITY_LEVELS:
        ai_severity = "medium"

    # Without explicit production-impact evidence,
    # do not elevate a pipeline incident to critical/high.
    if ai_severity in ("critical", "high"):
        return {
            "severity": "medium",
            "reason": (
                "No explicit production impact was found in "
                "the available evidence. Severity was capped "
                "at medium pending verification."
            ),
            "assessment_method": "evidence_based_cap",
        }

    return {
        "severity": ai_severity,
        "reason": (
            "No explicit production impact was established. "
            "The AI-assessed severity was retained."
        ),
        "assessment_method": "ai_assessment_with_evidence_check",
    }


def apply_severity_assessment(analysis):
    result = assess_severity(analysis)

    analysis["ai_severity"] = analysis.get("severity")
    analysis["severity"] = result["severity"]
    analysis["severity_reason"] = result["reason"]
    analysis["severity_assessment_method"] = (
        result["assessment_method"]
    )

    return analysis

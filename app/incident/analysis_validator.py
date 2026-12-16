
import re
from typing import Any


REQUIRED_FIELDS = {
    "incident_summary",
    "category",
    "severity",
    "root_cause",
    "evidence",
    "troubleshooting_steps",
    "remediation",
    "prevention",
    "confidence",
}

VALID_SEVERITIES = {
    "low", "medium", "high", "critical"
}

VALID_ROOT_CAUSE_STATUSES = {
    "confirmed", "likely", "hypothesis"
}

VALID_CONFIDENCE = {
    "low", "medium", "high"
}


# Commands and operations that require special human review.
DANGEROUS_PATTERNS = [
    r"\bchown\s+-R\b",
    r"\bchmod\s+-R\b",
    r"\brm\s+-rf\b",
    r"\bterraform\s+destroy\b",
    r"\bkubectl\s+delete\b",
    r"\bdocker\s+system\s+prune\b",
    r"\bDROP\s+DATABASE\b",
    r"\bTRUNCATE\s+TABLE\b",
    r"\bmkfs(?:\.\w+)?\b",
    r"\bdd\s+if=",
]


def find_dangerous_commands(items):
    """Find potentially destructive commands in recommendation lists."""

    matches = []

    for index, item in enumerate(items):
        for pattern in DANGEROUS_PATTERNS:
            if re.search(pattern, item, re.IGNORECASE):
                matches.append(
                    f"Potentially destructive command in item "
                    f"{index}: {item}"
                )
                break

    return matches


def validate_analysis(data: Any) -> tuple[bool, list[str]]:
    """Validate the structure and basic safety of an AI analysis."""

    errors = []

    if not isinstance(data, dict):
        return False, ["Analysis must be a JSON object."]

    missing_fields = REQUIRED_FIELDS - set(data.keys())

    if missing_fields:
        return False, [
            f"Missing required fields: {sorted(missing_fields)}"
        ]

    # Validate text fields.
    for field in ("incident_summary", "category"):
        value = data[field]

        if not isinstance(value, str) or not value.strip():
            errors.append(
                f"{field} must be a non-empty string."
            )

    # Validate severity.
    severity = data["severity"]

    if (
        not isinstance(severity, str)
        or severity not in VALID_SEVERITIES
    ):
        errors.append("Invalid severity.")

    # Validate confidence.
    confidence = data["confidence"]

    if (
        not isinstance(confidence, str)
        or confidence not in VALID_CONFIDENCE
    ):
        errors.append("Invalid confidence.")

    # Validate root cause.
    root_cause = data["root_cause"]

    if not isinstance(root_cause, dict):
        errors.append("root_cause must be an object.")

    else:
        description = root_cause.get("description")
        status = root_cause.get("status")

        if (
            not isinstance(description, str)
            or not description.strip()
        ):
            errors.append(
                "root_cause.description must be non-empty."
            )

        if (
            not isinstance(status, str)
            or status not in VALID_ROOT_CAUSE_STATUSES
        ):
            errors.append("Invalid root_cause.status.")

        if (
            status == "confirmed"
            and confidence == "low"
        ):
            errors.append(
                "A confirmed root cause cannot have low confidence."
            )

        if (
            status == "hypothesis"
            and confidence == "high"
        ):
            errors.append(
                "A hypothesis cannot have high confidence."
            )

    # Validate lists and their contents.
    list_fields = (
        "evidence",
        "troubleshooting_steps",
        "remediation",
        "prevention",
    )

    valid_lists = {}

    for field in list_fields:
        value = data[field]

        if not isinstance(value, list):
            errors.append(f"{field} must be a list.")
            continue

        valid_lists[field] = value

        for index, item in enumerate(value):
            if (
                not isinstance(item, str)
                or not item.strip()
            ):
                errors.append(
                    f"{field}[{index}] must be a non-empty string."
                )

    # Evidence must exist.
    evidence = valid_lists.get("evidence")

    if isinstance(evidence, list) and not evidence:
        errors.append("Evidence cannot be empty.")

    # Check recommendations for potentially destructive commands.
    for field in ("troubleshooting_steps", "remediation"):
        items = valid_lists.get(field)

        if not isinstance(items, list):
            continue

        valid_items = [
            item for item in items
            if isinstance(item, str)
        ]

        dangerous_commands = find_dangerous_commands(
            valid_items
        )

        for message in dangerous_commands:
            errors.append(
                f"{field}: {message}. "
                "Require human review before execution."
            )

    return len(errors) == 0, errors


if __name__ == "__main__":
    sample_analysis = {
        "incident_summary": "Jenkins build failed.",
        "category": "Docker",
        "severity": "medium",
        "root_cause": {
            "description": "Docker CLI is unavailable.",
            "status": "likely",
        },
        "evidence": [
            'Cannot run program "docker": error=2, No such file or directory'
        ],
        "troubleshooting_steps": [
            "Check Docker CLI availability on the Jenkins agent."
        ],
        "remediation": [
            "Correct the agent PATH or provide the Docker CLI."
        ],
        "prevention": [
            "Add Docker CLI availability checks to agent validation."
        ],
        "confidence": "medium",
    }

    valid, validation_errors = validate_analysis(
        sample_analysis
    )

    print("Validation result:", valid)

    if validation_errors:
        for error in validation_errors:
            print("-", error)
    else:
        print("Analysis structure and basic safety checks passed.")

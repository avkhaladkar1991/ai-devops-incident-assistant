import re
from pathlib import Path

INCIDENT_REPORTS_DIR = Path("reports/incidents")

ERROR_RULES = [
    {
        "category": "Node.js / npm",
        "patterns": [
            r"npm:\s*command not found",
            r"node:\s*command not found",
            r"npm is not recognized",
        ],
    },
    {
        "category": "Docker",
        "patterns": [
            r"Cannot run program ['\"]docker['\"]",
            r"docker:\s*command not found",
            r"Docker daemon.*not running",
        ],
    },
    {
        "category": "Git / SCM",
        "patterns": [
            r"Couldn't find any revision to build",
            r"Failed to connect to repository",
        ],
    },
    {
        "category": "Maven",
        "patterns": [
            r"Non-readable POM",
            r"Malformed POM",
            r"mvn:\s*command not found",
        ],
    },
    {
        "category": "Filesystem / Build Context",
        "patterns": [
            r"'/src':\s*not found",
            r"'/src':\s*not found",
            r"failed to calculate checksum.*not found",
            r"not found.*build context",
            r"No such file or directory",
        ],
    },
    {
        "category": "Permissions",
        "patterns": [
            r"Permission denied",
            r"Access denied",
        ],
    },
]


def classify_incident(report_text):
    """Classify an incident using deterministic pattern matching."""

    for rule in ERROR_RULES:
        for pattern in rule["patterns"]:
            match = re.search(pattern, report_text, re.IGNORECASE)

            if match:
                return {
                    "category": rule["category"],
                    "matched_error": match.group(0),
                }

    return {
        "category": "Unknown",
        "matched_error": None,
    }


def main():
    if not INCIDENT_REPORTS_DIR.exists():
        print("Incident reports directory not found.")
        return

    reports = sorted(INCIDENT_REPORTS_DIR.glob("*-incident.txt"))

    if not reports:
        print("No incident reports found.")
        return

    print("\n=== Deterministic Incident Classification ===\n")

    for report_path in reports:
        report_text = report_path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        result = classify_incident(report_text)

        print(f"Incident: {report_path.stem}")
        print(f"Category: {result['category']}")
        print(f"Matched error: {result['matched_error']}")
        print("-" * 60)


if __name__ == "__main__":
    main()


import re
from pathlib import Path

from app import config
from app.incident.error_classifier import classify_incident


ERROR_PATTERN = re.compile(
    r"\b(error|fatal|exception|failed|failure|"
    r"not found|permission denied|access denied|"
    r"couldn't find|non-readable|malformed)\b",
    re.IGNORECASE,
)


def safe_filename(value):
    """Convert a Jenkins job name into a safe filename component."""
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(value)).strip("_")


def generate_incident_report(
    job_name: str,
    build_number: int,
    sanitized_log_path: Path,
) -> Path:
    """Create an incident report from a sanitized Jenkins console log."""

    sanitized_log_path = Path(sanitized_log_path)

    log_text = sanitized_log_path.read_text(
        encoding="utf-8",
        errors="replace",
    )

    if not log_text.strip():
        raise ValueError("Sanitized Jenkins log is empty.")

    lines = log_text.splitlines()

    # Find log lines containing error indicators.
    error_indexes = [
        index
        for index, line in enumerate(lines)
        if ERROR_PATTERN.search(line)
    ]

    # Use deterministic classification to identify the primary error.
    classification = classify_incident(log_text)
    matched_error = classification.get("matched_error")

    primary_index = None

    if matched_error:
        for index, line in enumerate(lines):
            if matched_error.lower() in line.lower():
                primary_index = index
                break

    if primary_index is None and error_indexes:
        primary_index = error_indexes[0]

    if primary_index is None:
        primary_error = "No specific error line could be identified."
    else:
        primary_error = lines[primary_index].strip()

    # Preserve numbered evidence lines.
    error_lines = []

    for index in error_indexes[:20]:
        error_lines.append(
            f"Line {index + 1}: {lines[index]}"
        )

    # Extract surrounding context around the first eight error indicators.
    selected_indexes = set()

    for index in error_indexes[:8]:
        start = max(0, index - 3)
        end = min(len(lines), index + 4)
        selected_indexes.update(range(start, end))

    relevant_context = [
        f"{index + 1}: {lines[index]}"
        for index in sorted(selected_indexes)
    ]

    # Fallback when no error indicators were identified.
    if not relevant_context:
        relevant_context = [
            f"{index + 1}: {line}"
            for index, line in enumerate(lines[:25])
        ]

    report_content = f"""
======================================================================
JENKINS INCIDENT CONTEXT
======================================================================
Job Name: {job_name}
Build Number: {build_number}
Total Log Lines: {len(lines)}
Error Indicators: {len(error_indexes)}

PRIMARY ERROR
----------------------------------------------------------------------
{primary_error}

ERROR LINES
----------------------------------------------------------------------
{chr(10).join(error_lines) if error_lines else "No error indicators found."}

RELEVANT LOG CONTEXT
----------------------------------------------------------------------
{chr(10).join(relevant_context)}

======================================================================
"""

    reports_dir = config.REPORTS_DIR / "incidents"
    reports_dir.mkdir(parents=True, exist_ok=True)

    filename = (
        f"{safe_filename(job_name)}-"
        f"{build_number}-incident.txt"
    )

    report_path = reports_dir / filename

    report_path.write_text(
        report_content.strip() + "\n",
        encoding="utf-8",
    )

    return report_path

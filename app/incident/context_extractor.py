
import re

from app import config


# Patterns that indicate a potential failure
ERROR_PATTERNS = [
    re.compile(r"\bERROR\b", re.IGNORECASE),
    re.compile(r"\bFATAL\b", re.IGNORECASE),
    re.compile(r"\bFAILURE\b", re.IGNORECASE),
    re.compile(r"\bFAILED\b", re.IGNORECASE),
    re.compile(r"\bException\b", re.IGNORECASE),
    re.compile(r"\bTraceback\b", re.IGNORECASE),
    re.compile(r"\bError:\b", re.IGNORECASE),
    re.compile(r"\bexit code\b", re.IGNORECASE),
    re.compile(r"\bexit status\b", re.IGNORECASE),
    re.compile(r"\bnon-zero\b", re.IGNORECASE),
    re.compile(r"\bpermission denied\b", re.IGNORECASE),
    re.compile(r"\bnot found\b", re.IGNORECASE),
]


# Patterns used to identify the primary error
PRIMARY_ERROR_PATTERNS = [
    r"Cannot run program",
    r"command not found",
    r"Couldn't find any revision to build",
    r"Non-readable POM",
    r"input contained no data",
    r"permission denied",
    r"Could not resolve dependencies",
]


def is_error_line(line):
    """Check whether a line contains a failure indicator."""

    return any(
        pattern.search(line)
        for pattern in ERROR_PATTERNS
    )


def extract_error_lines(lines):
    """Extract lines containing failure indicators."""

    errors = []

    for line_number, line in enumerate(lines, start=1):
        if is_error_line(line):
            errors.append({
                "line_number": line_number,
                "text": line.strip(),
            })

    return errors


def extract_primary_error(error_lines):
    """Identify the most useful error message for RAG retrieval."""

    if not error_lines:
        return "Jenkins build failed. No specific error identified."

    for pattern in PRIMARY_ERROR_PATTERNS:
        for error in error_lines:
            if re.search(
                pattern,
                error["text"],
                re.IGNORECASE,
            ):
                return error["text"]

    # Fall back to the first detected error.
    return error_lines[0]["text"]


def extract_context(lines, error_lines, context_window=3):
    """Extract nearby lines around errors."""

    selected_line_numbers = set()

    for error in error_lines:
        line_number = error["line_number"]

        start = max(
            1,
            line_number - context_window,
        )

        end = min(
            len(lines),
            line_number + context_window,
        )

        for current_line in range(start, end + 1):
            selected_line_numbers.add(current_line)

    context = []

    for line_number in sorted(selected_line_numbers):
        context.append(
            f"{line_number}: {lines[line_number - 1].rstrip()}"
        )

    return context


def extract_incident_metadata(log_file):
    """Extract job name and build number from filename."""

    filename = log_file.stem

    match = re.match(
        r"(.+)-(\d+)$",
        filename,
    )

    if match:
        return {
            "job_name": match.group(1),
            "build_number": int(match.group(2)),
        }

    return {
        "job_name": filename,
        "build_number": None,
    }


def analyze_log_file(log_file):
    """Extract incident evidence from one sanitized log."""

    lines = log_file.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines()

    error_lines = extract_error_lines(lines)

    primary_error = extract_primary_error(error_lines)

    context_lines = extract_context(
        lines,
        error_lines,
        context_window=3,
    )

    metadata = extract_incident_metadata(log_file)

    return {
        "metadata": metadata,
        "total_log_lines": len(lines),
        "total_error_indicators": len(error_lines),
        "primary_error": primary_error,
        "error_lines": error_lines,
        "context_lines": context_lines,
    }


def generate_report(incident):
    """Convert extracted incident data into readable text."""

    metadata = incident["metadata"]

    report = []

    report.append("=" * 70)
    report.append("JENKINS INCIDENT CONTEXT")
    report.append("=" * 70)

    report.append(
        f"Job Name: {metadata['job_name']}"
    )

    report.append(
        f"Build Number: {metadata['build_number']}"
    )

    report.append(
        f"Total Log Lines: {incident['total_log_lines']}"
    )

    report.append(
        f"Error Indicators: {incident['total_error_indicators']}"
    )

    report.append("")
    report.append("PRIMARY ERROR")
    report.append("-" * 70)
    report.append(incident["primary_error"])

    report.append("")
    report.append("ERROR LINES")
    report.append("-" * 70)

    if incident["error_lines"]:
        for error in incident["error_lines"]:
            report.append(
                f"Line {error['line_number']}: "
                f"{error['text']}"
            )
    else:
        report.append("No matching error indicators found.")

    report.append("")
    report.append("RELEVANT LOG CONTEXT")
    report.append("-" * 70)

    if incident["context_lines"]:
        report.extend(incident["context_lines"])
    else:
        report.append("No relevant context found.")

    report.append("")
    report.append("=" * 70)

    return "\n".join(report)


def process_all_logs():
    """Process all sanitized Jenkins logs."""

    sanitized_dir = config.LOGS_DIR / "sanitized"

    reports_dir = config.REPORTS_DIR / "incidents"
    reports_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    log_files = sorted(
        sanitized_dir.glob("*.log")
    )

    print(
        f"Found {len(log_files)} sanitized log files.\n"
    )

    for log_file in log_files:
        try:
            incident = analyze_log_file(log_file)

            report = generate_report(incident)

            report_file = reports_dir / (
                f"{log_file.stem}-incident.txt"
            )

            report_file.write_text(
                report,
                encoding="utf-8",
            )

            print(f"Processed: {log_file.name}")
            print(
                f"Primary error: {incident['primary_error']}"
            )
            print(
                f"Error indicators: "
                f"{incident['total_error_indicators']}"
            )
            print(f"Report: {report_file}")
            print("-" * 50)

        except Exception as error:
            print(
                f"Failed to process {log_file.name}: "
                f"{error}"
            )

    print("\nIncident context extraction completed.")


if __name__ == "__main__":
    process_all_logs()

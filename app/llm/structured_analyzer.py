
import json
import re
import requests
from pathlib import Path

from app.incident.error_classifier import classify_incident
from app.incident.analysis_validator import validate_analysis
from app.incident.severity_engine import apply_severity_assessment
from app.rag.retriever import retrieve_runbooks


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:3b"

OUTPUT_DIR = Path("reports/structured_analysis")
INCIDENTS_DIR = Path("reports/incidents")


def extract_primary_error(incident_text):
    """Extract the primary error from an incident report."""

    patterns = [
        r"PRIMARY ERROR\s*:?\s*(.*?)(?=\n\s*\n|\n[A-Z][A-Z ]+:|$)",
        r"Primary Error\s*:?\s*(.*?)(?=\n\s*\n|\n[A-Z][A-Z ]+:|$)",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            incident_text,
            re.IGNORECASE | re.DOTALL,
        )

        if match:
            error = match.group(1).strip()
            if error:
                return error[:1500]

    for line in incident_text.splitlines():
        if re.search(r"\b(error|fatal|exception|failed)\b", line, re.I):
            return line.strip()[:1500]

    return "Primary error could not be extracted."


def extract_relevant_context(incident_text, max_lines=25):
    """Extract log lines around the primary error."""

    lines = incident_text.splitlines()

    matching_indexes = [
        index
        for index, line in enumerate(lines)
        if re.search(
            r"\b(error|fatal|exception|failed|caused by)\b",
            line,
            re.IGNORECASE,
        )
    ]

    selected = set()

    for index in matching_indexes[:8]:
        start = max(0, index - 2)
        end = min(len(lines), index + 3)
        selected.update(range(start, end))

    if not selected:
        return "\n".join(lines[:max_lines])

    return "\n".join(
        lines[index]
        for index in sorted(selected)[:max_lines]
    )


def format_runbooks(runbooks):
    """Convert retrieved runbook results into prompt text."""

    if not runbooks:
        return "No relevant runbooks were retrieved."

    if isinstance(runbooks, str):
        return runbooks

    formatted = []

    for item in runbooks:
        if isinstance(item, dict):
            document = (
                item.get("document")
                or item.get("text")
                or item.get("content")
            )

            metadata = item.get("metadata", {})
            source = metadata.get("source", "Unknown source")

            if document:
                formatted.append(
                    f"Source: {source}\nContent:\n{document}"
                )
            else:
                formatted.append(str(item))
        else:
            formatted.append(str(item))

    return "\n\n".join(formatted)


def build_prompt(
    incident_text,
    category,
    matched_error,
    primary_error,
    relevant_context,
    runbook_context,
    source_report,
):
    """Build an evidence-driven incident analysis prompt."""

    return f"""
You are an evidence-driven DevOps incident troubleshooting assistant.

Analyze the supplied Jenkins incident using only the provided evidence.

IMPORTANT RULES:

1. Treat the incident report as the primary source of facts.
2. Never invent log messages, line numbers, commands or events.
3. Separate observed facts from possible explanations.
4. A command-not-found error does not prove that software
   is not installed. Check PATH and execution environment.
5. Do not claim a root cause is confirmed without direct evidence.
6. Use likely or hypothesis when verification is still required.
7. Use runbooks as guidance, not as proof of root cause.
8. Keep recommendations specific to the actual error.
9. Do not introduce unrelated technologies or troubleshooting.
10. Do not claim remediation has already been executed.
11. Do not recommend destructive commands or automatic changes.
12. Do not recommend recursive ownership or permission changes
    without direct evidence and human review.
13. Do not invent evidence or line numbers.
14. If runbooks are irrelevant, explicitly say so.
15. Return valid JSON only. No Markdown code fences.

ROOT CAUSE STATUS:

- confirmed: Direct evidence establishes the cause.
- likely: Evidence strongly supports the explanation but needs verification.
- hypothesis: A possible explanation requiring investigation.

CONFIDENCE:

- high: Strong direct evidence.
- medium: Evidence supports the analysis but uncertainty remains.
- low: Limited evidence is available.

SOURCE REPORT:
{source_report}

INCIDENT CATEGORY:
{category}

CLASSIFIER MATCHED ERROR:
{matched_error}

PRIMARY ERROR:
{primary_error}

RELEVANT LOG CONTEXT:
{relevant_context}

FULL INCIDENT REPORT:
{incident_text}

RETRIEVED RUNBOOKS:
{runbook_context}

Return JSON using exactly this structure:

{{
  "incident_summary": "Brief factual summary",
  "category": "Incident category",
  "severity": "low, medium, high or critical",
  "root_cause": {{
    "description": "Evidence-based explanation",
    "status": "confirmed, likely or hypothesis"
  }},
  "evidence": [
    "Exact evidence from the incident report"
  ],
  "troubleshooting_steps": [
    "Non-destructive investigation step"
  ],
  "remediation": [
    "Recommended corrective action requiring appropriate approval"
  ],
  "prevention": [
    "Preventive measure relevant to this incident"
  ],
  "confidence": "low, medium or high"
}}
"""


def analyze_incident(report_path):
    """Perform classification, RAG retrieval and structured analysis."""

    report_path = Path(report_path)

    print(f"\nAnalyzing incident: {report_path.name}")

    incident_text = report_path.read_text(encoding="utf-8")

    if not incident_text.strip():
        raise ValueError("Incident report is empty.")

    # Step 1: Classify incident.
    print("\nClassifying incident...")

    classification = classify_incident(incident_text)

    if isinstance(classification, dict):
        category = classification.get("category", "Unknown")
        matched_error = classification.get(
            "matched_error",
            "Not available",
        )
    else:
        category = str(classification)
        matched_error = "Not available"

    print(f"Incident category: {category}")
    print(f"Matched error: {matched_error}")

    # Step 2: Extract focused incident context.
    primary_error = extract_primary_error(incident_text)
    relevant_context = extract_relevant_context(incident_text)

    print(f"\nPrimary error: {primary_error}")

    # Step 3: Retrieve relevant runbooks.
    retrieval_query = (
        f"Incident category: {category}\n"
        f"Matched error: {matched_error}\n"
        f"Primary error: {primary_error}\n"
        f"Relevant context: {relevant_context}"
    )

    print("\nRetrieving relevant runbooks...")

    retrieved_runbooks = retrieve_runbooks(
        retrieval_query,
        top_k=3,
    )

    runbook_context = format_runbooks(retrieved_runbooks)

    if runbook_context == "No relevant runbooks were retrieved.":
        print("Warning: No relevant runbooks found.")
    else:
        print("Runbook retrieval completed.")

    # Step 4: Build prompt.
    prompt = build_prompt(
        incident_text=incident_text,
        category=category,
        matched_error=matched_error,
        primary_error=primary_error,
        relevant_context=relevant_context,
        runbook_context=runbook_context,
        source_report=report_path.name,
    )

    # Step 5: Send request to Ollama.
    print("\nSending incident context to Ollama...")
    print("This may take a few minutes...\n")

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.1,
        },
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300,
    )

    response.raise_for_status()

    response_data = response.json()

    ai_response = (
        response_data.get("message", {}).get("content")
    )

    if not isinstance(ai_response, str) or not ai_response.strip():
        raise ValueError("Ollama returned an empty response.")

    # Step 6: Parse JSON.
    print("\nParsing AI response...")

    try:
        parsed_analysis = json.loads(ai_response)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON returned by Ollama: {error}"
        ) from error

    if not isinstance(parsed_analysis, dict):
        raise ValueError("AI response must be a JSON object.")

    # Step 7: Validate AI response.
    print("\nValidating AI analysis...")

    valid, validation_errors = validate_analysis(parsed_analysis)

    if not valid:
        print("\nAI ANALYSIS VALIDATION FAILED")

        for error in validation_errors:
            print(f"- {error}")

        raise ValueError("AI analysis failed validation.")

    print("AI analysis validation passed.")

    # Step 8: Apply evidence-based severity assessment.
    print("\nAssessing incident severity...")

    parsed_analysis = apply_severity_assessment(parsed_analysis)

    print(f"AI severity: {parsed_analysis['ai_severity']}")
    print(f"Final severity: {parsed_analysis['severity']}")
    print(f"Severity reason: {parsed_analysis['severity_reason']}")

    # Add source tracking.
    parsed_analysis["source_report"] = report_path.name

    # Step 9: Save validated analysis.
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = OUTPUT_DIR / f"{report_path.stem}.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            parsed_analysis,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print(f"\nStructured analysis saved to: {output_file}")

    # Step 10: Display results.
    print("\n" + "=" * 60)
    print("STRUCTURED INCIDENT ANALYSIS")
    print("=" * 60)

    print("\nIncident Summary:")
    print(parsed_analysis["incident_summary"])

    print("\nCategory:")
    print(parsed_analysis["category"])

    print("\nAI Severity:")
    print(parsed_analysis["ai_severity"])

    print("\nFinal Severity:")
    print(parsed_analysis["severity"])

    print("\nSeverity Reason:")
    print(parsed_analysis["severity_reason"])

    print("\nRoot Cause:")
    print(parsed_analysis["root_cause"]["description"])

    print("\nRoot Cause Status:")
    print(parsed_analysis["root_cause"]["status"])

    print("\nEvidence:")
    for item in parsed_analysis["evidence"]:
        print(f"- {item}")

    print("\nTroubleshooting Steps:")
    for item in parsed_analysis["troubleshooting_steps"]:
        print(f"- {item}")

    print("\nRemediation:")
    for item in parsed_analysis["remediation"]:
        print(f"- {item}")

    print("\nPrevention:")
    for item in parsed_analysis["prevention"]:
        print(f"- {item}")

    print("\nConfidence:")
    print(parsed_analysis["confidence"])

    print("\nSource Report:")
    print(parsed_analysis["source_report"])

    print("\n" + "=" * 60)

    return parsed_analysis


def process_incidents():
    """Analyze all generated incident reports."""

    if not INCIDENTS_DIR.exists():
        print(f"Incident directory not found: {INCIDENTS_DIR}")
        return

    incident_reports = sorted(
        INCIDENTS_DIR.glob("*-incident.txt")
    )

    if not incident_reports:
        print("No incident reports found.")
        return

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print(f"Found {len(incident_reports)} incident reports.\n")

    successful = 0
    failed = 0

    for report in incident_reports:
        try:
            analyze_incident(report)
            successful += 1

        except Exception as error:
            failed += 1

            print(f"\nFailed to analyze {report.name}")
            print(f"Error: {error}")

    print("\n" + "=" * 60)
    print("BATCH ANALYSIS SUMMARY")
    print("=" * 60)

    print(f"Successful analyses: {successful}")
    print(f"Failed analyses: {failed}")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    process_incidents()

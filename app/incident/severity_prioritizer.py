
import json
from pathlib import Path


INPUT_DIR = Path("reports/structured_analysis")
OUTPUT_FILE = Path("reports/prioritized_incidents.json")


# Deterministic priority mapping
SEVERITY_RULES = {
    "critical": {"priority": "P1", "score": 100},
    "high": {"priority": "P2", "score": 75},
    "medium": {"priority": "P3", "score": 50},
    "low": {"priority": "P4", "score": 25},
}


def assign_priority(analysis):
    severity = analysis.get("severity", "unknown").lower()

    rule = SEVERITY_RULES.get(severity)

    if rule is None:
        return {
            "priority": "P4",
            "score": 0,
            "severity": severity,
        }

    return {
        "priority": rule["priority"],
        "score": rule["score"],
        "severity": severity,
    }


def load_incidents():
    incidents = []

    if not INPUT_DIR.exists():
        print(f"Directory not found: {INPUT_DIR}")
        return incidents

    json_files = sorted(INPUT_DIR.glob("*.json"))

    for json_file in json_files:

        try:
            with open(json_file, "r", encoding="utf-8") as file:
                analysis = json.load(file)

            priority_data = assign_priority(analysis)

            incident = {
                "incident_file": json_file.name,
                "incident_summary": analysis.get(
                    "incident_summary", "No summary available"
                ),
                "category": analysis.get(
                    "category", "Unknown"
                ),
                "severity": priority_data["severity"],
                "priority": priority_data["priority"],
                "priority_score": priority_data["score"],
                "root_cause": analysis.get(
                    "root_cause", {}
                ).get("description", "Not available"),
                "confidence": analysis.get(
                    "confidence", "unknown"
                ),
            }

            incidents.append(incident)

        except (json.JSONDecodeError, OSError, AttributeError) as error:
            print(f"Error processing {json_file.name}: {error}")

    return incidents


def sort_incidents(incidents):
    return sorted(
        incidents,
        key=lambda incident: (
            incident["priority_score"],
            incident["incident_file"]
        ),
        reverse=True
    )


def save_prioritized_incidents(incidents):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            incidents,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nPrioritized report saved to: {OUTPUT_FILE}")


def display_incidents(incidents):

    print("\n" + "=" * 110)
    print("DEVOPS INCIDENT PRIORITIZATION")
    print("=" * 110)

    headers = (
        f"{'Priority':<10}"
        f"{'Score':<10}"
        f"{'Severity':<12}"
        f"{'Category':<30}"
        f"{'Incident File':<45}"
    )

    print(headers)
    print("-" * 110)

    for incident in incidents:

        print(
            f"{incident['priority']:<10}"
            f"{incident['priority_score']:<10}"
            f"{incident['severity']:<12}"
            f"{incident['category']:<30}"
            f"{incident['incident_file']:<45}"
        )

    print("-" * 110)

    print(f"\nTotal incidents: {len(incidents)}")

    priority_counts = {}

    for incident in incidents:
        priority = incident["priority"]

        priority_counts[priority] = (
            priority_counts.get(priority, 0) + 1
        )

    print("\nPriority breakdown:")

    for priority in ["P1", "P2", "P3", "P4"]:
        count = priority_counts.get(priority, 0)
        print(f"{priority}: {count}")

    print("=" * 110)


def main():

    print("Loading structured incident reports...")

    incidents = load_incidents()

    if not incidents:
        print("No structured incident reports found.")
        return

    print(f"Loaded {len(incidents)} incidents.")

    prioritized_incidents = sort_incidents(incidents)

    display_incidents(prioritized_incidents)

    save_prioritized_incidents(prioritized_incidents)


if __name__ == "__main__":
    main()
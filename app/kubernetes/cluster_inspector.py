
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from app.config import REPORTS_DIR


OUTPUT_DIR = REPORTS_DIR / "kubernetes_incidents"


def run_kubectl(args):
    """Execute kubectl and return parsed JSON output."""

    command = ["kubectl"] + args + ["-o", "json"]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        return json.loads(result.stdout)

    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"kubectl command failed: {' '.join(command)}\n"
            f"{exc.stderr}"
        ) from exc

    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"kubectl command timed out: {' '.join(command)}"
        ) from exc

    except json.JSONDecodeError as exc:
        raise RuntimeError("kubectl returned invalid JSON") from exc


def get_container_details(pod):
    """Extract container image, state, readiness and restart count."""

    containers = []

    statuses = {
        item["name"]: item
        for item in pod.get("status", {}).get("containerStatuses", [])
    }

    for container in pod.get("spec", {}).get("containers", []):
        status = statuses.get(container["name"], {})
        state = status.get("state", {})

        waiting = state.get("waiting", {})
        terminated = state.get("terminated", {})

        containers.append({
            "name": container.get("name"),
            "image": container.get("image"),
            "ready": status.get("ready", False),
            "restart_count": status.get("restartCount", 0),
            "state": (
                "waiting" if waiting
                else "terminated" if terminated
                else "running" if state.get("running")
                else "unknown"
            ),
            "waiting_reason": waiting.get("reason"),
            "waiting_message": waiting.get("message"),
            "terminated_reason": terminated.get("reason"),
            "image_id": status.get("imageID"),
        })

    return containers


def get_pod_logs(namespace, pod_name, container_name):
    """Retrieve recent logs when the container has started."""

    command = [
        "kubectl",
        "logs",
        pod_name,
        "-n",
        namespace,
        "-c",
        container_name,
        "--tail=100",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20,
        )

        if result.returncode != 0:
            return None

        return result.stdout

    except subprocess.TimeoutExpired:
        return None


def inspect_pods(namespace, name_filter=None):
    """Collect pod health and available container logs."""

    data = run_kubectl([
        "get", "pods", "-n", namespace
    ])

    pods = []

    for pod in data.get("items", []):
        metadata = pod.get("metadata", {})
        pod_name = metadata.get("name", "")

        if name_filter and name_filter not in pod_name:
            continue

        status = pod.get("status", {})
        containers = get_container_details(pod)

        logs = {}

        for container in containers:
            log_output = get_pod_logs(
                namespace,
                pod_name,
                container["name"],
            )

            if log_output:
                logs[container["name"]] = log_output

        pods.append({
            "name": pod_name,
            "namespace": namespace,
            "node": pod.get("spec", {}).get("nodeName"),
            "pod_ip": status.get("podIP"),
            "phase": status.get("phase"),
            "conditions": status.get("conditions", []),
            "containers": containers,
            "logs": logs,
        })

    return pods


def inspect_events(namespace, name_filter=None):
    """Collect Kubernetes events, prioritizing warning events."""

    data = run_kubectl([
        "get", "events", "-n", namespace
    ])

    events = []

    for event in data.get("items", []):
        involved_object = event.get("involvedObject", {})
        object_name = involved_object.get("name", "")

        if name_filter and name_filter not in object_name:
            continue

        events.append({
            "type": event.get("type"),
            "reason": event.get("reason"),
            "object_kind": involved_object.get("kind"),
            "object_name": object_name,
            "message": event.get("message"),
            "count": event.get("count", 1),
            "last_timestamp": (
                event.get("lastTimestamp")
                or event.get("eventTime")
            ),
        })

    return events


def inspect_deployments(namespace, name_filter=None):
    """Collect deployment replica and availability information."""

    data = run_kubectl([
        "get", "deployments", "-n", namespace
    ])

    deployments = []

    for deployment in data.get("items", []):
        metadata = deployment.get("metadata", {})
        deployment_name = metadata.get("name", "")

        if name_filter and name_filter not in deployment_name:
            continue

        spec = deployment.get("spec", {})
        status = deployment.get("status", {})

        deployments.append({
            "name": deployment_name,
            "desired_replicas": spec.get("replicas", 1),
            "ready_replicas": status.get("readyReplicas", 0),
            "available_replicas": status.get("availableReplicas", 0),
            "updated_replicas": status.get("updatedReplicas", 0),
            "conditions": status.get("conditions", []),
        })

    return deployments


def identify_findings(pods, events, deployments):
    """Identify observable Kubernetes health problems."""

    findings = []

    for pod in pods:
        for container in pod["containers"]:
            reason = (
                container.get("waiting_reason")
                or container.get("terminated_reason")
            )

            if reason:
                findings.append({
                    "resource": pod["name"],
                    "container": container["name"],
                    "reason": reason,
                    "message": container.get("waiting_message"),
                })

        if pod.get("phase") in ("Pending", "Failed"):
            findings.append({
                "resource": pod["name"],
                "reason": f"Pod phase: {pod['phase']}",
            })

    for event in events:
        if event.get("type") == "Warning":
            findings.append({
                "resource": event["object_name"],
                "reason": event["reason"],
                "message": event["message"],
            })

    for deployment in deployments:
        desired = deployment["desired_replicas"]
        ready = deployment["ready_replicas"]

        if ready < desired:
            findings.append({
                "resource": deployment["name"],
                "reason": "Deployment has unavailable replicas",
                "desired_replicas": desired,
                "ready_replicas": ready,
            })

    return findings


def inspect_cluster(namespace, name_filter=None, output_path=None):
    """Collect Kubernetes evidence and save an incident report."""

    print(f"Inspecting namespace: {namespace}")

    pods = inspect_pods(namespace, name_filter)
    events = inspect_events(namespace, name_filter)
    deployments = inspect_deployments(namespace, name_filter)

    report = {
        "source": "kubernetes",
        "namespace": namespace,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "pods_inspected": len(pods),
            "deployments_inspected": len(deployments),
            "warning_events": sum(
                event["type"] == "Warning"
                for event in events
            ),
        },
        "findings": identify_findings(
            pods,
            events,
            deployments,
        ),
        "pods": pods,
        "events": events,
        "deployments": deployments,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if output_path:
        destination = Path(output_path)
    else:
        filename = f"{name_filter or namespace}-incident.json"
        destination = OUTPUT_DIR / filename

    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nKubernetes inspection completed.")
    print(f"Pods inspected: {len(pods)}")
    print(f"Deployments inspected: {len(deployments)}")
    print(f"Findings identified: {len(report['findings'])}")
    print(f"Report saved: {destination}")

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Inspect Kubernetes cluster health."
    )

    parser.add_argument(
        "--namespace",
        default="ai-incident-test",
        help="Kubernetes namespace to inspect",
    )

    parser.add_argument(
        "--name",
        default="broken-app",
        help="Optional resource name filter",
    )

    parser.add_argument(
        "--output",
        default=None,
        help="Optional JSON output path",
    )

    args = parser.parse_args()

    inspect_cluster(
        namespace=args.namespace,
        name_filter=args.name,
        output_path=args.output,
    )


if __name__ == "__main__":
    main()

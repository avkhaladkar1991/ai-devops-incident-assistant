
from pathlib import Path

from app import config
from app.jenkins.jenkins_client import JenkinsClient


def fetch_failed_build_logs():
    client = JenkinsClient()

    failed_jobs = client.get_failed_jobs()

    raw_logs_dir = config.LOGS_DIR / "raw"
    raw_logs_dir.mkdir(parents=True, exist_ok=True)

    print(f"Found {len(failed_jobs)} failed jobs.\n")

    for job in failed_jobs:
        job_name = job["name"]

        try:
            job_info = client.get_job_info(job_name)
            last_build = job_info.get("lastBuild")

            if not last_build:
                print(f"Skipping {job_name}: no build found")
                continue

            build_number = last_build["number"]

            print(f"Fetching logs: {job_name} #{build_number}")

            console_log = client.get_console_log(
                job_name,
                build_number,
            )

            log_file = raw_logs_dir / (
                f"{job_name}-{build_number}.log"
            )

            log_file.write_text(
                console_log,
                encoding="utf-8",
            )

            print(f"Saved: {log_file}")

        except Exception as error:
            print(f"Failed to fetch {job_name}: {error}")

    print("\nLog fetching completed.")


if __name__ == "__main__":
    fetch_failed_build_logs()



import requests

from app import config


class JenkinsClient:
    def __init__(self):
        self.base_url = config.JENKINS_URL

        self.session = requests.Session()

        # Configure authentication if credentials are available
        if config.JENKINS_USERNAME and config.JENKINS_API_TOKEN:
            self.session.auth = (
                config.JENKINS_USERNAME,
                config.JENKINS_API_TOKEN,
            )

        self.session.headers.update({
            "Accept": "application/json"
        })

    def get_jobs(self):
        """Fetch all Jenkins jobs."""
        url = f"{self.base_url}/api/json"

        response = self.session.get(
            url,
            params={"tree": "jobs[name,url,color]"},
            timeout=15,
        )

        response.raise_for_status()
        return response.json()

    def get_failed_jobs(self):
        """Identify jobs whose current status is failed."""
        jobs_data = self.get_jobs()

        failed_jobs = []

        for job in jobs_data.get("jobs", []):
            if job.get("color", "").startswith("red"):
                failed_jobs.append(job)

        return failed_jobs

    def get_job_info(self, job_name):
        """Fetch information about a job's latest build."""
        url = f"{self.base_url}/job/{job_name}/api/json"

        response = self.session.get(
            url,
            params={"tree": "name,lastBuild[number,url,result]"},
            timeout=15,
        )

        response.raise_for_status()
        return response.json()

    def get_console_log(self, job_name, build_number):
        """Fetch the console output for a specific build."""
        url = (
            f"{self.base_url}/job/{job_name}/"
            f"{build_number}/consoleText"
        )

        response = self.session.get(
            url,
            timeout=30,
        )

        response.raise_for_status()
        return response.text


if __name__ == "__main__":
    client = JenkinsClient()

    failed_jobs = client.get_failed_jobs()

    print("Fetching failed Jenkins jobs...\n")
    print(f"Found {len(failed_jobs)} failed jobs:\n")

    for job in failed_jobs:
        job_info = client.get_job_info(job["name"])

        last_build = job_info.get("lastBuild")

        if last_build:
            print(f"Job: {job_info['name']}")
            print(f"Build Number: {last_build['number']}")
            print(f"Build URL: {last_build['url']}")
            print(f"Build Result: {last_build.get('result')}")
            print("-" * 50)
        else:
            print(f"Job: {job['name']}")
            print("No build information available.")
            print("-" * 50)


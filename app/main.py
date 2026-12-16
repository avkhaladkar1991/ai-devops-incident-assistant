
from pathlib import Path

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app import config
from app.jenkins.jenkins_client import JenkinsClient
from app.logs.log_preprocessor import sanitize_file
from app.incident.incident_generator import generate_incident_report
from app.llm.structured_analyzer import analyze_incident


app = FastAPI(
    title="AI DevOps Incident Assistant",
    description="AI-powered Jenkins incident analysis using RAG and Ollama.",
    version="1.1.0",
)

INCIDENTS_DIR = config.REPORTS_DIR / "incidents"
RAW_LOGS_DIR = config.LOGS_DIR / "raw"
SANITIZED_LOGS_DIR = config.LOGS_DIR / "sanitized"


class IncidentRequest(BaseModel):
    filename: str


@app.get("/")
def root():
    return {
        "message": "AI DevOps Incident Assistant API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "AI DevOps Incident Assistant",
    }


@app.get("/jenkins/failed-jobs")
def get_failed_jobs():
    if not config.JENKINS_URL:
        raise HTTPException(
            status_code=503,
            detail="JENKINS_URL is not configured.",
        )

    try:
        client = JenkinsClient()
        failed_jobs = client.get_failed_jobs()

        return {
            "total": len(failed_jobs),
            "failed_jobs": failed_jobs,
        }

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Unable to connect to Jenkins: {error}",
        ) from error


@app.post("/incidents/analyze")
def analyze_existing_incident(request: IncidentRequest):
    filename = request.filename

    if Path(filename).name != filename:
        raise HTTPException(
            status_code=400,
            detail="Please provide a filename, not a filesystem path.",
        )

    if not filename.endswith("-incident.txt"):
        raise HTTPException(
            status_code=400,
            detail="Filename must end with -incident.txt.",
        )

    report_path = INCIDENTS_DIR / filename

    if not report_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Incident report not found: {filename}",
        )

    try:
        analysis = analyze_incident(report_path)

        return {
            "status": "success",
            "incident": analysis,
        }

    except (ValueError, requests.RequestException) as error:
        raise HTTPException(
            status_code=500,
            detail=f"Incident analysis failed: {error}",
        ) from error


@app.post("/incidents/analyze-failed-jobs")
def analyze_failed_jenkins_jobs():
    """
    Fetch latest failed Jenkins builds, sanitize their logs,
    generate incident reports, and run AI analysis.
    """

    if not config.JENKINS_URL:
        raise HTTPException(
            status_code=503,
            detail="JENKINS_URL is not configured.",
        )

    RAW_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    SANITIZED_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    INCIDENTS_DIR.mkdir(parents=True, exist_ok=True)

    client = JenkinsClient()

    try:
        failed_jobs = client.get_failed_jobs()

    except requests.RequestException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Unable to fetch Jenkins jobs: {error}",
        ) from error

    results = []

    for job in failed_jobs:
        job_name = job["name"]

        try:
            # Step 1: Get the latest build information.
            job_info = client.get_job_info(job_name)
            last_build = job_info.get("lastBuild")

            if not last_build:
                results.append({
                    "job": job_name,
                    "status": "skipped",
                    "reason": "No build information available.",
                })
                continue

            build_number = last_build.get("number")
            build_result = last_build.get("result")
            building = last_build.get("building", False)

            if not build_number:
                results.append({
                    "job": job_name,
                    "status": "skipped",
                    "reason": "Build number unavailable.",
                })
                continue

            # Do not analyze running or non-failed builds.
            if building or build_result != "FAILURE":
                results.append({
                    "job": job_name,
                    "build_number": build_number,
                    "status": "skipped",
                    "reason": (
                        f"Latest build is not a completed FAILURE "
                        f"(result={build_result}, building={building})."
                    ),
                })
                continue

                        # Step 2: Check whether this build was already analyzed.
            safe_job_name = "".join(
                character if character.isalnum() or character in "-_."
                else "_"
                for character in job_name
            )

            incident_filename = (
                f"{safe_job_name}-{build_number}-incident.txt"
            )

            analysis_filename = (
                f"{safe_job_name}-{build_number}-incident.json"
            )

            report_path = INCIDENTS_DIR / incident_filename

            analysis_path = (
                config.REPORTS_DIR
                / "structured_analysis"
                / analysis_filename
            )

            if report_path.is_file() and analysis_path.is_file():
                results.append({
                    "job": job_name,
                    "build_number": build_number,
                    "status": "skipped",
                    "reason": "This build has already been analyzed.",
                    "incident_report": incident_filename,
                    "analysis_report": analysis_filename,
                })
                continue

            # Step 3: Download the console log.
            console_log = client.get_console_log(
                job_name,
                build_number,
            )

            safe_job_name = "".join(
                character if character.isalnum() or character in "-_."
                else "_"
                for character in job_name
            )

            log_filename = (
                f"{safe_job_name}-{build_number}.log"
            )

            raw_log_path = RAW_LOGS_DIR / log_filename
            sanitized_log_path = SANITIZED_LOGS_DIR / log_filename

            raw_log_path.write_text(
                console_log,
                encoding="utf-8",
            )

            # Step 3: Sanitize the raw log before analysis.
            sanitize_file(
                raw_log_path,
                sanitized_log_path,
            )

            # Step 4: Generate the incident report.
            report_path = generate_incident_report(
                job_name=job_name,
                build_number=build_number,
                sanitized_log_path=sanitized_log_path,
            )

            # Step 5: Run RAG + Ollama analysis.
            analysis = analyze_incident(report_path)

            results.append({
                "job": job_name,
                "build_number": build_number,
                "build_result": build_result,
                "status": "success",
                "incident_report": report_path.name,
                "analysis": analysis,
            })

        except Exception as error:
            # One job failure must not stop processing other jobs.
            results.append({
                "job": job_name,
                "status": "failed",
                "error": str(error),
            })

    successful = sum(
        1 for result in results
        if result["status"] == "success"
    )

    failed = sum(
        1 for result in results
        if result["status"] == "failed"
    )

    skipped = sum(
        1 for result in results
        if result["status"] == "skipped"
    )

    return {
        "status": "completed",
        "total_failed_jobs_discovered": len(failed_jobs),
        "successful_analyses": successful,
        "failed_analyses": failed,
        "skipped_jobs": skipped,
        "results": results,
    }

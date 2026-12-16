
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

REPORTS_DIR = BASE_DIR / "reports" / "structured_analysis"

API_URL = "http://localhost:8000"


# --------------------------------------------------
# STREAMLIT PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI DevOps Incident Assistant",
    page_icon="🤖",
    layout="wide",
)


# --------------------------------------------------
# LOAD INCIDENT REPORTS
# --------------------------------------------------

@st.cache_data(ttl=10)
def load_incidents():
    incidents = []

    if not REPORTS_DIR.exists():
        return incidents

    for report_file in sorted(REPORTS_DIR.glob("*.json")):
        try:
            with report_file.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                continue

            data["_filename"] = report_file.name

            incidents.append(data)

        except (json.JSONDecodeError, OSError) as error:
            st.warning(
                f"Could not load {report_file.name}: {error}"
            )

    return incidents


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🤖 AI DevOps Incident Assistant")

st.caption(
    "Jenkins • Ollama LLM • RAG • Incident Intelligence"
)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.header("Dashboard Controls")

if st.sidebar.button("🔄 Refresh incidents"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.write("Reports directory:")

st.sidebar.code(str(REPORTS_DIR))


# --------------------------------------------------
# JENKINS INCIDENT ANALYSIS
# --------------------------------------------------

st.subheader("Jenkins Incident Analysis")

if st.button(
    "🚀 Analyze Failed Jenkins Jobs",
    type="primary",
    use_container_width=True,
):

    try:
        with st.spinner(
            "Discovering Jenkins failures and running AI analysis..."
        ):

            response = requests.post(
                f"{API_URL}/incidents/analyze-failed-jobs",
                timeout=900,
            )

            response.raise_for_status()

            result = response.json()

            st.session_state["last_analysis_result"] = result

            # Clear cached reports after analysis
            st.cache_data.clear()

        st.success(
            "Incident analysis workflow completed."
        )

    except requests.exceptions.Timeout:
        st.error(
            "Analysis timed out. Check the FastAPI terminal "
            "to verify whether processing is still running."
        )

    except requests.exceptions.ConnectionError:
        st.error(
            "Could not connect to FastAPI. "
            "Make sure the backend is running on port 8000."
        )

    except requests.exceptions.RequestException as error:
        st.error(f"API request failed: {error}")

    except ValueError as error:
        st.error(f"Invalid API response: {error}")


# --------------------------------------------------
# LATEST ANALYSIS EXECUTION
# --------------------------------------------------

if "last_analysis_result" in st.session_state:

    result = st.session_state["last_analysis_result"]

    st.markdown("### Latest Analysis Execution")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Discovered",
        result.get("total_failed_jobs_discovered", 0),
    )

    col2.metric(
        "Successful",
        result.get("successful_analyses", 0),
    )

    col3.metric(
        "Failed",
        result.get("failed_analyses", 0),
    )

    col4.metric(
        "Skipped",
        result.get("skipped_jobs", 0),
    )

    with st.expander("View execution details"):

        for item in result.get("results", []):
            st.write(
                f"**{item.get('job', 'Unknown')}** "
                f"— {item.get('status', 'Unknown')}"
            )

            if item.get("reason"):
                st.caption(item["reason"])

        st.json(result)

st.divider()


# --------------------------------------------------
# LOAD LATEST INCIDENTS
# --------------------------------------------------

incidents = load_incidents()


# --------------------------------------------------
# EMPTY STATE
# --------------------------------------------------

if not incidents:

    st.warning(
        "No incident reports found. "
        "Run the Jenkins incident analysis first."
    )

    st.stop()


# --------------------------------------------------
# SEVERITY COUNTS
# --------------------------------------------------

severity_counts = {
    severity: sum(
        1
        for item in incidents
        if str(
            item.get("severity", "unknown")
        ).lower() == severity
    )
    for severity in [
        "critical",
        "high",
        "medium",
        "low",
    ]
}

total = len(incidents)


# --------------------------------------------------
# SUMMARY METRICS
# --------------------------------------------------

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric("Total Incidents", total)

col2.metric(
    "Critical",
    severity_counts["critical"],
)

col3.metric(
    "High",
    severity_counts["high"],
)

col4.metric(
    "Medium",
    severity_counts["medium"],
)

col5.metric(
    "Low",
    severity_counts["low"],
)

st.divider()


# --------------------------------------------------
# PREPARE INCIDENT DATA
# --------------------------------------------------

table_data = []

for item in incidents:

    root_cause = item.get("root_cause", {})

    if not isinstance(root_cause, dict):
        root_cause = {}

    table_data.append({
        "Incident": item.get(
            "_filename",
            "Unknown",
        ),
        "Category": item.get(
            "category",
            "Unknown",
        ),
        "Severity": str(
            item.get("severity", "unknown")
        ).upper(),
        "Root Cause Status": root_cause.get(
            "status",
            "Unknown",
        ),
        "Confidence": item.get(
            "confidence",
            "Unknown",
        ),
    })

df = pd.DataFrame(table_data)


# --------------------------------------------------
# INCIDENT OVERVIEW
# --------------------------------------------------

st.subheader("Incident Overview")

chart_col1, chart_col2 = st.columns(2)


# Severity chart
with chart_col1:

    st.markdown("**Severity Distribution**")

    severity_df = pd.DataFrame(
        [
            {
                "Severity": severity.title(),
                "Count": count,
            }
            for severity, count in severity_counts.items()
            if count > 0
        ]
    )

    if not severity_df.empty:

        fig = px.pie(
            severity_df,
            names="Severity",
            values="Count",
            hole=0.45,
            title="Incidents by Severity",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )

    else:
        st.info("No severity data available.")


# Category chart
with chart_col2:

    st.markdown("**Incident Categories**")

    category_df = (
        df["Category"]
        .value_counts()
        .reset_index()
    )

    category_df.columns = [
        "Category",
        "Count",
    ]

    fig = px.bar(
        category_df,
        x="Count",
        y="Category",
        orientation="h",
        text="Count",
        title="Incidents by Category",
    )

    fig.update_layout(
        yaxis={
            "categoryorder": "total ascending"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )

st.divider()


# --------------------------------------------------
# INCIDENT HISTORY
# --------------------------------------------------

st.subheader("Incident History")

severity_filter = st.selectbox(
    "Filter by severity",
    [
        "All",
        "CRITICAL",
        "HIGH",
        "MEDIUM",
        "LOW",
    ],
)

filtered_df = df.copy()

if severity_filter != "All":

    filtered_df = filtered_df[
        filtered_df["Severity"] == severity_filter
    ]

st.dataframe(
    filtered_df,
    use_container_width=True,
    hide_index=True,
)

st.divider()


# --------------------------------------------------
# INCIDENT INVESTIGATION
# --------------------------------------------------

st.subheader("Incident Investigation")

incident_options = {
    item["_filename"]: item
    for item in incidents
}

selected_incident = st.selectbox(
    "Select an incident",
    list(incident_options.keys()),
)

selected = incident_options[selected_incident]

root_cause = selected.get("root_cause", {})

if not isinstance(root_cause, dict):
    root_cause = {}


# --------------------------------------------------
# INCIDENT METRICS
# --------------------------------------------------

detail_col1, detail_col2, detail_col3 = st.columns(3)

detail_col1.metric(
    "Final Severity",
    str(
        selected.get("severity", "Unknown")
    ).upper(),
)

detail_col2.metric(
    "AI Severity",
    str(
        selected.get("ai_severity", "Not recorded")
    ).upper(),
)

detail_col3.metric(
    "Confidence",
    str(
        selected.get("confidence", "Unknown")
    ).upper(),
)


# --------------------------------------------------
# INCIDENT SUMMARY
# --------------------------------------------------

st.markdown("### Incident Summary")

st.write(
    selected.get(
        "incident_summary",
        "Not available",
    )
)


# --------------------------------------------------
# ROOT CAUSE
# --------------------------------------------------

st.markdown("### Root Cause")

st.write(
    root_cause.get(
        "description",
        "Not available",
    )
)

st.write(
    f"**Root Cause Status:** "
    f"{root_cause.get('status', 'Unknown')}"
)


# --------------------------------------------------
# SEVERITY ASSESSMENT
# --------------------------------------------------

st.markdown("### Severity Assessment")

st.write(
    selected.get(
        "severity_reason",
        "Not available",
    )
)


# --------------------------------------------------
# EVIDENCE
# --------------------------------------------------

st.markdown("### Evidence")

evidence = selected.get("evidence", [])

if evidence:

    for item in evidence:
        st.markdown(f"- {item}")

else:
    st.info("No evidence available.")


# --------------------------------------------------
# TROUBLESHOOTING
# --------------------------------------------------

st.markdown("### Troubleshooting Steps")

steps = selected.get(
    "troubleshooting_steps",
    [],
)

if steps:

    for step in steps:
        st.markdown(f"- {step}")

else:
    st.info("No troubleshooting steps available.")


# --------------------------------------------------
# REMEDIATION
# --------------------------------------------------

st.markdown("### Recommended Remediation")

remediation = selected.get(
    "remediation",
    [],
)

if remediation:

    for action in remediation:
        st.markdown(f"- {action}")

else:
    st.info("No remediation recommendations available.")


# --------------------------------------------------
# PREVENTION
# --------------------------------------------------

st.markdown("### Prevention")

prevention = selected.get(
    "prevention",
    [],
)

if prevention:

    for action in prevention:
        st.markdown(f"- {action}")

else:
    st.info("No prevention recommendations available.")


# --------------------------------------------------
# COMPLETE JSON REPORT
# --------------------------------------------------

with st.expander("View complete JSON report"):

    st.json(selected)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "AI DevOps Incident Assistant | "
    "Local Ollama-powered analysis"
)

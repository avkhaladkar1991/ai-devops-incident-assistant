# AI-Powered DevOps Incident Assistant

An AI-assisted incident troubleshooting proof of concept that connects to Jenkins, collects failed-build console logs, sanitizes sensitive values, retrieves relevant DevOps runbooks, and uses a locally hosted LLM to produce structured incident analysis.

The goal is to help engineers investigate CI/CD failures faster while keeping log analysis and model inference on a local environment.

> **Project status:** Working proof of concept (POC). Validate every AI-generated finding and remediation suggestion before applying it to a real environment. This project does not automatically execute remediation.

## What it does

- Connects to Jenkins using its REST API.
- Discovers failed Jenkins jobs and fetches the latest failed build's console output.
- Sanitizes logs before using them for incident analysis.
- Generates incident reports and avoids reprocessing builds that already have reports.
- Retrieves relevant troubleshooting guidance from Markdown runbooks using RAG.
- Uses Ollama to generate structured incident analysis locally.
- Applies validation and severity-prioritization logic to the analysis.
- Exposes API endpoints through FastAPI.
- Displays incident history and analysis in a Streamlit dashboard.
- Includes a Kubernetes cluster inspection module as an extension point for further development.

## High-level workflow

```mermaid
flowchart TD
    A[Jenkins] --> B[Discover failed jobs]
    B --> C[Fetch console logs]
    C --> D[Sanitize logs]
    D --> E[Generate incident report]
    E --> F[Retrieve relevant runbooks]
    G[Markdown runbooks] --> H[ChromaDB vector store]
    H --> F
    F --> I[Ollama local LLM]
    I --> J[Validate structured analysis]
    J --> K[Severity prioritization]
    K --> L[Incident JSON reports]
    L --> M[FastAPI]
    L --> N[Streamlit dashboard]
```

## Technology stack

| Area | Tools |
|---|---|
| Language | Python |
| CI/CD integration | Jenkins REST API |
| LLM runtime | Ollama |
| LLM | Qwen 2.5 (configurable) |
| Embeddings | Ollama `nomic-embed-text` |
| RAG / vector store | ChromaDB |
| API | FastAPI, Uvicorn |
| Dashboard | Streamlit, Plotly |
| Data validation | Pydantic |
| Kubernetes integration module | Kubernetes Python client |
| Testing | Pytest |

## Repository layout

```text
.
├── app/
│   ├── incident/       # Incident generation, classification and severity logic
│   ├── jenkins/        # Jenkins API client and build-log retrieval
│   ├── kubernetes/     # Kubernetes cluster inspection module
│   ├── llm/            # LLM-based incident analysis
│   ├── rag/            # Runbook ingestion, retrieval and evaluation
│   ├── logs/           # Log preprocessing and sanitization
│   ├── config.py       # Environment and project configuration
│   └── main.py         # FastAPI application
├── dashboard/
│   └── app.py          # Streamlit dashboard
├── k8s/                # Kubernetes sample manifests
├── runbooks/           # Markdown troubleshooting runbooks
├── tests/              # Automated tests
├── .env.example        # Environment variable template
└── requirements.txt    # Python dependencies
```

## Prerequisites

- Python 3.13 (or a compatible Python version for the pinned dependencies)
- [Ollama](https://ollama.com/) installed and running
- Jenkins reachable from the machine running this project
- A Jenkins username and API token if your Jenkins instance requires authentication

The project can run locally. No hosted LLM API key is required when using Ollama.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/avkhaladkar1991/ai-devops-incident-assistant.git
cd ai-devops-incident-assistant
```

### 2. Create and activate a virtual environment

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

The dashboard imports Streamlit, pandas and Plotly. If they are not already installed in your environment, install them with:

```bash
pip install streamlit pandas plotly
```

For running the test suite, install Pytest if it is not already available:

```bash
pip install pytest
```

### 4. Configure environment variables

Copy the example file:

```bash
cp .env.example .env
```

Edit `.env` and set your Jenkins details:

```dotenv
JENKINS_URL=http://localhost:8080
JENKINS_USERNAME=your_jenkins_username
JENKINS_API_TOKEN=your_jenkins_api_token

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

Use the URL and credentials for your own Jenkins instance. If Jenkins does not require authentication, leave the username and API token empty. Do not commit your real `.env` file or credentials.

### 5. Download the local Ollama models

Start Ollama, then run:

```bash
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

Confirm the models are available:

```bash
ollama list
```

### 6. Ingest the troubleshooting runbooks

From the repository root, run:

```bash
python -m app.rag.runbook_ingestor
```

This reads the Markdown files in `runbooks/`, creates embeddings through Ollama, and stores them in the local ChromaDB database.

## Run the application

Open separate terminal windows, activate the `.venv` in each, and run the services from the repository root.

### Start the FastAPI backend

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- API root: http://localhost:8000/
- Health check: http://localhost:8000/health
- Interactive API documentation: http://localhost:8000/docs

### Start the Streamlit dashboard

```bash
streamlit run dashboard/app.py
```

The dashboard connects to the FastAPI service at `http://localhost:8000`. Keep the backend running while using the dashboard.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Health check |
| GET | `/jenkins/failed-jobs` | Discover failed Jenkins jobs |
| POST | `/incidents/analyze` | Analyze an existing incident report |
| POST | `/incidents/analyze-failed-jobs` | Fetch, sanitize and analyze latest failed Jenkins builds |

For request and response schemas, start the API and open [http://localhost:8000/docs](http://localhost:8000/docs).

## Run tests

From the repository root:

```bash
pytest -q
```

## Data and security notes

- Keep Jenkins credentials in the local `.env` file. Never commit secrets, API tokens, or passwords.
- Review sanitized output before sharing logs externally.
- Logs, generated reports and the local ChromaDB database are runtime data; they should not be committed.
- AI-generated root causes and recommendations are suggestions, not authoritative diagnoses. Confirm them against the actual system state.
- Test any proposed remediation in a safe environment and obtain the appropriate human approval before applying it.

## Current scope and roadmap

The current POC focuses on Jenkins failed-build analysis, local LLM-based incident reasoning, runbook retrieval, structured reports and dashboard visibility.

Potential next steps:

- Expand Kubernetes inspection and correlate cluster events with Jenkins failures.
- Improve incident evidence extraction and evaluation against a larger set of real-world test cases.
- Add human-approved remediation workflows, for example through Ansible Automation Platform.
- Add CI automation and more integration tests.

## Contributing

Contributions and suggestions are welcome. For significant changes, open a pull request so the change can be reviewed before it is merged into `main`.

## License

No license has been specified yet. Unless a license is added, the repository is published without an explicit open-source license.


import pytest

from app.rag.retriever import retrieve_runbooks


TEST_CASES = [
    (
        "Jenkins pipeline failed because npm command was not found",
        "nodejs-troubleshooting.md",
    ),
    (
        "Jenkins agent cannot execute docker command",
        "docker-troubleshooting.md",
    ),
    (
        "Docker build failed to calculate checksum because the source path /src was not found in the Docker build context",
        "docker-troubleshooting.md",
    ),
    (
        "Git checkout failed because Jenkins could not find the branch",
        "git-troubleshooting.md",
    ),
    (
        "Maven build failed because pom.xml is empty",
        "maven-troubleshooting.md",
    ),
]


@pytest.mark.parametrize("query, expected_runbook", TEST_CASES)
def test_expected_runbook_is_retrieved(query, expected_runbook):
    results = retrieve_runbooks(
        query,
        top_k=3,
        max_distance=0.70,
    )

    assert results, f"No runbooks retrieved for query: {query}"

    retrieved_sources = [result["source"] for result in results]

    assert expected_runbook in retrieved_sources, (
        f"Expected {expected_runbook}, "
        f"but retrieved {retrieved_sources}"
    )


@pytest.mark.parametrize("query, expected_runbook", TEST_CASES)
def test_expected_runbook_is_top_result(query, expected_runbook):
    results = retrieve_runbooks(
        query,
        top_k=3,
        max_distance=0.70,
    )

    assert results, f"No runbooks retrieved for query: {query}"

    assert results[0]["source"] == expected_runbook, (
        f"Expected {expected_runbook} as top result, "
        f"got {results[0]['source']}"
    )


from unittest.mock import patch, MagicMock

from app.rag.retriever import retrieve_runbooks


@patch("app.rag.retriever.get_chroma_collection")
def test_empty_knowledge_base(mock_get_collection):
    mock_collection = MagicMock()
    mock_collection.count.return_value = 0
    mock_get_collection.return_value = mock_collection

    results = retrieve_runbooks("unrelated query")

    assert results == []
    mock_collection.query.assert_not_called()


@patch("app.rag.retriever.generate_embedding")
@patch("app.rag.retriever.get_chroma_collection")
def test_no_results_within_distance_threshold(
    mock_get_collection,
    mock_generate_embedding,
):
    mock_collection = MagicMock()
    mock_collection.count.return_value = 2
    mock_get_collection.return_value = mock_collection

    mock_generate_embedding.return_value = [0.1, 0.2]

    mock_collection.query.return_value = {
        "documents": [["Docker troubleshooting", "Git troubleshooting"]],
        "metadatas": [
            [
                {"source": "docker-troubleshooting.md", "chunk_index": 0},
                {"source": "git-troubleshooting.md", "chunk_index": 0},
            ]
        ],
        "distances": [[0.85, 0.92]],
    }

    results = retrieve_runbooks(
        "some unrelated query",
        max_distance=0.70,
    )

    assert results == []


@patch("app.rag.retriever.generate_embedding")
@patch("app.rag.retriever.get_chroma_collection")
def test_only_relevant_chunks_are_returned(
    mock_get_collection,
    mock_generate_embedding,
):
    mock_collection = MagicMock()
    mock_collection.count.return_value = 3
    mock_get_collection.return_value = mock_collection

    mock_generate_embedding.return_value = [0.1, 0.2]

    mock_collection.query.return_value = {
        "documents": [[
            "Docker troubleshooting",
            "Git troubleshooting",
            "Maven troubleshooting",
        ]],
        "metadatas": [[
            {"source": "docker-troubleshooting.md", "chunk_index": 0},
            {"source": "git-troubleshooting.md", "chunk_index": 0},
            {"source": "maven-troubleshooting.md", "chunk_index": 0},
        ]],
        "distances": [[0.35, 0.85, 0.90]],
    }

    results = retrieve_runbooks(
        "Docker command not found",
        max_distance=0.70,
    )

    assert len(results) == 1
    assert results[0]["source"] == "docker-troubleshooting.md"
    assert results[0]["distance"] == 0.35

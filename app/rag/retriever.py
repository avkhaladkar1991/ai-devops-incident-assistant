
from app.rag.runbook_ingestor import (
    generate_embedding,
    get_chroma_collection,
)


# ChromaDB returns distances; lower means more similar.
# Start with 0.45 and tune after testing your runbooks.
MAX_DISTANCE = 0.70


def retrieve_runbooks(query, top_k=3, max_distance=MAX_DISTANCE):
    """Retrieve relevant runbook chunks using semantic similarity."""

    collection = get_chroma_collection()

    if collection.count() == 0:
        print("Knowledge base is empty.")
        return []

    query_embedding = generate_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    retrieved_chunks = []

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances,
    ):
        if distance > max_distance:
            continue

        retrieved_chunks.append({
            "document": document,
            "source": metadata.get("source"),
            "chunk_index": metadata.get("chunk_index"),
            "distance": distance,
        })

    return retrieved_chunks


def print_results(query, results):
    """Display retrieved runbook chunks."""

    print("=" * 80)
    print("SEARCH QUERY")
    print("=" * 80)
    print(query)

    print("\nRETRIEVED RUNBOOK CHUNKS")
    print("=" * 80)

    if not results:
        print("No relevant runbook chunks found.")
        return

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print(f"Source: {result['source']}")
        print(f"Chunk: {result['chunk_index']}")
        print(f"Distance: {result['distance']:.4f}")
        print("-" * 60)
        print(result["document"])


if __name__ == "__main__":
    queries = [
        "Jenkins pipeline failed because npm command was not found",
        "Jenkins agent cannot execute docker command",
        "Docker build failed to calculate checksum because the source path /src was not found in the Docker build context",
        "Git checkout failed because Jenkins could not find the branch",
        "Maven build failed because pom.xml is empty",
    ]

    for query in queries:
        results = retrieve_runbooks(query, top_k=3)
        print_results(query, results)

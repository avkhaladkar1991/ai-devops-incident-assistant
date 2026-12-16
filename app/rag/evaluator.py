
from app.rag.retriever import retrieve_runbooks


TEST_CASES = [
    {
        "query": "Jenkins pipeline failed because npm command was not found",
        "expected": "nodejs-troubleshooting.md",
    },
    {
        "query": "Jenkins agent cannot execute docker command",
        "expected": "docker-troubleshooting.md",
    },
    {
        "query": (
            "Docker build failed to calculate checksum because "
            "the source path /src was not found in the Docker build context"
        ),
        "expected": "docker-troubleshooting.md",
    },
    {
        "query": "Git checkout failed because Jenkins could not find the branch",
        "expected": "git-troubleshooting.md",
    },
    {
        "query": "Maven build failed because pom.xml is empty",
        "expected": "maven-troubleshooting.md",
    },
]


def evaluate_retrieval():
    """Evaluate RAG retrieval using Top-1, Top-3 and MRR."""

    total = len(TEST_CASES)

    top1_correct = 0
    top3_correct = 0
    reciprocal_rank_sum = 0.0

    print("=" * 80)
    print("RAG RETRIEVAL EVALUATION")
    print("=" * 80)

    for index, case in enumerate(TEST_CASES, start=1):
        query = case["query"]
        expected = case["expected"]

        results = retrieve_runbooks(
            query,
            top_k=3,
            max_distance=0.70,
        )

        retrieved_sources = [
            result["source"] for result in results
        ]

        rank = None

        for position, source in enumerate(retrieved_sources, start=1):
            if source == expected:
                rank = position
                break

        if rank == 1:
            top1_correct += 1

        if rank is not None and rank <= 3:
            top3_correct += 1
            reciprocal_rank_sum += 1 / rank

        print(f"\nTest case: {index}")
        print(f"Expected: {expected}")
        print(f"Retrieved: {retrieved_sources}")
        print(f"Correct rank: {rank if rank else 'Not found'}")

    top1_accuracy = top1_correct / total
    top3_accuracy = top3_correct / total
    mrr = reciprocal_rank_sum / total

    print("\n" + "=" * 80)
    print("EVALUATION RESULTS")
    print("=" * 80)

    print(f"Total queries: {total}")
    print(f"Top-1 accuracy: {top1_accuracy:.2%}")
    print(f"Top-3 accuracy: {top3_accuracy:.2%}")
    print(f"Mean Reciprocal Rank (MRR): {mrr:.4f}")


if __name__ == "__main__":
    evaluate_retrieval()

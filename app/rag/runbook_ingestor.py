
import hashlib

import chromadb
import requests

from app import config


# Chunking configuration
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

# ChromaDB configuration
COLLECTION_NAME = "devops_runbooks"


def load_runbooks():
    """Load all Markdown runbooks."""

    documents = []

    for file_path in config.RUNBOOKS_DIR.glob("*.md"):
        content = file_path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        documents.append({
            "filename": file_path.name,
            "content": content,
        })

    return documents


def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Split text into overlapping chunks."""

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def generate_embedding(text):
    """Generate an embedding using Ollama."""

    url = f"{config.OLLAMA_BASE_URL}/api/embed"

    response = requests.post(
        url,
        json={
            "model": config.OLLAMA_EMBEDDING_MODEL,
            "input": text,
        },
        timeout=120,
    )

    response.raise_for_status()

    result = response.json()

    return result["embeddings"][0]


def get_chroma_collection():
    """Initialize persistent ChromaDB and return collection."""

    client = chromadb.PersistentClient(
        path=str(config.CHROMA_DIR)
    )

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "DevOps troubleshooting runbooks"
        },
    )


def ingest_runbooks():
    """Refresh runbook chunks in ChromaDB."""

    runbooks = load_runbooks()

    if not runbooks:
        print("No runbooks found.")
        return

    print(f"Found {len(runbooks)} runbooks.\n")

    collection = get_chroma_collection()
    total_chunks = 0

    for runbook in runbooks:
        filename = runbook["filename"]
        content = runbook["content"]

        chunks = chunk_text(content)

        print(f"Processing: {filename}")
        print(f"Chunks created: {len(chunks)}")

        # Delete previous chunks belonging to this runbook.
        collection.delete(
            where={"source": filename}
        )

        for index, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(
                f"{filename}:{index}".encode("utf-8")
            ).hexdigest()

            embedding = generate_embedding(chunk)

            collection.upsert(
                ids=[chunk_id],
                documents=[chunk],
                embeddings=[embedding],
                metadatas=[{
                    "source": filename,
                    "chunk_index": index,
                }],
            )

            total_chunks += 1

        print("Stored in ChromaDB.")
        print("-" * 50)

    print("\nRunbook ingestion completed.")
    print(f"Chunks processed: {total_chunks}")
    print(f"Total chunks in collection: {collection.count()}")


if __name__ == "__main__":
    ingest_runbooks()

"""Save precomputed text vectors and their page information in Chroma."""

import argparse
import json
from pathlib import Path

import chromadb


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATABASE_FOLDER = PROJECT_FOLDER / "data" / "chroma_db"
COLLECTION_NAME = "unibuddy_course_notes"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Store local embeddings, text, and page details in Chroma."
    )
    parser.add_argument(
        "embeddings_path",
        type=Path,
        help="JSON file created by embed_chunks.py",
    )
    args = parser.parse_args()

    try:
        embedding_data = json.loads(args.embeddings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        parser.error(f"Could not read embeddings JSON: {error}")

    if not isinstance(embedding_data, dict) or not isinstance(
        embedding_data.get("chunks"), list
    ):
        parser.error("The embeddings file must contain a 'chunks' list.")

    chunks = embedding_data["chunks"]
    if not chunks:
        parser.error("The embeddings file contains no chunks.")

    dimensions = embedding_data.get("dimensions")
    if any(
        not isinstance(chunk, dict)
        or not isinstance(chunk.get("text"), str)
        or not isinstance(chunk.get("embedding"), list)
        or len(chunk["embedding"]) != dimensions
        for chunk in chunks
    ):
        parser.error("Each chunk needs text and a vector matching the declared dimensions.")

    provider = embedding_data.get("provider")
    model = embedding_data.get("model")
    if not isinstance(provider, str) or not isinstance(model, str):
        parser.error("The embeddings file must identify its provider and model.")

    source_name = args.embeddings_path.name
    suffix = ".chunks.embeddings.json"
    if source_name.endswith(suffix):
        source_name = source_name[: -len(suffix)] + ".pdf"

    client = chromadb.PersistentClient(path=str(DATABASE_FOLDER))
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine",
            "embedding_provider": provider,
            "embedding_model": model,
            "embedding_dimensions": dimensions,
        },
    )

    existing_metadata = collection.metadata or {}
    if (
        existing_metadata.get("embedding_provider") != provider
        or existing_metadata.get("embedding_model") != model
        or existing_metadata.get("embedding_dimensions") != dimensions
    ):
        parser.error(
            "This Chroma collection uses a different embedding model. "
            "Keep one model per collection."
        )

    ids = []
    documents = []
    vectors = []
    metadatas = []

    for chunk in chunks:
        page_number = int(chunk["page"])
        chunk_number = int(chunk["chunk"])
        ids.append(f"{source_name}-page-{page_number}-chunk-{chunk_number}")
        documents.append(chunk["text"])
        vectors.append(chunk["embedding"])
        metadatas.append(
            {
                "source": source_name,
                "page": page_number,
                "chunk": chunk_number,
            }
        )

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=vectors,
        metadatas=metadatas,
    )

    print(f"Stored {len(chunks)} chunks in the local Chroma collection.")
    print(f"Total chunks in collection: {collection.count()}")
    print(f"Database files are in: {DATABASE_FOLDER}")


if __name__ == "__main__":
    main()

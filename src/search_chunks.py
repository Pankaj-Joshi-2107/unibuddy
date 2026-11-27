"""Find the closest stored text chunks for a question."""

import argparse
from pathlib import Path
from typing import TypedDict

import chromadb
from fastembed import TextEmbedding


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATABASE_FOLDER = PROJECT_FOLDER / "data" / "chroma_db"
COLLECTION_NAME = "unibuddy_course_notes"
MODEL_NAME = "BAAI/bge-small-en-v1.5"


class SearchResult(TypedDict):
    document: str
    source: str
    page: int
    chunk: int
    distance: float


def retrieve_chunks(question: str, top_k: int = 3) -> list[SearchResult]:
    if not question.strip():
        raise ValueError("Enter a question with at least one character.")
    if top_k <= 0:
        raise ValueError("top-k must be greater than zero.")

    client = chromadb.PersistentClient(path=str(DATABASE_FOLDER))
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except ValueError as error:
        raise RuntimeError(
            "No Chroma collection found. Run store_vectors.py first."
        ) from error

    metadata = collection.metadata or {}
    if (
        metadata.get("embedding_provider") != "local"
        or metadata.get("embedding_model") != MODEL_NAME
    ):
        raise RuntimeError(
            "This search expects vectors made with the local BGE model."
        )

    stored_count = collection.count()
    if stored_count == 0:
        raise RuntimeError(
            "The Chroma collection is empty. Run store_vectors.py first."
        )

    embedding_model = TextEmbedding(model_name=MODEL_NAME, local_files_only=True)
    query_vector = next(embedding_model.query_embed(question)).tolist()

    if len(query_vector) != metadata.get("embedding_dimensions"):
        raise RuntimeError(
            "The question vector does not match the stored vector dimensions."
        )

    result_count = min(top_k, stored_count)
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=result_count,
        include=["documents", "metadatas", "distances"],
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    return [
        {
            "document": document,
            "source": chunk_metadata["source"],
            "page": chunk_metadata["page"],
            "chunk": chunk_metadata["chunk"],
            "distance": distance,
        }
        for document, chunk_metadata, distance in zip(
            documents, metadatas, distances
        )
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Search the local Chroma collection for relevant PDF chunks."
    )
    parser.add_argument("question", help="A question about the PDF")
    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="Number of closest chunks to show (default: 3)",
    )
    args = parser.parse_args()

    try:
        results = retrieve_chunks(args.question, args.top_k)
    except (RuntimeError, ValueError) as error:
        parser.error(str(error))

    print(f"Question: {args.question}")
    print("Closest chunks (smaller cosine distance means closer):")

    for rank, result in enumerate(results, start=1):
        print(
            f"\n{rank}. {result['source']} — "
            f"page {result['page']}, chunk {result['chunk']} "
            f"(distance: {result['distance']:.4f})"
        )
        print(result["document"])


if __name__ == "__main__":
    main()

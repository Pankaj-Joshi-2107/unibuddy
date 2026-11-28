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
    parser.add_argument(
        "--source-name",
        help="PDF filename to show as the source (defaults to the embeddings filename)",
    )
    parser.add_argument(
        "--document-id",
        help="Unique document identifier used to keep chunk IDs separate",
    )
    parser.add_argument(
        "--uploaded-path",
        help="Project-relative path to the PDF uploaded through the browser",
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

    source_name = args.source_name or args.embeddings_path.name
    suffix = ".chunks.embeddings.json"
    if not args.source_name and source_name.endswith(suffix):
        source_name = source_name[: -len(suffix)] + ".pdf"
    if Path(source_name).name != source_name or Path(source_name).suffix.lower() != ".pdf":
        parser.error("--source-name must be a PDF filename, not a path.")
    document_id = args.document_id or source_name
    uploaded_path = args.uploaded_path
    if uploaded_path and Path(uploaded_path).is_absolute():
        parser.error("--uploaded-path must be a project-relative path.")
    if uploaded_path:
        upload_root = (PROJECT_FOLDER / "data" / "uploads").resolve()
        resolved_upload = (PROJECT_FOLDER / uploaded_path).resolve()
        try:
            resolved_upload.relative_to(upload_root)
        except ValueError:
            parser.error("--uploaded-path must point inside data/uploads.")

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
        ids.append(f"{document_id}-page-{page_number}-chunk-{chunk_number}")
        documents.append(chunk["text"])
        vectors.append(chunk["embedding"])
        chunk_metadata = {
            "source": source_name,
            "page": page_number,
            "chunk": chunk_number,
            "document_id": document_id,
        }
        if uploaded_path:
            chunk_metadata["uploaded_path"] = uploaded_path
        metadatas.append(chunk_metadata)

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

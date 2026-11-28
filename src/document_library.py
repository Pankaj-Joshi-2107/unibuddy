"""Read and remove documents stored in the local Chroma collection."""

from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

import chromadb

from search_chunks import COLLECTION_NAME, DATABASE_FOLDER
from document_pipeline import PROJECT_FOLDER, UPLOAD_FOLDER


@dataclass(frozen=True)
class LibraryDocument:
    document_id: str
    name: str
    chunk_count: int
    page_count: int
    is_browser_upload: bool


class _DocumentSummary(TypedDict):
    name: str
    chunk_count: int
    pages: set[int]
    is_browser_upload: bool


def _collection():
    client = chromadb.PersistentClient(path=str(DATABASE_FOLDER))
    try:
        return client.get_collection(COLLECTION_NAME)
    except ValueError:
        return None


def get_library_documents() -> list[LibraryDocument]:
    if not DATABASE_FOLDER.exists():
        return []

    collection = _collection()
    if collection is None:
        return []

    records = collection.get(include=["metadatas"])
    grouped: dict[str, _DocumentSummary] = {}
    for metadata in records.get("metadatas") or []:
        if not isinstance(metadata, dict) or not isinstance(
            metadata.get("source"), str
        ):
            raise RuntimeError(
                "The Chroma library contains a passage without a source filename."
            )

        source_name = metadata["source"]
        document_id = metadata.get("document_id", source_name)
        if not isinstance(document_id, str) or not document_id:
            raise RuntimeError(
                f"The Chroma library has an invalid document ID for {source_name}."
            )

        document = grouped.setdefault(
            document_id,
            {
                "name": source_name,
                "chunk_count": 0,
                "pages": set(),
                "is_browser_upload": bool(metadata.get("uploaded_path")),
            },
        )
        document["chunk_count"] += 1
        if isinstance(metadata.get("page"), int):
            document["pages"].add(metadata["page"])

    return sorted(
        [
            LibraryDocument(
                document_id=document_id,
                name=document["name"],
                chunk_count=document["chunk_count"],
                page_count=len(document["pages"]),
                is_browser_upload=bool(document["is_browser_upload"]),
            )
            for document_id, document in grouped.items()
        ],
        key=lambda document: (document.name.casefold(), document.document_id),
    )


def remove_library_document(document_id: str, source_name: str) -> int:
    if not DATABASE_FOLDER.exists():
        raise RuntimeError("The local Chroma library was not found.")

    collection = _collection()
    if collection is None:
        raise RuntimeError("The local Chroma library was not found.")

    records = collection.get(
        where={"source": source_name},
        include=["metadatas"],
    )
    matched_ids = []
    matched_metadata = []
    for chunk_id, metadata in zip(
        records.get("ids") or [],
        records.get("metadatas") or [],
    ):
        if not isinstance(metadata, dict):
            continue
        stored_document_id = metadata.get("document_id", metadata.get("source"))
        if stored_document_id == document_id:
            matched_ids.append(chunk_id)
            matched_metadata.append(metadata)

    ids = matched_ids
    if not ids:
        return 0

    upload_root = UPLOAD_FOLDER.resolve()
    uploaded_files = set()
    for metadata in matched_metadata:
        uploaded_path = metadata.get("uploaded_path")
        if not isinstance(uploaded_path, str) or not uploaded_path:
            continue

        candidate = (PROJECT_FOLDER / uploaded_path).resolve()
        try:
            candidate.relative_to(upload_root)
        except ValueError as error:
            raise RuntimeError(
                "The saved upload path points outside UniBuddy's upload folder."
            ) from error
        uploaded_files.add(candidate)

    collection.delete(ids=ids)

    for uploaded_file in uploaded_files:
        related_files = (
            uploaded_file,
            uploaded_file.with_suffix(".txt"),
            uploaded_file.with_suffix(".chunks.json"),
            uploaded_file.with_suffix(".chunks.embeddings.json"),
        )
        for path in related_files:
            try:
                path.unlink(missing_ok=True)
            except OSError as error:
                raise RuntimeError(
                    f"Removed {len(ids)} indexed passages, but could not delete "
                    f"the uploaded file or its generated data at '{path}': {error}"
                ) from error

    return len(ids)

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SRC_FOLDER = Path(__file__).resolve().parents[1] / "src"
if str(SRC_FOLDER) not in sys.path:
    sys.path.insert(0, str(SRC_FOLDER))

import store_vectors


class FakeCollection:
    def __init__(self):
        self.metadata = {
            "embedding_provider": "local",
            "embedding_model": "test-model",
            "embedding_dimensions": 2,
        }
        self.upserted = None

    def upsert(self, **kwargs):
        self.upserted = kwargs

    def count(self):
        return len(self.upserted["ids"])


class FakeClient:
    def __init__(self, collection):
        self.collection = collection

    def get_or_create_collection(self, name, metadata):
        return self.collection


class StoreVectorsCliTests(unittest.TestCase):
    def _create_embeddings_file(self, folder: Path) -> Path:
        embeddings_path = folder / "notes.chunks.embeddings.json"
        embeddings_path.write_text(
            json.dumps(
                {
                    "provider": "local",
                    "model": "test-model",
                    "dimensions": 2,
                    "chunks": [
                        {
                            "page": 2,
                            "chunk": 1,
                            "text": "A test passage.",
                            "embedding": [0.1, 0.2],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        return embeddings_path

    def test_supports_unique_document_metadata_for_browser_uploads(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_folder = Path(temporary_directory)
            upload_folder = project_folder / "data" / "uploads"
            upload_folder.mkdir(parents=True)
            database_folder = project_folder / "data" / "chroma_db"
            embeddings_path = self._create_embeddings_file(project_folder)
            collection = FakeCollection()
            arguments = [
                str(embeddings_path),
                "--source-name",
                "Original notes.pdf",
                "--document-id",
                "document-123",
                "--uploaded-path",
                "data/uploads/document-123_notes.pdf",
            ]

            with (
                patch.object(store_vectors, "PROJECT_FOLDER", project_folder),
                patch.object(store_vectors, "DATABASE_FOLDER", database_folder),
                patch.object(
                    store_vectors.chromadb,
                    "PersistentClient",
                    return_value=FakeClient(collection),
                ),
                patch.object(sys, "argv", ["store_vectors.py", *arguments]),
            ):
                store_vectors.main()

        self.assertEqual(collection.upserted["ids"], [
            "document-123-page-2-chunk-1"
        ])
        self.assertEqual(
            collection.upserted["metadatas"],
            [
                {
                    "source": "Original notes.pdf",
                    "page": 2,
                    "chunk": 1,
                    "document_id": "document-123",
                    "uploaded_path": "data/uploads/document-123_notes.pdf",
                }
            ],
        )

    def test_default_cli_source_and_chunk_ids_remain_compatible(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_folder = Path(temporary_directory)
            database_folder = project_folder / "data" / "chroma_db"
            embeddings_path = self._create_embeddings_file(project_folder)
            collection = FakeCollection()

            with (
                patch.object(store_vectors, "PROJECT_FOLDER", project_folder),
                patch.object(store_vectors, "DATABASE_FOLDER", database_folder),
                patch.object(
                    store_vectors.chromadb,
                    "PersistentClient",
                    return_value=FakeClient(collection),
                ),
                patch.object(
                    sys,
                    "argv",
                    ["store_vectors.py", str(embeddings_path)],
                ),
            ):
                store_vectors.main()

        self.assertEqual(
            collection.upserted["ids"],
            ["notes.pdf-page-2-chunk-1"],
        )
        self.assertEqual(
            collection.upserted["metadatas"][0]["source"],
            "notes.pdf",
        )


if __name__ == "__main__":
    unittest.main()

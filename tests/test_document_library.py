import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SRC_FOLDER = Path(__file__).resolve().parents[1] / "src"
if str(SRC_FOLDER) not in sys.path:
    sys.path.insert(0, str(SRC_FOLDER))

import document_library


class FakeCollection:
    def __init__(self, records):
        self.records = records
        self.deleted_ids = []

    def get(self, include=None, where=None):
        records = self.records
        if where:
            records = [
                (chunk_id, metadata)
                for chunk_id, metadata in records
                if metadata.get("source") == where.get("source")
            ]
        return {
            "ids": [chunk_id for chunk_id, _ in records],
            "metadatas": [metadata for _, metadata in records],
        }

    def delete(self, ids):
        self.deleted_ids.extend(ids)


class FakeClient:
    def __init__(self, collection):
        self.collection = collection

    def get_collection(self, name):
        return self.collection


class DocumentLibraryTests(unittest.TestCase):
    def test_groups_indexed_passages_by_document_and_uses_legacy_source_names(self):
        records = [
            ("one", {"source": "course.pdf", "page": 1, "chunk": 1}),
            ("two", {"source": "course.pdf", "page": 2, "chunk": 1}),
            (
                "three",
                {
                    "source": "new.pdf",
                    "document_id": "new-doc",
                    "page": 1,
                    "chunk": 1,
                    "uploaded_path": "data/uploads/new-doc_new.pdf",
                },
            ),
        ]
        collection = FakeCollection(records)

        with tempfile.TemporaryDirectory() as temporary_directory:
            database_folder = Path(temporary_directory) / "chroma_db"
            database_folder.mkdir()
            with (
                patch.object(document_library, "DATABASE_FOLDER", database_folder),
                patch.object(
                    document_library.chromadb,
                    "PersistentClient",
                    return_value=FakeClient(collection),
                ),
            ):
                documents = document_library.get_library_documents()

        self.assertEqual(
            [
                (doc.document_id, doc.name, doc.chunk_count, doc.page_count)
                for doc in documents
            ],
            [
                ("course.pdf", "course.pdf", 2, 2),
                ("new-doc", "new.pdf", 1, 1),
            ],
        )
        self.assertFalse(documents[0].is_browser_upload)
        self.assertTrue(documents[1].is_browser_upload)

    def test_removes_only_the_selected_document_and_its_app_upload_files(self):
        source_name = "course.pdf"
        upload_relative_path = Path("data") / "uploads" / "doc-a_course.pdf"
        records = [
            (
                "doc-a-page-1-chunk-1",
                {
                    "source": source_name,
                    "document_id": "doc-a",
                    "uploaded_path": str(upload_relative_path),
                },
            ),
            (
                "doc-b-page-1-chunk-1",
                {"source": source_name, "document_id": "doc-b"},
            ),
        ]
        collection = FakeCollection(records)

        with tempfile.TemporaryDirectory() as temporary_directory:
            project_folder = Path(temporary_directory)
            upload_folder = project_folder / "data" / "uploads"
            upload_folder.mkdir(parents=True)
            uploaded_pdf = project_folder / upload_relative_path
            generated_text = uploaded_pdf.with_suffix(".txt")
            uploaded_pdf.touch()
            generated_text.touch()
            database_folder = project_folder / "data" / "chroma_db"
            database_folder.mkdir()
            with (
                patch.object(document_library, "PROJECT_FOLDER", project_folder),
                patch.object(document_library, "UPLOAD_FOLDER", upload_folder),
                patch.object(document_library, "DATABASE_FOLDER", database_folder),
                patch.object(
                    document_library.chromadb,
                    "PersistentClient",
                    return_value=FakeClient(collection),
                ),
            ):
                removed_count = document_library.remove_library_document(
                    "doc-a",
                    source_name,
                )

        self.assertEqual(removed_count, 1)
        self.assertEqual(collection.deleted_ids, ["doc-a-page-1-chunk-1"])
        self.assertFalse(uploaded_pdf.exists())
        self.assertFalse(generated_text.exists())


if __name__ == "__main__":
    unittest.main()

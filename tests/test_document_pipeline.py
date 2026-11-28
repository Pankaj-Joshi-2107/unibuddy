import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SRC_FOLDER = Path(__file__).resolve().parents[1] / "src"
if str(SRC_FOLDER) not in sys.path:
    sys.path.insert(0, str(SRC_FOLDER))

import document_pipeline


class ProcessUploadedPdfTests(unittest.TestCase):
    def test_runs_existing_pipeline_steps_and_reports_real_chunk_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_folder = Path(temporary_directory)
            upload_folder = project_folder / "data" / "uploads"
            progress = []
            called_scripts = []

            def run_step(label, script_name, *arguments, on_step=None):
                called_scripts.append(script_name)
                if on_step is not None:
                    on_step(label)
                if script_name == "pdf_to_text.py":
                    Path(arguments[0]).with_suffix(".txt").write_text(
                        "--- Page 1 ---\nCourse introduction\n"
                        "--- Page 3 ---\nImportant idea\n",
                        encoding="utf-8",
                    )
                elif script_name == "chunk_text.py":
                    Path(arguments[0]).with_suffix(".chunks.json").write_text(
                        json.dumps(
                            [
                                {"page": 1, "chunk": 1, "text": "Introduction"},
                                {"page": 3, "chunk": 1, "text": "An idea"},
                            ]
                        ),
                        encoding="utf-8",
                    )

            with (
                patch.object(document_pipeline, "PROJECT_FOLDER", project_folder),
                patch.object(document_pipeline, "UPLOAD_FOLDER", upload_folder),
                patch.object(
                    document_pipeline,
                    "_run_pipeline_step",
                    side_effect=run_step,
                ),
            ):
                result = document_pipeline.process_uploaded_pdf(
                    b"%PDF-1.7\nlocal test bytes",
                    "course notes.pdf",
                    on_step=progress.append,
                )

            self.assertEqual(
                called_scripts,
                [
                    "pdf_to_text.py",
                    "chunk_text.py",
                    "embed_chunks.py",
                    "store_vectors.py",
                ],
            )
            self.assertEqual(progress, list(document_pipeline.PROGRESS_LABELS))
            self.assertEqual(result.name, "course notes.pdf")
            self.assertEqual(result.chunk_count, 2)
            self.assertEqual(result.page_count, 2)
            self.assertTrue((upload_folder / f"{result.document_id}_course-notes.pdf").is_file())

    def test_rejects_non_pdf_data_before_saving_or_processing(self) -> None:
        with patch.object(document_pipeline, "_run_pipeline_step") as run_step:
            with self.assertRaisesRegex(ValueError, "does not look like a PDF"):
                document_pipeline.process_uploaded_pdf(b"not a PDF", "notes.pdf")

        run_step.assert_not_called()

    def test_rejects_a_non_pdf_filename(self) -> None:
        with self.assertRaisesRegex(ValueError, "ends in .pdf"):
            document_pipeline.process_uploaded_pdf(b"%PDF-1.7", "notes.txt")


if __name__ == "__main__":
    unittest.main()

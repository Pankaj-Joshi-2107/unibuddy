"""Run the existing local PDF processing commands for a browser upload."""

import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = PROJECT_FOLDER / "data" / "uploads"

PROGRESS_LABELS = (
    "Extracting selectable PDF text",
    "Splitting text into page-aware passages",
    "Creating local search embeddings",
    "Adding passages to the Chroma library",
)


@dataclass(frozen=True)
class ProcessedDocument:
    document_id: str
    name: str
    chunk_count: int
    page_count: int
    uploaded_path: str


def _uploaded_filename(filename: str) -> tuple[str, str]:
    basename = filename.replace("\\", "/").rsplit("/", 1)[-1]
    basename = re.sub(r"[\x00-\x1f\x7f]", "", basename).strip()
    if not basename or Path(basename).suffix.lower() != ".pdf":
        raise ValueError("Choose a file whose name ends in .pdf.")

    stem = Path(basename).stem
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("._-")
    return basename, (safe_stem[:80] or "document")


def _run_pipeline_step(
    label: str,
    script_name: str,
    *arguments: str,
    on_step: Callable[[str], None] | None = None,
) -> None:
    if on_step is not None:
        on_step(label)

    command = [
        sys.executable,
        str(PROJECT_FOLDER / "src" / script_name),
        *arguments,
    ]
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        command,
        cwd=PROJECT_FOLDER,
        capture_output=True,
        check=False,
        encoding="utf-8",
        errors="replace",
        env=environment,
    )
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(
            f"{label} failed with exit code {result.returncode}."
            + (f"\n{detail}" if detail else "")
        )


def process_uploaded_pdf(
    content: bytes,
    filename: str,
    on_step: Callable[[str], None] | None = None,
) -> ProcessedDocument:
    """Save, process, and index one PDF using the existing CLI pipeline."""
    if not content:
        raise ValueError("The uploaded file is empty.")
    if b"%PDF-" not in content[:1024]:
        raise ValueError("The selected file does not look like a PDF.")

    display_name, safe_stem = _uploaded_filename(filename)
    document_id = hashlib.sha256(
        display_name.casefold().encode("utf-8") + b"\0" + content
    ).hexdigest()[:24]
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    pdf_path = UPLOAD_FOLDER / f"{document_id}_{safe_stem}.pdf"
    pdf_path.write_bytes(content)

    text_path = pdf_path.with_suffix(".txt")
    chunks_path = pdf_path.with_suffix(".chunks.json")
    embeddings_path = pdf_path.with_suffix(".chunks.embeddings.json")
    uploaded_path = str(pdf_path.relative_to(PROJECT_FOLDER))

    _run_pipeline_step(
        PROGRESS_LABELS[0],
        "pdf_to_text.py",
        str(pdf_path),
        on_step=on_step,
    )
    _run_pipeline_step(
        PROGRESS_LABELS[1],
        "chunk_text.py",
        str(text_path),
        on_step=on_step,
    )

    try:
        chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read the generated PDF passages: {error}") from error
    if not isinstance(chunks, list) or not chunks:
        raise ValueError("The PDF contains no selectable text to index.")
    pages = {
        chunk.get("page")
        for chunk in chunks
        if isinstance(chunk, dict) and isinstance(chunk.get("page"), int)
    }
    if len(pages) == 0:
        raise ValueError("The PDF processor did not find any page-aware passages.")

    _run_pipeline_step(
        PROGRESS_LABELS[2],
        "embed_chunks.py",
        str(chunks_path),
        "--provider",
        "local",
        on_step=on_step,
    )
    _run_pipeline_step(
        PROGRESS_LABELS[3],
        "store_vectors.py",
        str(embeddings_path),
        "--source-name",
        display_name,
        "--document-id",
        document_id,
        "--uploaded-path",
        uploaded_path,
        on_step=on_step,
    )

    return ProcessedDocument(
        document_id=document_id,
        name=display_name,
        chunk_count=len(chunks),
        page_count=len(pages),
        uploaded_path=uploaded_path,
    )

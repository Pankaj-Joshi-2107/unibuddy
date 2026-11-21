"""Split page-labeled extracted text into overlapping, page-aware chunks."""

import argparse
import json
from pathlib import Path


def parse_pages(extracted_text: str) -> list[tuple[int, str]]:
    """Read the page labels written by pdf_to_text.py."""
    pages = []
    current_page_number = None
    current_lines = []

    for line in extracted_text.splitlines():
        if line.startswith("--- Page ") and line.endswith(" ---"):
            if current_page_number is not None:
                page_text = "\n".join(current_lines).strip()
                if page_text:
                    pages.append((current_page_number, page_text))

            number_text = line[len("--- Page ") : -len(" ---")]
            try:
                current_page_number = int(number_text)
            except ValueError as error:
                raise ValueError(f"Page label is not a number: {line}") from error
            current_lines = []
        elif current_page_number is not None:
            current_lines.append(line)

    if current_page_number is not None:
        page_text = "\n".join(current_lines).strip()
        if page_text:
            pages.append((current_page_number, page_text))

    if not pages:
        raise ValueError(
            "No page-labeled text found. Run pdf_to_text.py first and use its .txt output."
        )

    return pages


def make_chunks(
    pages: list[tuple[int, str]], chunk_size: int, overlap: int
) -> list[dict[str, int | str]]:
    """Make character-based chunks and keep their source page number."""
    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be zero or more, and smaller than chunk size.")

    chunks = []

    for page_number, page_text in pages:
        start = 0
        chunk_number = 1

        while start < len(page_text):
            end = min(start + chunk_size, len(page_text))
            chunk_text = page_text[start:end].strip()

            if chunk_text:
                chunks.append(
                    {
                        "page": page_number,
                        "chunk": chunk_number,
                        "text": chunk_text,
                    }
                )
                chunk_number += 1

            if end == len(page_text):
                break

            start = end - overlap

    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Split extracted PDF text into page-aware chunks."
    )
    parser.add_argument("text_path", type=Path, help="Page-labeled .txt file from pdf_to_text.py")
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=500,
        help="Maximum characters per chunk (default: 500)",
    )
    parser.add_argument(
        "--overlap",
        type=int,
        default=50,
        help="Characters repeated between chunks on the same page (default: 50)",
    )
    args = parser.parse_args()

    try:
        extracted_text = args.text_path.read_text(encoding="utf-8")
        pages = parse_pages(extracted_text)
        chunks = make_chunks(pages, args.chunk_size, args.overlap)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    output_path = args.text_path.with_suffix(".chunks.json")
    json_text = json.dumps(chunks, ensure_ascii=False, indent=2)

    try:
        output_path.write_text(json_text + "\n", encoding="utf-8")
    except OSError as error:
        parser.error(f"Could not write '{output_path}': {error}")

    print(f"Created {len(chunks)} chunks from {len(pages)} pages.")
    print(f"Saved them to: {output_path}")


if __name__ == "__main__":
    main()

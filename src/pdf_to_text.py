"""Extract selectable text from a PDF and save it beside the PDF."""

import argparse
from pathlib import Path

import pymupdf


def extract_pdf_text(pdf_path: Path) -> str:
    """Return the text from each page, with page labels between pages."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if not pdf_path.is_file():
        raise ValueError(f"This path is not a file: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a file ending in .pdf: {pdf_path}")

    page_sections = []

    try:
        with pymupdf.open(str(pdf_path)) as document:
            for page_number, page in enumerate(document, start=1):
                page_text = page.get_text().strip()
                if page_text:
                    page_sections.append(f"--- Page {page_number} ---\n{page_text}")
    except Exception as error:
        raise ValueError(f"Could not read '{pdf_path}' as a PDF: {error}") from error

    return "\n\n".join(page_sections)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract selectable text from a PDF into a neighboring .txt file."
    )
    parser.add_argument("pdf_path", type=Path, help="Path to the PDF you want to read")
    args = parser.parse_args()

    try:
        text = extract_pdf_text(args.pdf_path)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))

    output_path = args.pdf_path.with_suffix(".txt")

    try:
        output_path.write_text(text, encoding="utf-8")
    except OSError as error:
        parser.error(f"Could not write '{output_path}': {error}")

    if text:
        print(f"Extracted text and saved it to: {output_path}")
    else:
        print("No selectable text was found. This may be a scanned PDF; OCR comes later.")
        print(f"An empty text file was saved to: {output_path}")


if __name__ == "__main__":
    main()

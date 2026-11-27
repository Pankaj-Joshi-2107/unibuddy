"""Answer a question using PDF chunks retrieved from Chroma and local Ollama."""

import argparse
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from search_chunks import SearchResult, retrieve_chunks


OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "llama3.2:3b"
DEFAULT_TOP_K = 5
MAX_COSINE_DISTANCE = 0.5
NO_VERIFIED_ANSWER = (
    "I couldn't verify an answer from the retrieved PDF passages. "
    "Try rephrasing your question."
)
CITATION_PATTERN = re.compile(
    r"\[page\s+(?P<page>\d+)(?:\s*,\s*chunk\s+(?P<chunk>\d+))?\]"
    r"|\[Excerpt\s+\d+\s*;\s*source:\s*(?P<source>[^;\]]+);"
    r"\s*page:\s*(?P<excerpt_page>\d+);\s*chunk:\s*(?P<excerpt_chunk>\d+)\]",
    re.IGNORECASE,
)


def has_relevant_evidence(chunks: list[SearchResult]) -> bool:
    return bool(chunks) and min(
        chunk["distance"] for chunk in chunks
    ) <= MAX_COSINE_DISTANCE


def build_messages(
    question: str, chunks: list[SearchResult]
) -> list[dict[str, str]]:
    if not chunks:
        raise ValueError("No matching PDF chunks were found.")

    excerpts = []
    for rank, chunk in enumerate(chunks, start=1):
        excerpts.append(
            f"[Excerpt {rank}; source: {chunk['source']}; "
            f"page: {chunk['page']}; chunk: {chunk['chunk']}]\n"
            f"{chunk['document']}"
        )

    context = "\n\n".join(excerpts)
    return [
        {
            "role": "system",
            "content": (
                "Inspect every supplied PDF excerpt before deciding whether "
                "it answers the question. If the excerpts support an answer, "
                "write only that answer in 1 or 2 concise sentences. Cite each "
                "factual sentence as [page N, chunk M], using the exact page "
                "and chunk numbers shown. Do not add a preamble, bullet list, "
                "summary, or extra commentary. Do not say you cannot answer "
                "when the excerpts support an answer. Do not invent facts or "
                "citations. If no excerpt contains enough information, reply "
                "exactly: I couldn't verify an answer from the supplied PDF "
                "excerpts."
            ),
        },
        {
            "role": "user",
            "content": f"Question: {question}\n\nPDF excerpts:\n{context}",
        },
    ]


def generate_answer(
    question: str, chunks: list[SearchResult], model: str
) -> str:
    request_body = json.dumps(
        {
            "model": model,
            "messages": build_messages(question, chunks),
            "stream": False,
            "options": {"temperature": 0},
        }
    ).encode("utf-8")
    request = Request(
        OLLAMA_CHAT_URL,
        data=request_body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=180) as response:
            response_text = response.read().decode("utf-8")
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        message = detail or str(error.reason)
        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {message}"
        ) from error
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise RuntimeError(
                "Ollama did not finish within 180 seconds. Try again or use a "
                "smaller model."
            ) from error
        raise RuntimeError(
            "Could not connect to Ollama at http://localhost:11434. "
            "Start Ollama and make sure the model is installed."
        ) from error
    except TimeoutError as error:
        raise RuntimeError(
            "Ollama did not finish within 180 seconds. Try again or use a "
            "smaller model."
        ) from error

    try:
        response_data = json.loads(response_text)
    except json.JSONDecodeError as error:
        raise RuntimeError("Ollama returned an invalid JSON response.") from error

    if not isinstance(response_data, dict):
        raise RuntimeError("Ollama returned an unexpected response.")

    message = response_data.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        raise RuntimeError("Ollama's response did not contain an answer.")

    return message["content"].strip()


def validate_answer(answer: str, chunks: list[SearchResult]) -> str:
    answer = answer.strip()
    citations = list(CITATION_PATTERN.finditer(answer))
    retrieved_pages = {chunk["page"] for chunk in chunks}
    retrieved_page_chunks = {
        (chunk["page"], chunk["chunk"]) for chunk in chunks
    }
    retrieved_source_chunks = {
        (chunk["source"].casefold(), chunk["page"], chunk["chunk"])
        for chunk in chunks
    }

    if not answer or not citations:
        return NO_VERIFIED_ANSWER

    replacements = []
    for citation in citations:
        page = citation.group("page")
        chunk_number = citation.group("chunk")
        source = citation.group("source")

        if source is not None:
            page_number = int(citation.group("excerpt_page"))
            excerpt_chunk = int(citation.group("excerpt_chunk"))
            citation_is_retrieved = (
                source.strip().casefold(),
                page_number,
                excerpt_chunk,
            ) in retrieved_source_chunks
            replacement = f"[page {page_number}, chunk {excerpt_chunk}]"
        else:
            page_number = int(page)
            if chunk_number is not None:
                excerpt_chunk = int(chunk_number)
                citation_is_retrieved = (
                    page_number,
                    excerpt_chunk,
                ) in retrieved_page_chunks
                replacement = citation.group()
            else:
                citation_is_retrieved = page_number in retrieved_pages
                replacement = citation.group()

        if not citation_is_retrieved:
            return NO_VERIFIED_ANSWER
        replacements.append((citation.start(), citation.end(), replacement))

    normalized_answer = answer
    for start, end, replacement in reversed(replacements):
        normalized_answer = (
            normalized_answer[:start]
            + replacement
            + normalized_answer[end:]
        )

    return normalized_answer


def run_question(
    question: str, top_k: int = DEFAULT_TOP_K, model: str = DEFAULT_MODEL
) -> tuple[str, list[SearchResult]]:
    chunks = retrieve_chunks(question, top_k)
    if has_relevant_evidence(chunks):
        answer = generate_answer(question, chunks, model)
        answer = validate_answer(answer, chunks)
    else:
        answer = NO_VERIFIED_ANSWER

    return answer, chunks


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Answer a question using retrieved PDF chunks and Ollama."
    )
    parser.add_argument("question", help="A question about the PDF")
    parser.add_argument(
        "--top-k",
        type=int,
        default=DEFAULT_TOP_K,
        help=f"Number of closest chunks to give the model (default: {DEFAULT_TOP_K})",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Ollama model to use (default: {DEFAULT_MODEL})",
    )
    args = parser.parse_args()

    try:
        answer, chunks = run_question(args.question, args.top_k, args.model)
    except (RuntimeError, ValueError) as error:
        parser.error(str(error))

    print(f"Question: {args.question}\n")
    print(f"Answer:\n{answer}\n")
    print("Retrieved passages:")
    for chunk in chunks:
        print(
            f"- {chunk['source']}, page {chunk['page']}, "
            f"chunk {chunk['chunk']}"
        )


if __name__ == "__main__":
    main()

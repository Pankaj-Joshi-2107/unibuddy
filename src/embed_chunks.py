"""Send text chunks to an embedding model and save the returned vectors."""

import argparse
import json
import os
from pathlib import Path

MODEL_NAME = "text-embedding-3-small"
LOCAL_MODEL_NAME = "BAAI/bge-small-en-v1.5"
PROJECT_FOLDER = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create embeddings for the chunks in a JSON file."
    )
    parser.add_argument(
        "chunks_path",
        type=Path,
        help="JSON file created by chunk_text.py",
    )
    parser.add_argument(
        "--provider",
        choices=("openai", "local"),
        default="openai",
        help="Use the OpenAI API or a local model (default: openai)",
    )
    args = parser.parse_args()

    try:
        chunks = json.loads(args.chunks_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        parser.error(f"Could not read chunk JSON: {error}")

    if not isinstance(chunks, list) or not chunks:
        parser.error("The chunk JSON must contain a non-empty list of chunks.")

    if any(
        not isinstance(chunk, dict)
        or not isinstance(chunk.get("text"), str)
        or not chunk["text"].strip()
        for chunk in chunks
    ):
        parser.error("Each chunk must be an object with non-empty text.")

    input_texts = [chunk["text"] for chunk in chunks]

    if args.provider == "local":
        try:
            from fastembed import TextEmbedding
        except ImportError:
            parser.error(
                "Install local model support with: "
                "python -m pip install -r requirements-local.txt"
            )

        local_model = TextEmbedding(model_name=LOCAL_MODEL_NAME)
        vectors = [vector.tolist() for vector in local_model.embed(input_texts)]
        model_name = LOCAL_MODEL_NAME
        input_tokens = None
    else:
        from dotenv import load_dotenv
        from openai import OpenAI, OpenAIError

        load_dotenv(PROJECT_FOLDER / ".env")
        if not os.getenv("OPENAI_API_KEY"):
            parser.error("Add your OPENAI_API_KEY to the project's .env file first.")

        client = OpenAI()
        try:
            response = client.embeddings.create(model=MODEL_NAME, input=input_texts)
        except OpenAIError as error:
            parser.error(f"The embedding request failed: {error}")

        embedding_results = sorted(response.data, key=lambda item: item.index)
        if len(embedding_results) != len(chunks):
            parser.error("The API returned a different number of vectors than input chunks.")

        for index, result in enumerate(embedding_results):
            if result.index != index:
                parser.error("The API response was missing a chunk result.")

        vectors = [result.embedding for result in embedding_results]
        model_name = MODEL_NAME
        input_tokens = response.usage.prompt_tokens

    if len(vectors) != len(chunks):
        parser.error(
            "The embedding model returned a different number of vectors than input chunks."
        )

    embedded_chunks = []
    for chunk, vector in zip(chunks, vectors):
        embedded_chunks.append(
            {
                **chunk,
                "embedding": vector,
            }
        )

    output_data = {
        "provider": args.provider,
        "model": model_name,
        "dimensions": len(vectors[0]),
        "input_tokens": input_tokens,
        "chunks": embedded_chunks,
    }
    output_path = args.chunks_path.with_suffix(".embeddings.json")

    try:
        output_path.write_text(
            json.dumps(output_data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        parser.error(f"Could not write '{output_path}': {error}")

    print(
        f"Created {len(embedded_chunks)} vectors with "
        f"{output_data['dimensions']} numbers each."
    )
    print(f"Saved them to: {output_path}")
    if input_tokens is not None:
        print(f"Input tokens reported by the API: {input_tokens}")
    else:
        print("The vectors were created locally; no API token usage applies.")


if __name__ == "__main__":
    main()

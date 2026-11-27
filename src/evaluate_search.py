"""Check whether known PDF questions retrieve their expected chunks."""

import argparse
import json
from pathlib import Path

from answer_question import MAX_COSINE_DISTANCE
from search_chunks import retrieve_chunks


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
CASES_PATH = PROJECT_FOLDER / "tests" / "search_cases.json"
DEFAULT_TOP_K = 5


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate UniBuddy retrieval against known question examples."
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=DEFAULT_TOP_K,
        help=f"Number of chunks to retrieve per question (default: {DEFAULT_TOP_K})",
    )
    args = parser.parse_args()

    if args.top_k <= 0:
        parser.error("top-k must be greater than zero.")

    try:
        cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        parser.error(f"Could not read evaluation cases: {error}")

    if not isinstance(cases, list) or not cases:
        parser.error("The evaluation file must contain a non-empty list.")

    answerable_count = 0
    answerable_hits = 0
    unanswerable_count = 0
    threshold_false_positives = 0

    for case in cases:
        question = case["question"]
        expected_chunks = {
            (item["page"], item["chunk"])
            for item in case["expected_chunks"]
        }

        try:
            results = retrieve_chunks(question, args.top_k)
        except (RuntimeError, ValueError) as error:
            parser.error(f"Could not evaluate '{question}': {error}")

        retrieved_chunks = [
            (result["page"], result["chunk"]) for result in results
        ]

        if expected_chunks:
            answerable_count += 1
            matching_rank = next(
                (
                    rank
                    for rank, chunk in enumerate(retrieved_chunks, start=1)
                    if chunk in expected_chunks
                ),
                None,
            )
            if matching_rank is None:
                print(f"MISS: {question}")
            else:
                answerable_hits += 1
                print(f"HIT at rank {matching_rank}: {question}")
        else:
            unanswerable_count += 1
            closest_distance = min(result["distance"] for result in results)
            if closest_distance <= MAX_COSINE_DISTANCE:
                threshold_false_positives += 1
                print(
                    f"THRESHOLD WOULD PASS ({closest_distance:.4f}): "
                    f"{question}"
                )
            else:
                print(
                    f"THRESHOLD WOULD ABSTAIN ({closest_distance:.4f}): "
                    f"{question}"
                )

    print(
        f"\nRetrieval hit rate at {args.top_k}: "
        f"{answerable_hits}/{answerable_count} answerable questions"
    )
    print(
        "Unanswerable questions the distance threshold would pass: "
        f"{threshold_false_positives}/{unanswerable_count}"
    )


if __name__ == "__main__":
    main()

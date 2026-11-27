import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from answer_question import (
    DEFAULT_TOP_K,
    MAX_COSINE_DISTANCE,
    NO_VERIFIED_ANSWER,
    has_relevant_evidence,
    main,
    run_question,
    validate_answer,
)


class ValidateAnswerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.chunks = [
            {
                "document": "The course introduces Python.",
                "source": "course.pdf",
                "page": 1,
                "chunk": 1,
                "distance": 0.12,
            },
            {
                "document": "It also covers functions.",
                "source": "course.pdf",
                "page": 2,
                "chunk": 1,
                "distance": 0.18,
            },
            {
                "document": "AI can reflect bias.",
                "source": "course.pdf",
                "page": 1,
                "chunk": 4,
                "distance": 0.2,
            },
        ]

    def test_keeps_answer_citing_a_retrieved_page(self) -> None:
        answer = "The course introduces Python [page 1]."

        self.assertEqual(validate_answer(answer, self.chunks), answer)

    def test_keeps_answer_citing_page_and_chunk(self) -> None:
        answer = "AI can reflect bias [page 1, chunk 4]."

        self.assertEqual(validate_answer(answer, self.chunks), answer)

    def test_normalizes_model_excerpt_citation(self) -> None:
        answer = (
            "AI can make mistakes "
            "[Excerpt 1; source: course.pdf; page: 1; chunk: 1]."
        )

        self.assertEqual(
            validate_answer(answer, self.chunks),
            "AI can make mistakes [page 1, chunk 1].",
        )

    def test_rejects_excerpt_citation_not_in_retrieved_chunks(self) -> None:
        answer = (
            "It describes biology "
            "[Excerpt 4; source: course.pdf; page: 2; chunk: 4]."
        )

        self.assertEqual(validate_answer(answer, self.chunks), NO_VERIFIED_ANSWER)

    def test_rejects_page_chunk_citation_when_chunk_was_not_retrieved(self) -> None:
        answer = "It describes biology [page 2, chunk 4]."

        self.assertEqual(validate_answer(answer, self.chunks), NO_VERIFIED_ANSWER)

    def test_rejects_answer_without_a_page_citation(self) -> None:
        self.assertEqual(
            validate_answer("The course introduces Python.", self.chunks),
            NO_VERIFIED_ANSWER,
        )

    def test_rejects_answer_citing_a_page_not_retrieved(self) -> None:
        self.assertEqual(
            validate_answer("It covers biology [page 9].", self.chunks),
            NO_VERIFIED_ANSWER,
        )

    def test_rejects_empty_answer(self) -> None:
        self.assertEqual(validate_answer("  ", self.chunks), NO_VERIFIED_ANSWER)

    def test_accepts_close_retrieved_chunks(self) -> None:
        self.assertTrue(has_relevant_evidence(self.chunks))

    def test_rejects_chunks_that_are_all_too_distant(self) -> None:
        unrelated_chunks = [
            {**self.chunks[0], "distance": 0.6324},
            {**self.chunks[1], "distance": 0.6426},
        ]

        self.assertFalse(has_relevant_evidence(unrelated_chunks))

    def test_accepts_a_chunk_exactly_at_the_distance_limit(self) -> None:
        boundary_chunk = [{**self.chunks[0], "distance": MAX_COSINE_DISTANCE}]

        self.assertTrue(has_relevant_evidence(boundary_chunk))

    def test_rejects_no_chunks(self) -> None:
        self.assertFalse(has_relevant_evidence([]))


class AnswerQuestionCliTests(unittest.TestCase):
    def test_default_top_k_retrieves_five_chunks(self) -> None:
        chunks = [
            {
                "document": f"Passage {index}",
                "source": "course.pdf",
                "page": 1,
                "chunk": index,
                "distance": 0.1 * index,
            }
            for index in range(1, DEFAULT_TOP_K + 1)
        ]

        with (
            patch("sys.argv", ["answer_question.py", "What is in the PDF?"]),
            patch("answer_question.retrieve_chunks", return_value=chunks) as retrieve,
            patch(
                "answer_question.generate_answer",
                return_value="The PDF explains this [page 1].",
            ),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            main()

        retrieve.assert_called_once_with("What is in the PDF?", DEFAULT_TOP_K)


class RunQuestionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.chunks = [
            {
                "document": "The course explains AI risks.",
                "source": "course.pdf",
                "page": 1,
                "chunk": 4,
                "distance": 0.3,
            }
        ]

    def test_generates_answer_using_relevant_retrieved_chunks(self) -> None:
        with (
            patch("answer_question.retrieve_chunks", return_value=self.chunks),
            patch(
                "answer_question.generate_answer",
                return_value="AI can make mistakes [page 1, chunk 4].",
            ) as generate,
        ):
            answer, chunks = run_question("What are the risks?")

        self.assertIn("AI can make mistakes", answer)
        self.assertEqual(chunks, self.chunks)
        generate.assert_called_once()

    def test_returns_fallback_without_calling_model_for_distant_chunks(self) -> None:
        distant_chunks = [{**self.chunks[0], "distance": 0.8}]
        with (
            patch("answer_question.retrieve_chunks", return_value=distant_chunks),
            patch("answer_question.generate_answer") as generate,
        ):
            answer, chunks = run_question("What is the capital of Japan?")

        self.assertEqual(answer, NO_VERIFIED_ANSWER)
        self.assertEqual(chunks, distant_chunks)
        generate.assert_not_called()


if __name__ == "__main__":
    unittest.main()

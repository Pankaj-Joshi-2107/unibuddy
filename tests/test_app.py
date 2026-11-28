import unittest
from pathlib import Path
import sys
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "src" / "app.py"
SRC_FOLDER = APP_PATH.parent
if str(SRC_FOLDER) not in sys.path:
    sys.path.insert(0, str(SRC_FOLDER))

import answer_question


class UniBuddyAppTests(unittest.TestCase):
    def test_page_shows_question_controls(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()

        self.assertFalse(app.exception)
        self.assertEqual(len(app.text_input), 1)
        self.assertEqual(len(app.select_slider), 1)
        self.assertIn("Send", [button.label for button in app.button])

    def test_empty_question_shows_a_helpful_warning(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run(timeout=15)
        ask_button = next(
            button for button in app.button if button.label == "Send"
        )
        ask_button.click()
        app.run(timeout=15)

        self.assertFalse(app.exception)
        self.assertEqual([warning.value for warning in app.warning], [
            "Type a question first."
        ])

    def test_suggested_question_fills_the_question_box(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run(timeout=15)
        suggestion = next(
            button
            for button in app.button
            if button.label == "What is the main topic?"
        )
        suggestion.click()
        app.run(timeout=15)

        self.assertFalse(app.exception)
        self.assertEqual(
            app.text_input[0].value,
            "What is the main topic?",
        )

    def test_documents_navigation_shows_the_upload_control(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run(timeout=15)
        app.radio[0].set_value("Documents")
        app.run(timeout=15)

        self.assertFalse(app.exception)
        self.assertEqual(len(app.file_uploader), 1)
        self.assertEqual(app.title[0].value, "Your documents")

    def test_new_conversation_is_added_to_session_history(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run(timeout=15)
        new_chat_button = next(
            button for button in app.button if button.label == "New conversation"
        )
        new_chat_button.click()
        app.run(timeout=15)

        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["conversations"]), 1)
        self.assertEqual(app.session_state["active_view"], "Ask UniBuddy")

    def test_answer_is_saved_with_its_real_sources_and_copy_text(self) -> None:
        chunks = [
            {
                "source": "course.pdf",
                "page": 2,
                "chunk": 1,
                "distance": 0.2,
                "document": "A verified passage.",
            }
        ]
        app = AppTest.from_file(str(APP_PATH)).run(timeout=60)
        app.text_input[0].set_value("What does the course explain?")
        send_button = next(
            button for button in app.button if button.label == "Send"
        )

        with patch.object(
            answer_question,
            "run_question",
            return_value=("A supported answer [page 2, chunk 1].", chunks),
        ):
            send_button.click()
            app.run(timeout=15)

        self.assertFalse(app.exception)
        messages = app.session_state["conversations"][0]["messages"]
        self.assertEqual([message["role"] for message in messages], ["user", "assistant"])
        self.assertEqual(messages[1]["chunks"], chunks)
        self.assertEqual(
            [expander.label for expander in app.expander],
            ["Copy answer", "Sources used (1 passage)"],
        )
        self.assertEqual(
            app.code[0].value,
            "A supported answer [page 2, chunk 1].",
        )


if __name__ == "__main__":
    unittest.main()

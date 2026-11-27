import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "src" / "app.py"


class UniBuddyAppTests(unittest.TestCase):
    def test_page_shows_question_controls(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()

        self.assertFalse(app.exception)
        self.assertEqual(len(app.text_input), 1)
        self.assertEqual(len(app.select_slider), 1)
        self.assertEqual(len(app.button), 1)

    def test_empty_question_shows_a_helpful_warning(self) -> None:
        app = AppTest.from_file(str(APP_PATH)).run()
        app.button[0].click()
        app.run()

        self.assertFalse(app.exception)
        self.assertEqual([warning.value for warning in app.warning], [
            "Type a question first."
        ])


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import patch
from pathlib import Path
from streamlit.testing.v1 import AppTest

from app import pdf_bytes
from agent import build_agent
from setting import model


class InterfaceTests(unittest.TestCase):
    def test_pdf(self):
        data = pdf_bytes("Summary\nاردو\nhttps://example.org")
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertIn(b"%%EOF", data)

    def test_agent_builds(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": "offline-test"}):
            model.cache_clear()
            try:
                self.assertTrue(callable(build_agent().invoke))
            finally:
                model.cache_clear()

    @patch("search.Session.post")
    @patch("summarizer.generate", return_value="Demo notes [S1]")
    @patch("app.generate", return_value="Comparison")
    @patch("agent.generate", return_value="Answer")
    @patch.dict("os.environ", {"TAVILY_API_KEY": "offline-test"})
    def test_ui(self, chat, compare, summary, post):
        post.return_value.json.return_value = {
            "results": [{"content": "demo text", "url": "https://example.org"}]}
        ui = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=60).run()
        self.assertFalse(ui.exception)
        ui.text_area[0].set_value("first topic\nsecond topic")
        ui.button[0].click().run()
        self.assertFalse(ui.exception)
        self.assertFalse(ui.error)
        self.assertFalse(ui.warning)
        self.assertEqual(len(ui.session_state["results"]), 2)
        self.assertEqual(len(ui.get("download_button")), 2)
        # The script runs in its own module, so patch the model used by its generate function.
        with patch("setting.model") as llm:
            llm.return_value.invoke.return_value.text = "Comparison"
            ui.button[1].click().run()
            self.assertEqual(ui.session_state["comparison"], "Comparison")
        ui.chat_input[0].set_value("What did they say?").run()
        self.assertFalse(ui.exception)
        self.assertEqual(ui.session_state["history"][-1]["content"], "Answer")
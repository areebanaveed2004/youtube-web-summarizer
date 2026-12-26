"""Offline regression tests. No provider credentials or downloads required."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

from main_graph import payload, top_level_graph, render
from transcriber import _extract_video_id, whisper_transcribe
from summarizer import summarize
from tools import search_and_summarize
from agent import follow_up

URL = "https://youtu.be/abcdefghijk"


@patch.dict(os.environ, {"CACHE_HOURS": "0", "TAVILY_API_KEY": "fake"})
class Tests(unittest.TestCase):
    def test_urls(self):
        for prefix in ("youtu.be/", "youtube.com/shorts/", "www.youtube.com/live/",
                       "m.youtube.com/watch?v=", "youtube.com/embed/"):
            self.assertEqual(_extract_video_id(prefix + "abcdefghijk"), "abcdefghijk")
        for invalid in ("", "https://fake-youtube.com/watch?v=abcdefghijk", "youtu.be/abc"):
            with self.assertRaises(ValueError):
                payload(invalid)

    @patch("summarizer.generate", return_value="Notes [65s]")
    @patch("transcriber.YouTubeTranscriptApi")
    def test_caption_first(self, api, generate):
        track = Mock(is_generated=False, language_code="en")
        track.fetch.return_value = [SimpleNamespace(start=65.2, text="Hello")]
        api.return_value.list.return_value = [track]
        result = top_level_graph.invoke(payload(URL))
        api.return_value.list.assert_called_once_with("abcdefghijk")
        self.assertEqual(result["transcript_source"], "captions")
        self.assertIn("&t=65s", render(result))
        self.assertEqual(generate.call_count, 1)

    @patch("summarizer.generate", return_value="ok")
    @patch("gemini_video.generate", return_value="video notes")
    @patch("video_graph.try_captions", return_value={"errors": ["missing captions"]})
    def test_fallback_and_cache(self, captions, gemini, summary):
        with tempfile.TemporaryDirectory() as folder, patch("video_graph.ROOT", Path(folder)), \
                patch.dict(os.environ, {"CACHE_HOURS": "24"}):
            for _ in range(2):
                result = top_level_graph.invoke(payload(URL))
                self.assertEqual(result["transcript_source"], "gemini")
            self.assertEqual(captions.call_count, 1)
            self.assertEqual(gemini.call_count, 1)
            top_level_graph.invoke(payload(URL, visual=True))
            self.assertEqual(captions.call_count, 1)

    @patch("video_graph.try_captions", return_value={"errors": ["no captions"]})
    @patch("gemini_video.generate", side_effect=TimeoutError)
    @patch("transcriber.download_audio", side_effect=FileNotFoundError)
    @patch("summarizer.generate")
    def test_cleanup_and_failure(self, summary, download, gemini, captions):
        result = top_level_graph.invoke(payload(URL))
        self.assertFalse(Path(download.call_args.args[1]).exists())
        self.assertIn("FileNotFoundError", render(result))
        self.assertEqual(len(result["errors"]), 3)
        summary.assert_not_called()

    @patch("search.Session.post", side_effect=TimeoutError)
    def test_tool_reports_error(self, post):
        answer = search_and_summarize.invoke({"topic": "test"})
        self.assertIn("TimeoutError", answer)

    @patch("search.Session.post")
    @patch("summarizer.generate", return_value="Evidence [S1] [S9]")
    def test_search(self, generate, post):
        post.return_value.json.return_value = {"results": [{"content": "test", "url": "https://example.org"}]}
        result = render(top_level_graph.invoke(payload("topic")))
        self.assertIn("https://example.org", result)
        self.assertNotIn("[S9]", result)
        self.assertEqual(generate.call_count, 1)

    @patch("summarizer.generate", return_value="notes")
    def test_long(self, generate):
        self.assertEqual(summarize({"combined_text": "a"*24001})["final_bullets"], "notes")
        self.assertEqual(generate.call_count, 4)

    @patch("agent.generate", return_value="answer")
    def test_follow_up(self, generate):
        follow_up("why?", [{"transcript_text": "source text"}], ["chat-history-marker-123"], "Urdu")
        for term in ("source text", "chat-history-marker-123", "why?"):
            self.assertIn(term, generate.call_args.args[0])
            self.assertNotIn(term, generate.call_args.kwargs["system_prompt"])
        self.assertIn("Write in Urdu", generate.call_args.kwargs["system_prompt"])


if __name__ == "__main__":
    unittest.main()
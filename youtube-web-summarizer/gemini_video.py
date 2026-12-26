from prompts import VIDEO_EXTRACTION_PROMPT
from setting import generate, failure


def gemini_extract(state):
    try:
        text = generate([
            {"type": "media", "file_uri": state["youtube_url"], "mime_type": "video/mp4"},
        ], system_prompt=VIDEO_EXTRACTION_PROMPT)
        if text.strip().upper().startswith("UNAVAILABLE"):
            raise ValueError("Inaccessible video")
        return {"transcript_text": text, "transcript_source": "gemini"}
    except Exception as exc:
        return failure(state, "Gemini video", exc)
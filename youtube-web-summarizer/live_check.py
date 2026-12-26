"""Opt-in live checks. Uses provider quota and a short public YouTube clip."""
import logging
import os
import sys

logging.disable(logging.CRITICAL)
os.environ["CACHE_HOURS"] = "0"
from main_graph import payload, top_level_graph
from transcriber import parse_video_id, try_captions, whisper_transcribe
from gemini_video import gemini_extract
from summarizer import summarize
from setting import generate

video = parse_video_id(payload("https://youtu.be/jNQXAC9IVRw"))


def check(name):
    if name == "web":
        result = top_level_graph.invoke(payload("NASA Mars Perseverance rover landing date"))
        print("Web sources", len(result.get("sources", [])))
    elif name == "video":
        result = top_level_graph.invoke(video)
    elif name in ("captions", "visual", "audio"):
        result = {"captions": try_captions, "visual": gemini_extract,
                  "audio": whisper_transcribe}[name](video)
        if result.get("transcript_text"):
            result.update(summarize({**video, **result}))
    elif name == "model":
        print("Gemini", generate("Ping", system_prompt="Reply with only OK.")[:20])
        return True
    else:
        raise ValueError("unknown check")
    print(name, result.get("errors", []), result.get("transcript_source", ""),
          len(result.get("transcript_text", "")), repr(result.get("final_bullets", "")[:220]))
    return bool(result.get("final_bullets"))


if __name__ == "__main__":
    passed = True
    for name in sys.argv[1:] or ["web", "video", "audio"]:
        try:
            passed &= check(name)
        except Exception as exc:
            print(name, type(exc).__name__)
            passed = False
    sys.exit(0 if passed else 1)
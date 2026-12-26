"""Captions first by default. Visual mode gives Gemini the first attempt."""
import json
import os
import time
from tempfile import NamedTemporaryFile

from langgraph.graph import StateGraph, END

from gemini_video import gemini_extract
from setting import ROOT
from state import VideoState
from summarizer import summarizer_subgraph
from transcriber import parse_video_id, try_captions, whisper_transcribe


def extract(state):
    visual = state.get("visual", False)
    cache = ROOT / ".cache" / f"{state['video_id']}-{int(visual)}.json"
    ttl = int(os.getenv("CACHE_HOURS", "24")) * 3600
    try:
        if ttl > 0 and time.time() - cache.stat().st_mtime < ttl:
            data = json.loads(cache.read_text(encoding="utf8"))
            if isinstance(data, dict) and isinstance(data.get("transcript_text"), str) and data["transcript_text"].strip():
                return {k: data[k] for k in ("transcript_text", "transcript_source", "detected_language") if k in data}
    except (OSError, ValueError):
        pass

    steps = [gemini_extract, try_captions] if visual else [try_captions, gemini_extract]
    current = dict(state)
    for step in [*steps, whisper_transcribe]:
        result = step(current)
        current.update(result)
        if result.get("transcript_text"):
            if ttl > 0 and (not visual or result["transcript_source"] == "gemini"):
                try:
                    cache.parent.mkdir(exist_ok=True)
                    with NamedTemporaryFile("w", dir=cache.parent, delete=False, encoding="utf8") as f:
                        json.dump(result, f)
                    os.replace(f.name, cache)
                except OSError:
                    pass
            return {**result, "errors": current.get("errors", [])}
    return {"errors": current["errors"]}


def build_video_pipeline():
    graph = StateGraph(VideoState)
    graph.add_node("parse", parse_video_id)
    graph.add_node("extract", extract)
    graph.add_node("summarize", summarizer_subgraph)
    graph.set_entry_point("parse")
    graph.add_edge("parse", "extract")
    graph.add_conditional_edges("extract", lambda s: "summarize" if s.get("transcript_text") else END)
    graph.add_edge("summarize", END)
    return graph.compile()


video_pipeline = build_video_pipeline()
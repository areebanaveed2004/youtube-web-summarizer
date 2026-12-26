"""Run a single video or web topic without paying for an agent decision."""
import argparse
import re
from langgraph.graph import StateGraph, END
from state import CombinedState
from search import search_pipeline
from video_graph import video_pipeline
from summarizer import MODES, LANGUAGES
from transcriber import _extract_video_id


def payload(query, mode="short", language="English", visual=False):
    query = query.strip()
    if not query:
        raise ValueError("Enter a topic or a video URL.")
    state = dict(mode=mode, language=language, visual=visual, errors=[])
    if re.match(r"(?i)^(?:\w+://|(?:[\w-]+\.)*(?:youtube\.com|youtube-nocookie\.com|youtu\.be)(?:/|$))", query):
        _extract_video_id(query)
        return dict(state, youtube_url=query)
    return dict(state, topic=query)


def route_input(state):
    return "video" if state.get("youtube_url") else "search"


def build_top_level_graph():
    graph = StateGraph(CombinedState)
    graph.add_node("video", video_pipeline)
    graph.add_node("search", search_pipeline)
    graph.set_conditional_entry_point(route_input, {"video": "video", "search": "search"})
    for node in ("video", "search"):
        graph.add_edge(node, END)
    return graph.compile()


top_level_graph = build_top_level_graph()


def render(result):
    if not result.get("final_bullets"):
        return "Failed — " + " | ".join(result.get("errors") or ["No result"])
    refs = "\n".join(f"- [S{i}] <{url}>" for i, url in enumerate(result.get("sources", []), 1))
    return result["final_bullets"] + ("\n\n### Sources\n" + refs if refs else "")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="?")
    parser.add_argument("--mode", choices=MODES, default="short")
    parser.add_argument("--language", choices=LANGUAGES, default="English")
    parser.add_argument("--visual", action="store_true")
    args = parser.parse_args()
    try:
        result = top_level_graph.invoke(payload(args.query or input("YouTube URL or topic: "),
                                                args.mode, args.language, args.visual))
    except ValueError as exc:
        parser.error(str(exc))
    print(render(result))
    if not result.get("final_bullets"):
        raise SystemExit(1)
    if result.get("errors"):
        print("Fallback notes:", *result["errors"])
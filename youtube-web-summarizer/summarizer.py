"""One generation for short inputs, bounded reduction for long inputs."""
import re
from langgraph.graph import StateGraph, END
from setting import generate, failure
from state import CombinedState

from prompts import CHUNK_SUMMARIZER_PROMPT, MODES, LANGUAGES, localized


def chunk_text(text, limit=12000):
    while len(text) > limit:
        end = text.rfind("\n", limit // 2, limit)
        end = end if end > 0 else limit
        yield text[:end]
        text = text[end:].lstrip()
    if text.strip():
        yield text


def summarize(state):
    text = state.get("transcript_text") or state.get("combined_text", "")
    if not text.strip():
        return {"errors": state.get("errors", []) + ["No usable source material."]}
    language = state.get("language", "English")
    mode = state.get("mode", "short")
    try:
        parts = list(chunk_text(text))
        chunk_prompt = localized(CHUNK_SUMMARIZER_PROMPT, language)
        while len(parts) > 1:
            notes = [generate(p, system_prompt=chunk_prompt) for p in parts]
            parts = ["\n\n".join(notes[i:i+4]) for i in range(0, len(notes), 4)]
        result = generate(parts[0], system_prompt=localized(MODES[mode], language))
        refs = set(re.findall(r"\[(?:S\d+|\d+s)\]", text))
        def link(match):
            tag = match[0]
            if tag not in refs:
                return "(unverified reference)"
            if tag.endswith("s]") and state.get("video_id"):
                seconds = int(tag[1:-2])
                return f"[{seconds//60}:{seconds%60:02}]({state['youtube_url']}&t={seconds}s)"
            return tag
        return {"final_bullets": re.sub(r"\[(?:S\d+|\d+s)\]", link, result)}
    except Exception as exc:
        return failure(state, "Gemini summary", exc)


graph = StateGraph(CombinedState)
graph.add_node("summarize_text", summarize)
graph.set_entry_point("summarize_text")
graph.add_edge("summarize_text", END)
summarizer_subgraph = graph.compile()
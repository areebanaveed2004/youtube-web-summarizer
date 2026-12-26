from langchain_core.tools import tool
from main_graph import payload, render, top_level_graph


@tool
def summarize_youtube_video(youtube_url: str) -> str:
    """Summarize a specific YouTube URL provided by the user."""
    try:
        data = payload(youtube_url)
        if "youtube_url" not in data:
            return "Failed — expected a YouTube link"
        return render(top_level_graph.invoke(data))
    except ValueError as exc:
        return f"Failed — {exc}"


@tool
def search_and_summarize(topic: str) -> str:
    """Search for evidence about a topic on the web and summarize it."""
    if not topic.strip():
        return "Failed — empty topic"
    return render(top_level_graph.invoke({"topic": topic.strip(), "errors": []}))


TOOLS = [summarize_youtube_video, search_and_summarize]
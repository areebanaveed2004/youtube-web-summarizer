"""Tavily HTTP search. Keep URLs separately from model-generated text."""
from urllib.parse import urlsplit
from langgraph.graph import StateGraph, END
from setting import key, Session, failure
from state import SearchState
from summarizer import summarizer_subgraph


def search_topic(state):
    try:
        with Session() as http:
            response = http.post("https://api.tavily.com/search",
                                 headers={"Authorization": "Bearer " + key("TAVILY_API_KEY")},
                                 json={"query": state["topic"], "max_results": 6})
            response.raise_for_status()
            rows = response.json()["results"]
        valid = {}
        for row in rows:
            url = row.get("url", "")
            parsed = urlsplit(url)
            if parsed.scheme in ("https", "http") and parsed.hostname and row.get("content", "").strip():
                valid[url] = row["content"]
        if not valid:
            return {"errors": ["Search returned no usable sources."]}
        return {"sources": list(valid), "search_results": rows,
                "combined_text": "\n\n".join(f"[S{i}] {text}" for i, text in enumerate(valid.values(), 1))}
    except Exception as exc:
        return failure(state, "Tavily search", exc)


def build_search_pipeline():
    graph = StateGraph(SearchState)
    graph.add_node("search", search_topic)
    graph.add_node("summarize", summarizer_subgraph)
    graph.set_entry_point("search")
    graph.add_conditional_edges("search", lambda s: "summarize" if s.get("combined_text") else END)
    graph.add_edge("summarize", END)
    return graph.compile()


search_pipeline = build_search_pipeline()
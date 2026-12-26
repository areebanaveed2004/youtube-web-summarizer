from typing import TypedDict


class CombinedState(TypedDict, total=False):
    youtube_url: str
    video_id: str
    topic: str
    visual: bool
    transcript_text: str
    transcript_source: str
    detected_language: str
    combined_text: str
    search_results: list[dict]
    sources: list[str]
    errors: list[str]
    language: str
    mode: str
    final_bullets: str


VideoState = SearchState = CombinedState
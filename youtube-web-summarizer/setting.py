import os
from pathlib import Path
from functools import lru_cache

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def key(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Set {name} in .env")
    return value


@lru_cache(maxsize=1)
def model():
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
        google_api_key=key("GEMINI_API_KEY"), temperature=0.15,
        timeout=90, max_retries=2,
    )


def generate(content, *, system_prompt):
    from langchain_core.messages import HumanMessage, SystemMessage
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=content)]
    text = model().invoke(messages).text.strip()
    if not text:
        raise ValueError("Empty model response")
    return text


class Session(requests.Session):
    def __init__(self):
        super().__init__()
        retry = Retry(total=2, backoff_factor=0.5, respect_retry_after_header=False,
                      allowed_methods={"GET", "POST"}, status_forcelist=[429, 500, 502, 503, 504])
        self.mount("https://", HTTPAdapter(max_retries=retry))

    def request(self, method, url, **kwargs):
        kwargs["timeout"] = kwargs.get("timeout") or (8, 30)
        return super().request(method, url, **kwargs)


def failure(state, stage, exc):
    # Never print raw provider responses, request URLs or credentials.
    detail = type(exc).__name__
    if isinstance(exc, ValueError) and str(exc).startswith("Set "):
        detail = str(exc)
    response = getattr(exc, "response", None)
    if response is not None:
        detail += f" HTTP {response.status_code}"
    return {"errors": state.get("errors", []) + [f"{stage} failed ({detail})"]}
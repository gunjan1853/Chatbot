import re

import requests
from langchain_core.tools import tool

from agent.config import MAX_PAGE_CHARS


@tool
def web_open(url: str) -> str:
    """Open a web page URL and return its readable text (truncated)."""
    try:
        resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()  # 4xx/5xx pe exception
    except Exception as e:
        return f"Could not open page: {e}"

    html = resp.text
    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)  # script/style hatao
    text = re.sub(r"(?s)<[^>]+>", " ", html)                       # baaki tags hatao
    text = re.sub(r"\s+", " ", text).strip()                       # extra whitespace
    return text[:MAX_PAGE_CHARS]  # LLM ke context window ko bachane ke liye truncate
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from agent import config
from agent.tools.base import Tool
from agent.tools.html_utils import html_to_text
from agent.tools.search_cache import search_cache

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
)


def web_open(id: int, cursor: int = 0) -> str:
    result = search_cache.get(id)
    if result is None:
        return f"Invalid search result id: {id}. Perform web_search first."

    url = result["url"]
    if not url:
        return "The selected search result does not contain a valid URL."

    print(f"\n[Opening URL]\n{url}")

    try:
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=config.REQUEST_TIMEOUT) as response:
            html = response.read().decode("utf-8", errors="ignore")
    except HTTPError as error:
        return f"Could not open webpage. HTTP error: {error.code}"
    except URLError as error:
        return f"Could not open webpage: {error.reason}"
    except Exception as error:
        return f"Web open failed: {error}"

    text = html_to_text(html)
    if not text:
        return f"Could not extract readable text from {url}"

    if len(text) > config.MAX_PAGE_CHARS:
        text = text[: config.MAX_PAGE_CHARS] + "\n\n[Content truncated]"

    return f"Title: {result['title']}\n\nURL: {url}\n\nPage Content:\n{text}"


web_open_tool = Tool(
    name="web_open",
    description=(
        "Open a webpage from the most recent web_search results using its "
        "result ID. Use when search snippets are insufficient."
    ),
    parameters={
        "type": "object",
        "properties": {
            "id": {"type": "integer", "description": "Result ID from the most recent web_search."},
            "cursor": {"type": "integer", "description": "Optional content cursor. Usually 0."},
        },
        "required": ["id"],
    },
    func=web_open,
)

from agent import config
from agent.tools.base import Tool
from agent.tools.search_cache import search_cache


def web_search(query: str) -> str:
    try:
        from ddgs import DDGS  # lazy import keeps tests/startup light

        results = DDGS().text(query, max_results=config.SEARCH_MAX_RESULTS)
        if not results:
            return "No search results found."

        normalized = [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "body": r.get("body", ""),
            }
            for r in results
        ]
        search_cache.reset(normalized)

        return "\n".join(
            f"\nResult {i}\nTitle: {r['title']}\nURL: {r['url']}\nSummary:\n{r['body']}\n"
            for i, r in enumerate(normalized, start=1)
        )
    except Exception as error:
        return f"Web search failed: {error}"


web_search_tool = Tool(
    name="web_search",
    description=(
        "Search the internet for current or recent information: latest news, "
        "current events, websites, anything that may have changed. Returns up "
        "to 5 results; each result ID can be passed to web_open."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query."}
        },
        "required": ["query"],
    },
    func=web_search,
)

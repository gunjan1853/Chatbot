from ddgs import DDGS
from langchain_core.tools import tool


@tool
def web_search(query: str) -> str:
    """Search the web with DuckDuckGo and return top results (title, url, snippet)."""
    try:
        results = DDGS().text(query, max_results=5)
    except Exception as e:
        return f"Search error: {e}"

    if not results:
        return "No results found."

    # Har result ko text block banate hain, kyunki LLM ko string hi chahiye
    return "\n\n".join(
        f"{r.get('title')}\n{r.get('href')}\n{r.get('body')}" for r in results
    )
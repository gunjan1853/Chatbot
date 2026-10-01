"""Holds the latest web_search results so web_open can refer to them by ID."""


class SearchCache:
    def __init__(self):
        self._items: dict[int, dict] = {}

    def reset(self, results: list[dict]) -> None:
        self._items = {i: r for i, r in enumerate(results, start=1)}

    def get(self, result_id: int):
        return self._items.get(result_id)


search_cache = SearchCache()

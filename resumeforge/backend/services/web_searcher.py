"""DuckDuckGo-based company research for resume tailoring."""
from __future__ import annotations

import asyncio
from functools import lru_cache

from duckduckgo_search import DDGS


class WebSearcher:
    """Lightweight web research agent.  Uses DuckDuckGo (no API key)."""

    def __init__(self):
        self._cache: dict[str, list[dict]] = {}

    def _search_sync(self, query: str, max_results: int = 3) -> list[dict]:
        """Synchronous wrapper — called in a thread from async code."""
        if query in self._cache:
            return self._cache[query]
        try:
            with DDGS() as ddgs:
                results = [
                    {"title": r["title"], "body": r["body"], "url": r["href"]}
                    for r in ddgs.text(query, max_results=max_results)
                ]
            self._cache[query] = results
            return results
        except Exception:
            return []

    async def search(self, query: str, max_results: int = 3) -> list[dict]:
        return await asyncio.to_thread(self._search_sync, query, max_results)

    async def research_company(self, company_name: str) -> dict[str, list[dict]]:
        """Run a focused set of searches about a company.

        Returns a dict keyed by query string.
        """
        if not company_name:
            return {}

        queries = [
            f"{company_name} data science engineering culture values",
            f"{company_name} tech stack machine learning 2025 2026",
            f"{company_name} recent news",
            f"{company_name} glassdoor data scientist interview process",
        ]

        results: dict[str, list[dict]] = {}
        for q in queries:
            results[q] = await self.search(q, max_results=3)
            await asyncio.sleep(0.5)  # Rate-limit politeness

        return results

    async def search_role_insights(
        self, role_title: str, company: str
    ) -> list[dict]:
        query = f'"{role_title}" "{company}" resume tips interview experience'
        return await self.search(query, max_results=5)

    def summarize_results(self, results: dict[str, list[dict]]) -> str:
        """Flatten search results into a text block for LLM context."""
        lines: list[str] = []
        for query, hits in results.items():
            if not hits:
                continue
            lines.append(f"## Search: {query}")
            for hit in hits:
                lines.append(f"- {hit['title']}: {hit['body'][:300]}")
            lines.append("")
        return "\n".join(lines)


# Module-level singleton
web_searcher = WebSearcher()

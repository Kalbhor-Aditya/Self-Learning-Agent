import logging
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

logger = logging.getLogger("skill")


def run(args: dict) -> dict:
    """Search the web using DuckDuckGo and return top results."""
    query = args.get("query", "")
    max_results = args.get("max_results", 5)
    if not query:
        return {"success": False, "result": None, "error": "query is required"}
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        formatted = [
            {"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
            for r in results
        ]
        logger.info(f"web_search: '{query}' → {len(formatted)} results")
        return {"success": True, "result": formatted, "error": None}
    except Exception as e:
        logger.error(f"web_search failed: {e}")
        return {"success": False, "result": None, "error": str(e)}

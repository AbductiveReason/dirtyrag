"""Keyword/regex input blocking."""


def filter_input(query: str, blocked_terms: list[str]) -> str | None:
    """Returns None if blocked, else the original query."""
    query_lower = query.lower()
    for term in blocked_terms:
        if term.lower() in query_lower:
            return None
    return query

from rapidfuzz import fuzz

from dashterm.launcher.models import AppEntry

MIN_SCORE = 70


def score(query: str, name: str) -> float:
    q, n = query.lower(), name.lower()
    if n.startswith(q):
        return 100.0
    if q in n:
        return 90.0
    return fuzz.WRatio(q, n)


def search(query: str, entries: list[AppEntry], limit: int = 5) -> list[AppEntry]:
    """Best matches first. Empty query returns nothing."""
    query = query.strip()
    if not query:
        return []
    scored = [(score(query, e.name), e) for e in entries]
    scored = [(s, e) for s, e in scored if s >= MIN_SCORE]
    scored.sort(key=lambda se: (-se[0], se[1].name.lower()))
    return [e for _, e in scored[:limit]]

from app.rag.retrieval.passage import Passage


def passage(n: int, content: str = "", url: str | None = None, title: str = "Fees") -> Passage:
    return Passage(n, url or f"https://example.com/{n}", title, None, content or f"Fact {n}.")

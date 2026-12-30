"""Merge ranked lists of passages with reciprocal rank fusion.

Each list gives a passage 1 / (K + rank) points; a passage found by both vector
search and full-text search adds both. Ranks are compared, not raw scores, so a
cosine distance and a full-text rank never need to be put on one scale.
"""

from dataclasses import replace

from app.rag.retrieval.passage import Passage

# The usual constant from the original paper (Cormack et al., 2009): it keeps the
# first few ranks from drowning out everything below them.
K = 60


def fuse(*ranked_lists: list[Passage], limit: int = 20) -> list[Passage]:
    scores: dict[int, float] = {}
    first_seen: dict[int, Passage] = {}
    for ranked in ranked_lists:
        for rank, passage in enumerate(ranked, start=1):
            scores[passage.chunk_id] = scores.get(passage.chunk_id, 0.0) + 1 / (K + rank)
            first_seen.setdefault(passage.chunk_id, passage)
    # sorted() is stable: on a tie, the passage seen first stays first.
    best = sorted(first_seen, key=lambda chunk_id: scores[chunk_id], reverse=True)
    return [replace(first_seen[chunk_id], score=scores[chunk_id]) for chunk_id in best[:limit]]

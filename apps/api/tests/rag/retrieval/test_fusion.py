from app.rag.retrieval.fusion import K, fuse
from app.rag.retrieval.passage import Passage


def passage(chunk_id: int) -> Passage:
    return Passage(chunk_id, f"https://example.com/{chunk_id}", "Title", None, f"text {chunk_id}")


def ids(passages: list[Passage]) -> list[int]:
    return [p.chunk_id for p in passages]


def test_a_chunk_found_by_both_searches_comes_first() -> None:
    by_vector = [passage(1), passage(2)]
    by_text = [passage(3), passage(2)]

    assert ids(fuse(by_vector, by_text)) == [2, 1, 3]


def test_score_adds_one_over_k_plus_rank_from_each_list() -> None:
    fused = fuse([passage(1), passage(2)], [passage(2)])

    assert fused[0].score == 1 / (K + 2) + 1 / (K + 1)
    assert fused[1].score == 1 / (K + 1)


def test_ties_keep_the_order_they_were_found_in() -> None:
    assert ids(fuse([passage(1)], [passage(2)])) == [1, 2]


def test_keeps_only_the_limit() -> None:
    assert ids(fuse([passage(n) for n in range(30)], limit=5)) == [0, 1, 2, 3, 4]


def test_one_list_or_none() -> None:
    assert ids(fuse([passage(7), passage(8)])) == [7, 8]
    assert fuse() == []
    assert fuse([], []) == []

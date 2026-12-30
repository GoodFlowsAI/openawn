from app.rag.answer.citations import cited_numbers, sources_for, without_markers
from app.rag.answer.events import Source
from tests.rag.answer.helpers import passage


def test_cited_numbers_in_first_cited_order() -> None:
    assert cited_numbers("Fees are 500 [2]. Paid each term [1][2]. Bus [3, 1].") == [2, 1, 3]


def test_no_markers() -> None:
    assert cited_numbers("No citations here, not even [a] or [].") == []


def test_sources_are_the_cited_pages_each_once() -> None:
    passages = [passage(1, url="https://a.com/fees"), passage(2, url="https://a.com/fees"),
                passage(3, url="https://a.com/bus", title="Bus")]  # fmt: skip

    assert sources_for("x [3]. y [1][2].", passages) == (
        Source("https://a.com/bus", "Bus"),
        Source("https://a.com/fees", "Fees"),
    )


def test_numbers_that_point_at_no_passage_are_ignored() -> None:
    assert sources_for("x [9] [0] [2]", [passage(1), passage(2)]) == (
        Source("https://example.com/2", "Fees"),
    )


def test_an_answer_without_citations_still_links_the_best_page() -> None:
    assert sources_for("Fees are 500.", [passage(1), passage(2)]) == (
        Source("https://example.com/1", "Fees"),
    )


def test_without_markers() -> None:
    assert without_markers("Fees are 500 [1]. Bus is free [2][3].") == "Fees are 500. Bus is free."

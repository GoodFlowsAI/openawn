import pytest

from app.rag.retrieval.text_query import or_query, question_words, rare_words


@pytest.mark.parametrize(
    ("question", "words"),
    [
        ("What are the fees?", ["what", "are", "the", "fees"]),
        ("Fees, fees and FEES!", ["fees", "and"]),
        ("ഫീസ് എത്രയാണ്?", ["ഫീസ്", "എത്രയാണ്"]),  # Malayalam vowel signs stay in the word
        ("फीस कितनी है।", ["फीस", "कितनी", "है"]),  # Hindi full stop (danda) is stripped
        ("ما هي الرسوم؟", ["ما", "هي", "الرسوم"]),  # Arabic question mark is stripped
        ("Call +971 56 962 0202", ["call", "971", "56", "962", "0202"]),
        ("B.Tech in AI", ["b.tech", "in", "ai"]),
    ],
)
def test_question_words(question: str, words: list[str]) -> None:
    assert question_words(question) == words


def test_search_operators_typed_by_the_visitor_are_dropped() -> None:
    assert question_words('fees or -bus "timings"') == ["fees", "bus", "timings"]


def test_only_punctuation_gives_no_words() -> None:
    assert question_words("?? !! ...") == []


def test_common_words_are_dropped() -> None:
    chunks_with = {"what": 90, "is": 95, "the": 99, "fee": 3}

    assert rare_words(["what", "is", "the", "fee"], chunks_with, total_chunks=100) == ["fee"]


def test_all_common_words_are_kept_rather_than_none() -> None:
    assert rare_words(["the", "is"], {"the": 99, "is": 95}, total_chunks=100) == ["the", "is"]


def test_small_sites_keep_every_word() -> None:
    assert rare_words(["the", "fee"], {"the": 9, "fee": 1}, total_chunks=10) == ["the", "fee"]


def test_or_query() -> None:
    assert or_query(["fees", "bus"]) == "fees or bus"

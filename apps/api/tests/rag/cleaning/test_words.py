import pytest

from app.rag.cleaning.words import count_words


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Fees are paid every quarter.", 5),
        ("ഫീസ് ഓരോ മൂന്നു മാസത്തിലും അടയ്ക്കണം.", 5),
        ("फीस हर तिमाही में जमा करनी होती है।", 8),
        ("تدفع الرسوم كل ثلاثة أشهر.", 5),
        ("Home | About - Contact", 3),  # punctuation-only tokens don't count
        ("", 0),
    ],
)
def test_languages_with_spaces(text: str, expected: int) -> None:
    assert count_words(text) == expected


def test_languages_without_spaces_count_about_one_word_per_two_characters() -> None:
    assert count_words("学费每季度支付一次") == 5  # 9 characters
    assert count_words("ค่าเล่าเรียนจ่ายทุกสามเดือน") >= 8

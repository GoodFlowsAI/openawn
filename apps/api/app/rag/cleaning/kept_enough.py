"""Compare trafilatura's text with our own fallback: which one do we use?

trafilatura gives the tidier text, but it sometimes drops the questions of a FAQ while
keeping the answers, or a block that holds only a phone number. "No, we do not have one."
without its question is worse than an untidy page, so we compare it with the fallback,
which drops nothing.
"""

import re

from app.rag.cleaning.words import count_words

MIN_WORDS = 50
# It may drop up to a tenth of the words (captions, "share this"), never a heading or contact.
MIN_SHARE_OF_WORDS = 0.9

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"\+?\d(?:[\s().-]{0,2}\d){6,14}")


def kept_enough(extracted: str, everything: str) -> bool:
    """extracted: trafilatura's text. everything: the fallback's text for the same page."""
    words = count_words(extracted)
    if words < MIN_WORDS or words < count_words(everything) * MIN_SHARE_OF_WORDS:
        return False
    return headings(everything) <= headings(extracted) and contacts(everything) <= contacts(
        extracted
    )


def headings(markdown: str) -> set[str]:
    """Each heading's letters, so "**Fees**:" and "Fees" compare equal."""
    lines = [line for line in markdown.splitlines() if line.startswith("#")]
    return {letters(line) for line in lines} - {""}


def letters(text: str) -> str:
    """Only the letters and digits: "**Fees**: 2026" -> "fees2026"."""
    return "".join(char for char in text.casefold() if char.isalnum())


def contacts(text: str) -> set[str]:
    """Email addresses, and phone numbers as digits only."""
    phones = {re.sub(r"\D", "", number) for number in PHONE.findall(text)}
    return phones | {email.casefold() for email in EMAIL.findall(text)}

"""Full-text search must work the same in every language: every language is primary."""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.database.factories import make_agent, make_chunk, make_page

# (language, chunk text, one word from it to search for)
LANGUAGES = [
    ("English", "Admission fees for the 2027 school year", "fees"),
    ("Malayalam", "പ്രവേശന ഫീസ് വിവരങ്ങൾ", "ഫീസ്"),
    ("Hindi", "प्रवेश फीस की जानकारी", "फीस"),
    ("Tamil", "சேர்க்கை கட்டணம் விவரங்கள்", "கட்டணம்"),
    ("Arabic", "رسوم التسجيل للطلاب الجدد", "رسوم"),
]


def search(db: Session, words: str) -> list[str]:
    """Chunk texts that contain the words, best match first."""
    rows = db.execute(
        text("""
            SELECT content FROM chunks
            WHERE search_text @@ plainto_tsquery('simple', :words)
            ORDER BY ts_rank(search_text, plainto_tsquery('simple', :words)) DESC
        """),
        {"words": words},
    )
    return list(rows.scalars())


@pytest.mark.parametrize(
    ("language", "content", "word"), LANGUAGES, ids=[language for language, _, _ in LANGUAGES]
)
def test_one_word_finds_its_chunk(db: Session, language: str, content: str, word: str) -> None:
    page = make_page(db, make_agent(db))
    make_chunk(db, page, content=content)
    make_chunk(db, page, content="Opening hours and contact details")

    assert search(db, word) == [content]


def test_word_in_the_heading_ranks_above_word_in_the_text(db: Session) -> None:
    page = make_page(db, make_agent(db))
    in_text = make_chunk(db, page, content="Our fees are listed on the next page.")
    in_heading = make_chunk(db, page, heading="Admissions > Fees", content="Grade 1: 40,000")

    assert search(db, "fees") == [in_heading.content, in_text.content]


def test_word_in_the_page_title_is_found(db: Session) -> None:
    page = make_page(db, make_agent(db))
    page.title = "Transport"
    db.flush()
    chunk = make_chunk(db, page, content="Buses leave at 7:30.")

    assert search(db, "transport") == [chunk.content]

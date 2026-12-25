import pytest

from app.rag.chunking.split import MAX_TOKENS, MIN_TOKENS, split_into_chunks
from app.rag.chunking.tokens import count_tokens
from tests.rag.chunking.sample_text import long_text


def test_a_long_section_is_cut_into_pieces_of_300_to_500_tokens() -> None:
    markdown = "# Fees\n\n## Grade 1\n\n" + long_text("en", 60)
    chunks = split_into_chunks(markdown)
    assert len(chunks) >= 4
    assert all(chunk.token_count <= MAX_TOKENS for chunk in chunks)
    assert all(chunk.token_count >= MIN_TOKENS for chunk in chunks[:-1])
    assert all(chunk.heading == "Fees > Grade 1" for chunk in chunks)


def test_neighbouring_pieces_overlap() -> None:
    chunks = split_into_chunks("# Fees\n\n" + long_text("en", 60))
    for before, after in zip(chunks, chunks[1:], strict=False):
        first_line = after.text.split("\n")[0]
        assert first_line in before.text


def test_small_sections_are_joined_under_their_shared_heading() -> None:
    sections = "\n\n".join(f"## Grade {n}\n\n{long_text('en', 1)}" for n in range(20))
    chunks = split_into_chunks("# Fees\n\n" + sections)
    assert len(chunks) < 20
    assert all(chunk.token_count <= MAX_TOKENS for chunk in chunks)
    assert all(chunk.token_count >= MIN_TOKENS for chunk in chunks[:-1])
    assert chunks[0].heading == "Fees"
    assert "## Grade 0" in chunks[0].text  # each section keeps its own heading line


@pytest.mark.parametrize("language", ["hi", "ml", "ar"])
def test_no_word_is_cut_in_half(language: str) -> None:
    source = long_text(language, 80)
    words = set(source.split())
    chunks = split_into_chunks("# Section\n\n" + source)
    assert len(chunks) >= 3
    for chunk in chunks:
        assert chunk.token_count <= MAX_TOKENS
        assert "\ufffd" not in chunk.text
        assert set(chunk.text.split()) <= words | {"#", "Section"}


def test_the_zero_width_non_joiner_survives_cutting() -> None:
    chunks = split_into_chunks("# Section\n\n" + long_text("ml", 80))
    assert all("പാസ്\u200cപോർട്ട്" in chunk.text for chunk in chunks if "പാസ്" in chunk.text)


def test_text_without_spaces_is_still_cut_within_the_limit() -> None:
    thai = "ค่าเล่าเรียนจ่ายทุกสามเดือน" * 300
    chunks = split_into_chunks(thai)
    assert len(chunks) > 1
    assert all(chunk.token_count <= MAX_TOKENS for chunk in chunks)


def test_chunks_are_numbered_and_counted() -> None:
    chunks = split_into_chunks("# Fees\n\n" + long_text("en", 60))
    assert [chunk.position for chunk in chunks] == list(range(len(chunks)))
    assert all(chunk.token_count == count_tokens(chunk.text) for chunk in chunks)


def test_text_before_any_heading_has_no_heading_path() -> None:
    chunks = split_into_chunks("Just a short note.")
    assert len(chunks) == 1
    assert chunks[0].heading is None


def test_same_text_gives_the_same_chunks() -> None:
    markdown = "# Fees\n\n" + long_text("hi", 60)
    assert split_into_chunks(markdown) == split_into_chunks(markdown)


def test_empty_text_gives_no_chunks() -> None:
    assert split_into_chunks("") == []

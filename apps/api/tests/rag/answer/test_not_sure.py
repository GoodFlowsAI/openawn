from app.rag.answer.not_sure import NotSureFilter


def run(pieces: list[str]) -> tuple[str, bool]:
    held = NotSureFilter()
    shown = "".join(held.feed(piece) for piece in pieces)
    return shown, held.is_not_sure()


def test_the_marker_is_never_shown() -> None:
    assert run(["NOT", "_SU", "RE"]) == ("", True)


def test_the_marker_with_spaces_or_a_full_stop() -> None:
    assert run([" NOT_SURE", "."]) == ("", True)


def test_a_reply_that_starts_like_the_marker_is_shown_whole() -> None:
    assert run(["NOT", " every campus has it [1]."]) == ("NOT every campus has it [1].", False)


def test_a_normal_reply_passes_from_the_first_piece() -> None:
    held = NotSureFilter()

    assert held.feed("Fees are ") == "Fees are "
    assert held.feed("500 [1].") == "500 [1]."
    assert not held.is_not_sure()


def test_an_empty_reply_is_not_sure() -> None:
    assert run([]) == ("", True)

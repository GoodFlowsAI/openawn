"""Join small neighbouring sections, so a page of short sections doesn't become
many tiny chunks that each say too little.

Sections are joined in page order while the chunk so far is under 300 tokens and
the result stays within 500. The
joined chunk's heading is the part of the heading paths they share: "Fees > Grade 1"
and "Fees > Grade 2" become "Fees". Each section keeps its own heading line in the text.
"""

from dataclasses import dataclass

from app.rag.chunking.tokens import count_tokens


@dataclass(frozen=True)
class Piece:
    headings: tuple[str, ...]  # ("Admissions", "Fees")
    text: str
    token_count: int


def pack(pieces: list[Piece], min_tokens: int, max_tokens: int) -> list[Piece]:
    packed: list[Piece] = []
    for piece in pieces:
        if packed and packed[-1].token_count < min_tokens and fits(packed[-1], piece, max_tokens):
            packed[-1] = join(packed[-1], piece)
        else:
            packed.append(piece)
    return packed


def fits(current: Piece, piece: Piece, max_tokens: int) -> bool:
    if current.token_count + piece.token_count > max_tokens + 10:
        return False  # clearly too big; skip counting
    return count_tokens(joined_text(current, piece)) <= max_tokens


def join(first: Piece, second: Piece) -> Piece:
    text = joined_text(first, second)
    return Piece(
        headings=shared_start(first.headings, second.headings),
        text=text,
        token_count=count_tokens(text),
    )


def joined_text(first: Piece, second: Piece) -> str:
    return first.text + "\n\n" + second.text


def shared_start(a: tuple[str, ...], b: tuple[str, ...]) -> tuple[str, ...]:
    shared = []
    for left, right in zip(a, b, strict=False):
        if left != right:
            break
        shared.append(left)
    return tuple(shared)
